import asyncio
import logging
import os
import secrets
import socket
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import asyncpg
import httpx
import uvicorn
from fastapi import FastAPI
from redis.asyncio import Redis
from yaviene_platform import runtime, telemetry
from yaviene_platform.clock import Clock, SystemClock
from yaviene_platform.consumer import PartitionedConsumer
from yaviene_platform.contracts import Channel, VehicleMoved
from yaviene_platform.network_client import NetworkClient
from yaviene_platform.publisher import EventPublisher

from arrivals.application.get_accuracy import GetAccuracy
from arrivals.application.process_movements import ProcessMovements
from arrivals.application.routes import routes_of
from arrivals.domain.model import ArrivalModel
from arrivals.entrypoints.http import create_app
from arrivals.entrypoints.stream import MovementHandler, OnFailure
from arrivals.infrastructure.postgres import PostgresArrivalsStore, migrate
from arrivals.settings import Settings

GROUP = "arrivals"

_logger = logging.getLogger(__name__)


def exit_process(error: BaseException | None) -> None:
    """Crash-only: the container restarts us and the model is reloaded from the database."""
    _logger.critical("stopping to reload the saved state", exc_info=error)
    logging.shutdown()
    os._exit(1)


def build_app(
    settings: Settings,
    *,
    clock: Clock | None = None,
    on_failure: OnFailure = exit_process,
    network_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    """Must be called inside the event loop that will serve the app."""
    clock = clock or SystemClock()
    pool = asyncpg.create_pool(settings.database_url, min_size=1, max_size=5)
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    store = PostgresArrivalsStore(pool)
    network = NetworkClient(settings.network_url, clock=clock, transport=network_transport)

    async def consume() -> None:
        routes = routes_of(await network.load())
        model = ArrivalModel(routes, await store.load())
        process = ProcessMovements(model, store, EventPublisher(redis), clock)
        consumer = PartitionedConsumer[VehicleMoved](
            redis,
            GROUP,
            Channel.VEHICLES_MOVED,
            MovementHandler(process, on_failure),
            f"{socket.gethostname()}-{secrets.token_hex(4)}",
            clock=clock,
        )
        await consumer.run()

    def on_consumer_done(task: asyncio.Task[None]) -> None:
        # It only ends by being cancelled, unless something went wrong.
        if not task.cancelled():
            on_failure(task.exception())

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with pool, redis:
            await migrate(pool)
            consumer = asyncio.create_task(consume())
            consumer.add_done_callback(on_consumer_done)
            try:
                yield
            finally:
                consumer.cancel()
                await asyncio.gather(consumer, return_exceptions=True)

    return create_app(GetAccuracy(store, clock), lifespan=lifespan)


async def serve(settings: Settings) -> None:
    # The pool belongs to the loop that creates it, so the server must run on this same loop.
    server = uvicorn.Server(
        uvicorn.Config(build_app(settings), host="0.0.0.0", port=settings.port, access_log=False)
    )
    await server.serve()
    if not server.started:
        sys.exit("the service could not start")


def run() -> None:
    telemetry.configure("arrivals")
    runtime.run(serve(Settings()))

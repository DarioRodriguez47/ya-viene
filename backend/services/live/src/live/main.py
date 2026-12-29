import asyncio
import logging
import os
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from opentelemetry import metrics
from redis.asyncio import Redis
from yaviene_platform import runtime, telemetry
from yaviene_platform.clock import SystemClock
from yaviene_platform.network_client import NetworkClient

from live.application.hub import LiveHub
from live.application.operations import CONSUMERS, GetPipeline, RequestFault
from live.domain.activity import Activity
from live.entrypoints.events import EventHandler
from live.entrypoints.http import create_app
from live.entrypoints.operations import operations_router
from live.entrypoints.websocket import stream_router
from live.infrastructure.encoding import JsonMessageEncoder
from live.infrastructure.event_feed import RedisEventFeed
from live.infrastructure.fault_switch import RedisFaultSwitch
from live.infrastructure.lag_metrics import ConsumerLagGauge
from live.infrastructure.pipeline_probe import RedisPipelineProbe
from live.settings import Settings

_logger = logging.getLogger(__name__)


def build_app(settings: Settings, network: NetworkClient | None = None) -> FastAPI:
    clock = SystemClock()
    # A broken byte must make one event malformed, not stop the reading of its stream.
    redis = Redis.from_url(
        settings.redis_url, decode_responses=True, encoding_errors="replace", socket_timeout=5
    )
    activity = Activity()
    hub = LiveHub(JsonMessageEncoder(), activity, clock)
    feed = RedisEventFeed(redis, EventHandler(hub, clock).handle, clock)
    probe = RedisPipelineProbe(redis)
    lag = ConsumerLagGauge(probe, CONSUMERS, metrics.get_meter("live"))
    lines = network or NetworkClient(settings.network_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        hub.open_lines(line.id for line in await lines.load())
        caught_up = asyncio.Event()
        tasks = [
            asyncio.create_task(feed.run(caught_up)),
            asyncio.create_task(hub.expire_forever()),
        ]
        if telemetry.enabled():
            tasks.append(asyncio.create_task(lag.run(clock)))
        for task in tasks:
            task.add_done_callback(_exit_on_failure)
        try:
            # No client is accepted before the view holds the recent past.
            await caught_up.wait()
            yield
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await redis.aclose()

    get_pipeline = GetPipeline(probe, activity, clock)
    request_fault = RequestFault(RedisFaultSwitch(redis), enabled=settings.faults_enabled)
    operations = operations_router(get_pipeline, request_fault)
    return create_app(stream_router(hub), operations, lifespan=lifespan)


def _exit_on_failure(task: asyncio.Task[None]) -> None:
    """Crash-only: a replica that stopped updating must be restarted, not kept serving."""
    if task.cancelled() or task.exception() is None:
        return
    _logger.critical("a background task failed", exc_info=task.exception())
    os._exit(1)


async def serve(settings: Settings) -> None:
    # The Redis client belongs to the loop that uses it first, so it is built on the server's.
    server = uvicorn.Server(
        uvicorn.Config(build_app(settings), host="0.0.0.0", port=settings.port, access_log=False)
    )
    await server.serve()
    if not server.started:
        sys.exit("the service could not start")


def run() -> None:
    logging.basicConfig(level=logging.INFO)
    telemetry.configure("live")
    runtime.run(serve(Settings()))

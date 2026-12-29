import asyncio
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

import uvicorn
from fastapi import FastAPI
from redis.asyncio import BlockingConnectionPool, Redis
from yaviene_platform import runtime, telemetry
from yaviene_platform.clock import SystemClock

from ingestion.application.backlog import BacklogMonitor
from ingestion.application.report_positions import ReportPositions
from ingestion.entrypoints.http import create_app
from ingestion.infrastructure.redis_queue import RedisBacklogProbe, RedisPositionQueue
from ingestion.settings import Settings

# A Redis that hangs must turn into a 503, not into requests piling up.
REDIS_TIMEOUT_SECONDS = 2.0
REDIS_CONNECTIONS = 8


def build_app(settings: Settings) -> FastAPI:
    # A burst waits for a free connection: the default pool would fail it with Redis healthy.
    pool = BlockingConnectionPool.from_url(
        settings.redis_url,
        max_connections=REDIS_CONNECTIONS,
        timeout=REDIS_TIMEOUT_SECONDS,
        decode_responses=True,
        socket_timeout=REDIS_TIMEOUT_SECONDS,
        socket_connect_timeout=REDIS_TIMEOUT_SECONDS,
    )
    redis = Redis.from_pool(pool)
    monitor = BacklogMonitor(RedisBacklogProbe(redis), settings.max_backlog, SystemClock())
    report = ReportPositions(RedisPositionQueue(redis), monitor)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        await monitor.refresh()
        refreshing = asyncio.create_task(monitor.run())
        yield
        refreshing.cancel()
        with suppress(asyncio.CancelledError):
            await refreshing
        await redis.aclose()

    return create_app(report, settings.device_key.get_secret_value(), lifespan=lifespan)


async def serve(settings: Settings) -> None:
    # The Redis client belongs to the loop that uses it first, so the server runs on this one.
    server = uvicorn.Server(
        uvicorn.Config(build_app(settings), host="0.0.0.0", port=settings.port, access_log=False)
    )
    await server.serve()
    if not server.started:
        sys.exit("the service could not start")


def run() -> None:
    telemetry.configure("ingestion")
    runtime.run(serve(Settings()))

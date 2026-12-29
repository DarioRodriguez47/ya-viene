import asyncio
import logging
import signal
import socket
from collections.abc import Iterable
from contextlib import suppress
from uuid import uuid4

import asyncpg
from opentelemetry import metrics
from opentelemetry.metrics import Meter
from redis.asyncio import Redis
from yaviene_platform import runtime, telemetry
from yaviene_platform.clock import Clock, SystemClock
from yaviene_platform.consumer import PartitionedConsumer
from yaviene_platform.contracts import Channel
from yaviene_platform.network import Line
from yaviene_platform.network_client import NetworkClient
from yaviene_platform.publisher import EventPublisher

from tracking.application.line_paths import line_paths
from tracking.application.track_positions import TrackPositions
from tracking.domain.policy import TrackingPolicy
from tracking.domain.tracker import TripTracker
from tracking.entrypoints.faults import exit_on_fault
from tracking.entrypoints.positions import PositionsHandler
from tracking.infrastructure.metrics import MeteredIgnoredCounter
from tracking.infrastructure.postgres import PostgresPositionStore, migrate
from tracking.infrastructure.streams import StreamMovementPublisher
from tracking.settings import Settings

GROUP = "tracking"
_SOCKET_TIMEOUT_SECONDS = 5


def build_handler(
    redis: Redis, pool: asyncpg.Pool, lines: Iterable[Line], clock: Clock, meter: Meter
) -> PositionsHandler:
    policy = TrackingPolicy()
    track = TrackPositions(
        TripTracker(line_paths(lines, policy), clock, policy),
        PostgresPositionStore(pool),
        StreamMovementPublisher(EventPublisher(redis)),
        MeteredIgnoredCounter(meter),
    )
    return PositionsHandler(track)


async def serve(settings: Settings) -> None:
    clock = SystemClock()
    redis = Redis.from_url(
        settings.redis_url,
        socket_timeout=_SOCKET_TIMEOUT_SECONDS,
        socket_connect_timeout=_SOCKET_TIMEOUT_SECONDS,
    )
    pool = asyncpg.create_pool(settings.database_url, min_size=1, max_size=5)
    async with redis, pool:
        await migrate(pool)
        lines = await NetworkClient(settings.network_url, clock=clock).load()
        handler = build_handler(redis, pool, lines, clock, metrics.get_meter(GROUP))
        owner = f"{socket.gethostname()}-{uuid4().hex[:8]}"
        consumer = PartitionedConsumer(redis, GROUP, Channel.POSITIONS_REPORTED, handler, owner)
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(consumer.run())
            if settings.faults_enabled:
                tasks.create_task(exit_on_fault(redis, clock))


async def _serve_until_terminated(settings: Settings) -> None:
    loop = asyncio.get_running_loop()
    serving = asyncio.create_task(serve(settings))
    # Stopping cleanly frees the partitions at once instead of when the leases expire.
    signal.signal(signal.SIGTERM, lambda *_: loop.call_soon_threadsafe(serving.cancel))
    with suppress(asyncio.CancelledError):
        await serving


def run() -> None:
    logging.basicConfig(level=logging.INFO)
    telemetry.configure(GROUP)
    runtime.run(_serve_until_terminated(Settings()))

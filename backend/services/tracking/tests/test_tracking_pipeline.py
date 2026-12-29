"""Every scenario of the vehicle-tracking spec against real Redis and PostgreSQL."""

import asyncio
import json
import os
import sys
import threading
from collections import Counter
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import UUID

import asyncpg
import pytest
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from pydantic import TypeAdapter
from redis.asyncio import Redis
from tracking.entrypoints.faults import FAULT_LIST
from tracking.infrastructure.metrics import IGNORED_COUNTER
from tracking.infrastructure.postgres import PostgresPositionStore, migrate
from tracking.main import build_handler
from yaviene_platform.contracts import (
    Channel,
    Direction,
    Event,
    PositionReported,
    VehicleMoved,
    event_from_json,
    position_reported_event,
)
from yaviene_platform.geo import GeoPoint, shifted
from yaviene_platform.leases import lease_key
from yaviene_platform.network import Line, LineDirection
from yaviene_platform.partitions import PARTITION_COUNT, partition_of, stream_name
from yaviene_platform.publisher import EventPublisher
from yaviene_platform.testing import FakeClock

pytestmark = pytest.mark.integration

ORIGIN = GeoPoint(-0.2, -78.5)
END = shifted(ORIGIN, 0, 2000)
PATH = ((ORIGIN.longitude, ORIGIN.latitude), (END.longitude, END.latitude))
LINE = Line(
    id="trole-c1",
    code="C1",
    name="Trole",
    system="trolebus",
    south_terminal="South",
    north_terminal="North",
    directions=(
        LineDirection(Direction.NORTHBOUND, 2000, PATH, ()),
        LineDirection(Direction.SOUTHBOUND, 2000, PATH[::-1], ()),
    ),
)
TRIP = UUID(int=1)
VEHICLE = "BUS-001"
# A minute ago, so that no report of a test is in the future.
START = datetime.now(UTC) - timedelta(minutes=1)


def report(
    second: int,
    north: float,
    east: float = 0,
    *,
    vehicle: str = VEHICLE,
    trip: UUID = TRIP,
    line: str = LINE.id,
) -> Event[PositionReported]:
    point = shifted(ORIGIN, east, north)
    return position_reported_event(
        PositionReported(
            vehicle_id=vehicle,
            trip_id=trip,
            line_id=line,
            direction=Direction.NORTHBOUND,
            recorded_at=START + timedelta(seconds=second),
            latitude=point.latitude,
            longitude=point.longitude,
            speed_kmh=30.0,
        )
    )


@pytest.fixture
async def pool(postgres_dsn: str) -> AsyncIterator[asyncpg.Pool]:
    async with asyncpg.create_pool(postgres_dsn, min_size=1, max_size=4) as created:
        await created.execute("DROP SCHEMA IF EXISTS tracking CASCADE")
        await migrate(created)
        yield created


class Tracking:
    """The handler of one worker, with what it published, stored and counted."""

    def __init__(self, redis: Redis, pool: asyncpg.Pool) -> None:
        self.redis = redis
        self.store = PostgresPositionStore(pool)
        self._reader = InMemoryMetricReader()
        meter = MeterProvider(metric_readers=[self._reader]).get_meter("test")
        clock = FakeClock(datetime.now(UTC))
        self._handler = build_handler(redis, pool, [LINE], clock, meter)

    async def handle(self, *events: Event[PositionReported]) -> None:
        await self._handler.handle(events)

    def ignored(self) -> Counter[str]:
        data = self._reader.get_metrics_data()
        points = [
            point
            for resource in (data.resource_metrics if data else [])
            for scope in resource.scope_metrics
            for metric in scope.metrics
            if metric.name == IGNORED_COUNTER
            for point in metric.data.data_points
        ]
        return Counter({point.attributes["reason"]: point.value for point in points})


@pytest.fixture
def tracking(redis_client: Redis, pool: asyncpg.Pool) -> Tracking:
    return Tracking(redis_client, pool)


async def published(redis: Redis, vehicle: str = VEHICLE) -> list[Event[VehicleMoved]]:
    entries = await redis.xrange(stream_name(Channel.VEHICLES_MOVED, partition_of(vehicle)))
    events = [event_from_json(Channel.VEHICLES_MOVED, fields["event"]) for _, fields in entries]
    return [event for event in events if event.data.vehicle_id == vehicle]  # type: ignore[misc]


async def stored_progress(tracking: Tracking) -> float:
    return (await tracking.store.load([VEHICLE]))[VEHICLE].progress_meters


async def test_a_noisy_position_lies_on_the_path(tracking: Tracking) -> None:
    await tracking.handle(report(0, 400, east=15))

    (event,) = await published(tracking.redis)
    assert event.data.longitude == pytest.approx(ORIGIN.longitude, abs=1e-7)
    assert event.data.off_route_meters == pytest.approx(15, abs=0.1)
    assert event.data.progress_meters == pytest.approx(400, abs=0.5)


async def test_the_event_id_is_deterministic_and_the_trace_is_propagated(
    tracking: Tracking,
) -> None:
    trace = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    incoming = report(0, 400).model_copy(update={"traceparent": trace})

    await tracking.handle(incoming)

    (event,) = await published(tracking.redis)
    assert event.id == f"moved:{incoming.id}"
    # Its own span, when telemetry is on, but always the same trace.
    assert event.traceparent is not None
    assert event.traceparent.split("-")[1] == trace.split("-")[1]


async def test_a_duplicate_changes_the_state_once(tracking: Tracking) -> None:
    await tracking.handle(report(0, 400))
    await tracking.handle(report(0, 400))

    assert len(await published(tracking.redis)) == 1
    assert tracking.ignored() == {"stale": 1}


async def test_a_late_position_does_not_move_the_vehicle(tracking: Tracking) -> None:
    await tracking.handle(report(10, 500))
    await tracking.handle(report(5, 450))

    assert len(await published(tracking.redis)) == 1
    assert await stored_progress(tracking) == pytest.approx(500, abs=0.5)


async def test_jitter_at_a_stop_keeps_progress(tracking: Tracking) -> None:
    await tracking.handle(report(0, 500))
    await tracking.handle(report(2, 490))

    first, second = await published(tracking.redis)
    assert second.data.progress_meters == first.data.progress_meters
    assert await stored_progress(tracking) == first.data.progress_meters


async def test_a_new_trip_starts_from_the_new_position(tracking: Tracking) -> None:
    await tracking.handle(report(0, 1800))
    await tracking.handle(report(2, 30, trip=UUID(int=2)))

    assert await stored_progress(tracking) == pytest.approx(30, abs=0.5)


@pytest.mark.parametrize(
    ("rejected", "reason"),
    [
        (report(0, 400, east=400), "off_route"),
        (report(300, 400), "future"),
        (report(0, 400, line="ghost"), "unknown_line"),
    ],
)
async def test_an_implausible_position_is_counted_and_not_published(
    tracking: Tracking, rejected: Event[PositionReported], reason: str
) -> None:
    await tracking.handle(rejected)

    assert await published(tracking.redis) == []
    assert await tracking.store.load([VEHICLE]) == {}
    assert tracking.ignored() == {reason: 1}


async def test_a_late_writer_cannot_move_a_bus_backwards(tracking: Tracking) -> None:
    await tracking.handle(report(10, 500))
    outdated = await tracking.store.load([VEHICLE])
    await tracking.handle(report(20, 600))

    await tracking.store.save(outdated)

    assert await stored_progress(tracking) == pytest.approx(600, abs=0.5)


class _NetworkStub(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = TypeAdapter(Line).dump_json(LINE, by_alias=True)
        if self.path == "/v1/lines":
            body = json.dumps([{"id": LINE.id}]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def network_url() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _NetworkStub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


StartWorker = Callable[[], Awaitable[asyncio.subprocess.Process]]


@pytest.fixture
async def start_worker(
    redis_url: str, postgres_dsn: str, network_url: str, pool: asyncpg.Pool
) -> AsyncIterator[StartWorker]:
    """The real service, `python -m tracking`, in its own process."""
    environment = os.environ | {
        "REDIS_URL": redis_url,
        "DATABASE_URL": postgres_dsn,
        "NETWORK_URL": network_url,
        "FAULTS_ENABLED": "true",
    }
    workers: list[asyncio.subprocess.Process] = []

    async def start() -> asyncio.subprocess.Process:
        worker = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "tracking", env=environment
        )
        workers.append(worker)
        return worker

    yield start
    for worker in workers:
        if worker.returncode is None:
            worker.kill()
        await worker.wait()


async def eventually(condition: Callable[[], Awaitable[bool]], within: float = 15.0) -> None:
    async with asyncio.timeout(within):
        while not await condition():  # noqa: ASYNC110 - the state is in Redis and PostgreSQL
            await asyncio.sleep(0.05)


async def owners(redis: Redis) -> Counter[str]:
    keys = [lease_key("tracking", number) for number in range(PARTITION_COUNT)]
    return Counter(owner for owner in await redis.mget(keys) if owner)


async def publish(redis: Redis, *events: Event[PositionReported]) -> None:
    await EventPublisher(redis).publish(Channel.POSITIONS_REPORTED, events)


async def pending(redis: Redis) -> int:
    stream = stream_name(Channel.POSITIONS_REPORTED, partition_of(VEHICLE))
    return int((await redis.xpending(stream, "tracking"))["pending"])


async def test_a_worker_killed_between_publishing_and_saving_loses_nothing(
    tracking: Tracking, pool: asyncpg.Pool, start_worker: StartWorker
) -> None:
    redis = tracking.redis
    doomed = await start_worker()

    async def published_times(count: int) -> bool:
        return len(await published(redis)) == count

    async def save_is_blocked() -> bool:
        return bool(await pool.fetch("SELECT 1 FROM pg_stat_activity WHERE wait_event_type='Lock'"))

    async def nothing_pending() -> bool:
        return await pending(redis) == 0

    # Reading stays possible, so the worker gets as far as the save and waits there.
    async with pool.acquire() as blocker, blocker.transaction():
        await blocker.execute("LOCK TABLE tracking.last_positions IN EXCLUSIVE MODE")
        await publish(redis, report(0, 400))
        await eventually(lambda: published_times(1))
        await eventually(save_is_blocked)
        doomed.kill()
        await doomed.wait()
        # Otherwise PostgreSQL would finish the write of the dead worker once unlocked.
        assert await blocker.fetch(
            "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
            "WHERE wait_event_type = 'Lock'"
        )
    assert await tracking.store.load([VEHICLE]) == {}
    assert await pending(redis) == 1

    await start_worker()

    await eventually(lambda: published_times(2))
    await eventually(nothing_pending)
    first, repeated = await published(redis)
    assert (repeated.id, repeated.data) == (first.id, first.data)
    assert await stored_progress(tracking) == first.data.progress_meters


async def test_one_fault_kills_one_of_two_workers_and_no_position_is_lost(
    tracking: Tracking, start_worker: StartWorker
) -> None:
    redis = tracking.redis
    workers = [await start_worker(), await start_worker()]
    vehicles = [f"BUS-{number:03}" for number in range(24)]

    async def split() -> bool:
        return sorted((await owners(redis)).values()) == [4, 4]

    async def all_at(progress: float) -> bool:
        stored = await tracking.store.load(vehicles)
        return len(stored) == len(vehicles) and all(
            abs(last.progress_meters - progress) < 0.5 for last in stored.values()
        )

    async def one_owns_everything() -> bool:
        return list((await owners(redis)).values()) == [PARTITION_COUNT]

    await eventually(split)
    await publish(redis, *(report(0, 400, vehicle=vehicle) for vehicle in vehicles))
    await eventually(lambda: all_at(400))

    await redis.lpush(FAULT_LIST, "1")
    await publish(redis, *(report(2, 450, vehicle=vehicle) for vehicle in vehicles))

    exits = [asyncio.create_task(worker.wait()) for worker in workers]
    done, alive = await asyncio.wait(exits, timeout=10, return_when=asyncio.FIRST_COMPLETED)
    assert [task.result() for task in done] == [1]
    # The promise of ADR 2: about five seconds of lease, never more than seven.
    await eventually(one_owns_everything, within=7)
    await eventually(lambda: all_at(450))
    assert not any(task.done() for task in alive)
    assert await redis.llen(FAULT_LIST) == 0
    for task in alive:
        task.cancel()

"""The service against real Redis and PostgreSQL, checked against the contracts."""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import asyncpg
import httpx
import pytest
import yaml
from arrivals.application.ports import Changes
from arrivals.application.process_movements import ProcessMovements
from arrivals.domain.model import ArrivalModel
from arrivals.entrypoints.stream import MovementHandler
from arrivals.infrastructure.postgres import PostgresArrivalsStore, migrate
from arrivals.main import GROUP, build_app
from arrivals.settings import Settings
from arrivals_builders import ROUTE, at, movement
from arrivals_fakes import MemoryPublisher, moved
from jsonschema import Draft202012Validator, FormatChecker
from pydantic import TypeAdapter
from redis.asyncio import Redis
from yaviene_platform.consumer import ConsumerTimings, PartitionedConsumer
from yaviene_platform.contracts import Channel, Direction, VehicleMoved
from yaviene_platform.network import Line, LineDirection, Stop
from yaviene_platform.partitions import PARTITION_COUNT, stream_name
from yaviene_platform.publisher import EventPublisher
from yaviene_platform.testing import FakeClock

pytestmark = pytest.mark.integration

CONTRACTS = Path(__file__).parents[4] / "contracts"
FAST = ConsumerTimings(lease_ttl=1.0, poll_interval=0.02)

LINE = Line(
    id="line",
    code="L",
    name="Line",
    system="trolebus",
    south_terminal="A",
    north_terminal="B",
    directions=(
        LineDirection(
            Direction.NORTHBOUND,
            1500.0,
            ((-78.5, -0.2),),
            tuple(Stop(s.id, s.id, -0.2, -78.5, s.progress_meters) for s in ROUTE.stops),
        ),
    ),
)


def serve_network(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/v1/lines":
        return httpx.Response(200, json=[{"id": LINE.id}])
    return httpx.Response(200, content=TypeAdapter(Line).dump_json(LINE, by_alias=True))


def clock() -> FakeClock:
    return FakeClock(at(600))


@pytest.fixture
async def pool(postgres_dsn: str) -> AsyncIterator[asyncpg.Pool]:
    async with asyncpg.create_pool(postgres_dsn, min_size=1, max_size=2) as pool:
        await pool.execute("DROP SCHEMA IF EXISTS arrivals CASCADE")
        await migrate(pool)
        yield pool


@pytest.fixture
def store(pool: asyncpg.Pool) -> PostgresArrivalsStore:
    return PostgresArrivalsStore(pool)


async def eventually(condition: Callable[[], Awaitable[bool]], within: float = 20.0) -> None:
    async with asyncio.timeout(within):
        while not await condition():  # noqa: ASYNC110 - the state lives in another system
            await asyncio.sleep(0.02)


async def published(redis: Redis) -> list[dict[str, Any]]:
    streams = [stream_name(Channel.ARRIVALS_PREDICTED, number) for number in range(PARTITION_COUNT)]
    return [
        json.loads(fields["event"])
        for stream in streams
        for _, fields in await redis.xrange(stream)
    ]


async def all_acknowledged(redis: Redis) -> bool:
    """Every stream that has movements was read to its end by the group."""
    for number in range(PARTITION_COUNT):
        stream = stream_name(Channel.VEHICLES_MOVED, number)
        if not await redis.exists(stream):
            continue
        groups = await redis.xinfo_groups(stream)
        if not groups or groups[0]["pending"] or groups[0]["lag"]:
            return False
    return True


async def send(redis: Redis, *events: Any) -> None:
    await EventPublisher(redis).publish(Channel.VEHICLES_MOVED, events)


@asynccontextmanager
async def running_service(
    postgres_dsn: str, redis_url: str, failures: list[BaseException | None]
) -> AsyncIterator[httpx.AsyncClient]:
    app = build_app(
        Settings(database_url=postgres_dsn, redis_url=redis_url, network_url="http://network"),
        clock=clock(),
        on_failure=failures.append,
        network_transport=httpx.MockTransport(serve_network),
    )
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://arrivals"
        ) as client,
    ):
        yield client


def assert_follows_schema(event: dict[str, Any]) -> None:
    for name, instance in [("envelope", event), ("arrivals-predicted", event["data"])]:
        schema = json.loads(
            (CONTRACTS / "events" / f"{name}.schema.json").read_text(encoding="utf-8")
        )
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(instance)


def assert_follows_openapi(response: httpx.Response) -> None:
    document = yaml.safe_load((CONTRACTS / "openapi" / "arrivals.yaml").read_text("utf-8"))
    content = document["paths"]["/v1/accuracy"]["get"]["responses"]["200"]["content"]
    Draft202012Validator(content["application/json"]["schema"]).validate(response.json())


async def test_movements_become_predictions_and_measurements(
    pool: asyncpg.Pool, postgres_dsn: str, redis_url: str, redis_client: Redis
) -> None:
    failures: list[BaseException | None] = []
    await send(redis_client, moved(0, 400), moved(20, 600))

    async with running_service(postgres_dsn, redis_url, failures) as client:
        await eventually(lambda: all_acknowledged(redis_client))
        response = await client.get("/v1/accuracy")

    events = await published(redis_client)
    assert len(events) == 2
    for event in events:
        assert_follows_schema(event)
    assert_follows_openapi(response)
    assert response.json()["observedArrivals"] == 1
    assert [bucket["horizonMinutes"] for bucket in response.json()["buckets"]] == ["0-3"]
    assert failures == []


async def test_no_observations_gives_no_buckets(
    pool: asyncpg.Pool, postgres_dsn: str, redis_url: str, redis_client: Redis
) -> None:
    async with running_service(postgres_dsn, redis_url, []) as client:
        response = await client.get("/v1/accuracy")

    assert_follows_openapi(response)
    assert response.json()["buckets"] == []


async def test_a_redelivered_movement_is_counted_once(
    pool: asyncpg.Pool, postgres_dsn: str, redis_url: str, redis_client: Redis
) -> None:
    events = [moved(0, 400), moved(20, 600)]
    await send(redis_client, *events)

    async with running_service(postgres_dsn, redis_url, []) as client:
        await eventually(lambda: all_acknowledged(redis_client))
        first = (await client.get("/v1/accuracy")).json()
        await send(redis_client, *events)
        await eventually(lambda: all_acknowledged(redis_client))
        again = (await client.get("/v1/accuracy")).json()

    assert again == first
    assert again["observedArrivals"] == 1
    assert len(await published(redis_client)) == 2


async def test_a_restart_predicts_as_if_nothing_had_happened(
    store: PostgresArrivalsStore,
) -> None:
    path = [(0, 400), (20, 600), (90, 900), (130, 1100), (133, 1120), (140, 1150)]
    uninterrupted = ArrivalModel([ROUTE])
    first = ArrivalModel([ROUTE])
    changes = Changes()
    for seconds, meters in path[:4]:
        uninterrupted.apply(movement(seconds, meters))
        step = first.apply(movement(seconds, meters))
        assert step is not None
        changes.add(step)
    await store.save(changes, expire_before=at(-3600))

    restarted = ArrivalModel([ROUTE], await store.load())

    assert restarted.apply(movement(130, 1100)) is None
    for seconds, meters in [*path[4:], (200, 1510)]:
        assert restarted.apply(movement(seconds, meters)) == uninterrupted.apply(
            movement(seconds, meters)
        )


async def test_predictions_older_than_a_day_are_deleted(
    pool: asyncpg.Pool, store: PostgresArrivalsStore
) -> None:
    step = ArrivalModel([ROUTE]).apply(movement(0, 100))
    assert step is not None
    changes = Changes()
    changes.add(step)
    await store.save(changes, expire_before=at(0))

    await store.save(Changes(), expire_before=at(0) + timedelta(hours=24))

    assert await pool.fetchval("SELECT count(*) FROM arrivals.predictions") == 0


class LosesTheDatabase(PostgresArrivalsStore):
    async def save(self, changes: Changes, expire_before: datetime) -> None:
        raise ConnectionError("database is down")


@asynccontextmanager
async def consuming(
    redis: Redis,
    store: PostgresArrivalsStore,
    publisher: EventPublisher | MemoryPublisher,
    failures: list[BaseException | None],
) -> AsyncIterator[None]:
    model = ArrivalModel([ROUTE], await store.load())
    process = ProcessMovements(model, store, publisher, clock())
    consumer = PartitionedConsumer[VehicleMoved](
        redis,
        GROUP,
        Channel.VEHICLES_MOVED,
        MovementHandler(process, failures.append),
        "worker",
        timings=FAST,
    )
    task = asyncio.create_task(consumer.run())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


async def test_a_crash_between_publishing_and_saving_loses_nothing(
    pool: asyncpg.Pool, store: PostgresArrivalsStore, redis_client: Redis
) -> None:
    events: Sequence[Any] = [moved(0, 400), moved(20, 600)]
    await send(redis_client, *events)
    failures: list[BaseException | None] = []
    publisher = EventPublisher(redis_client)

    async with consuming(redis_client, LosesTheDatabase(pool), publisher, failures):
        await eventually(lambda: _true(bool(failures)))
    before = await published(redis_client)
    assert (await store.load()).trips == {}
    assert not await all_acknowledged(redis_client)

    async with consuming(redis_client, store, publisher, []):
        await eventually(lambda: all_acknowledged(redis_client))

    after = await published(redis_client)
    assert [type(error) for error in failures] == [ConnectionError]
    assert [event["id"] for event in after[len(before) :]] == [event["id"] for event in before]
    assert after[len(before) :] == before
    observed = await store.observed_since(at(0))
    assert [item.record.arrival.stop_id for item in observed] == ["s1"]


async def _true(value: bool) -> bool:
    return value


async def test_a_dead_consumer_is_reported(
    pool: asyncpg.Pool, postgres_dsn: str, redis_url: str
) -> None:
    failures: list[BaseException | None] = []
    app = build_app(
        Settings(database_url=postgres_dsn, redis_url=redis_url, network_url="http://network"),
        on_failure=failures.append,
        network_transport=httpx.MockTransport(lambda _: httpx.Response(200, json="garbage")),
    )

    async with app.router.lifespan_context(app):
        await eventually(lambda: _true(bool(failures)))

    assert failures[0] is not None

from collections.abc import AsyncIterator
from datetime import timedelta
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from live.application.operations import GetPipeline, RequestFault
from live.domain.activity import Activity
from live.domain.pipeline import ConsumerProgress, PartitionOwner, pipeline_status
from live.domain.values import Direction, VehiclePosition
from live.entrypoints.http import create_app
from live.entrypoints.operations import operations_router
from redis.exceptions import ConnectionError as RedisConnectionError
from yaviene_platform.testing import FakeClock


class FakeRedisSide:
    """The probe and the switch, in memory."""

    def __init__(self) -> None:
        self.down = False
        self.cooldown_left: int | None = None
        self.crashes = 0

    async def consumer_progress(self, group: str, channel: str) -> ConsumerProgress:
        if self.down:
            raise RedisConnectionError("down")
        return ConsumerProgress(group, 0, 1)

    async def partition_owners(self, group: str) -> tuple[PartitionOwner, ...]:
        return (PartitionOwner(0, "worker-a"), PartitionOwner(1, None))

    async def claim_cooldown(self, seconds: int) -> int | None:
        left, self.cooldown_left = self.cooldown_left, seconds
        return left

    async def request_crash(self, expires_in: int) -> None:
        self.crashes += 1


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def activity() -> Activity:
    return Activity()


@pytest.fixture
def redis_side() -> FakeRedisSide:
    return FakeRedisSide()


def client_of(
    redis_side: FakeRedisSide, activity: Activity, clock: FakeClock, *, enabled: bool
) -> AsyncClient:
    router = operations_router(
        GetPipeline(redis_side, activity, clock), RequestFault(redis_side, enabled=enabled)
    )
    transport = ASGITransport(app=create_app(router))
    return AsyncClient(transport=transport, base_url="http://live")


@pytest.fixture
async def client(
    redis_side: FakeRedisSide, activity: Activity, clock: FakeClock
) -> AsyncIterator[AsyncClient]:
    async with client_of(redis_side, activity, clock, enabled=True) as client:
        yield client


@pytest.mark.parametrize(
    ("silence", "lag", "status"),
    [
        (None, 0, "stopped"),
        (10, 0, "stopped"),
        (9, 201, "delayed"),
        (9, 200, "flowing"),
        (30, 500, "stopped"),
    ],
)
def test_status(silence: int | None, lag: int, status: str) -> None:
    now = FakeClock().now()
    last = None if silence is None else now - timedelta(seconds=silence)

    assert pipeline_status(last, now, [ConsumerProgress("tracking", lag, 0)]) == status


async def test_the_pipeline_report(
    client: AsyncClient, activity: Activity, clock: FakeClock
) -> None:
    position = VehiclePosition(
        "BUS-1", UUID(int=1), "x", Direction.NORTHBOUND, clock.now(), 0, 0, 0, 0, 0
    )
    activity.record(position, clock.now())

    report = (await client.get("/v1/operations/pipeline")).json()

    assert report["status"] == "flowing"
    assert report["activeVehicles"] == 1
    assert report["lastMovementAt"] == "2026-01-01T00:00:00Z"
    assert report["consumers"][1] == {"group": "arrivals", "lag": 0, "pending": 1}
    assert report["partitions"][1] == {"partition": 1, "owner": None}


async def test_an_unreachable_redis_is_a_problem(
    client: AsyncClient, redis_side: FakeRedisSide
) -> None:
    redis_side.down = True

    response = await client.get("/v1/operations/pipeline")

    assert response.status_code == 503
    assert response.headers["content-type"] == "application/problem+json"


async def test_an_accepted_fault(client: AsyncClient, redis_side: FakeRedisSide) -> None:
    response = await client.post("/v1/operations/faults")

    assert response.status_code == 202
    assert redis_side.crashes == 1


async def test_a_disabled_fault_touches_nothing(
    redis_side: FakeRedisSide, activity: Activity, clock: FakeClock
) -> None:
    async with client_of(redis_side, activity, clock, enabled=False) as client:
        response = await client.post("/v1/operations/faults")

    assert response.status_code == 403
    assert response.headers["content-type"] == "application/problem+json"
    assert (redis_side.cooldown_left, redis_side.crashes) == (None, 0)


async def test_a_fault_too_soon_says_when_to_retry(
    client: AsyncClient, redis_side: FakeRedisSide
) -> None:
    redis_side.cooldown_left = 25

    response = await client.post("/v1/operations/faults")

    assert response.status_code == 429
    assert response.headers["retry-after"] == "25"
    assert response.headers["content-type"] == "application/problem+json"
    assert redis_side.crashes == 0

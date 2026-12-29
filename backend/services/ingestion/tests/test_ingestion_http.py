"""The HTTP behaviour and the backlog monitor, without Redis."""

import asyncio
from collections.abc import AsyncIterator, Sequence
from contextlib import suppress
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient, Response
from ingestion.application.backlog import REFRESH_SECONDS, BacklogMonitor
from ingestion.application.report_positions import ReportPositions
from ingestion.domain.errors import QueueUnavailableError
from ingestion.entrypoints.http import create_app
from ingestion.settings import Settings
from pydantic import ValidationError
from yaviene_platform.contracts import Event, PositionReported
from yaviene_platform.testing import FakeClock

KEY = "secret-key"
AUTH = {"X-Device-Key": KEY}
LIMIT = 10
POSITION: dict[str, Any] = {
    "vehicleId": "BUS-001",
    "tripId": "6f1c0b9e-1111-4222-8333-444455556666",
    "lineId": "trole-c1",
    "direction": "northbound",
    "recordedAt": "2026-01-01T00:00:00.250Z",
    "latitude": -0.21,
    "longitude": -78.5,
    "speedKmh": 20,
}


class FakeQueue:
    def __init__(self) -> None:
        self.published: list[Event[PositionReported]] = []
        self.down = False

    async def publish(self, events: Sequence[Event[PositionReported]]) -> None:
        if self.down:
            raise QueueUnavailableError
        self.published.extend(events)


class FakeProbe:
    def __init__(self) -> None:
        self.value: int | None = 0
        self.measures = 0

    async def backlog(self) -> int:
        self.measures += 1
        if self.value is None:
            raise QueueUnavailableError
        return self.value


@pytest.fixture
def queue() -> FakeQueue:
    return FakeQueue()


@pytest.fixture
def probe() -> FakeProbe:
    return FakeProbe()


@pytest.fixture
def monitor(probe: FakeProbe) -> BacklogMonitor:
    return BacklogMonitor(probe, LIMIT, FakeClock())


@pytest.fixture
async def client(queue: FakeQueue, monitor: BacklogMonitor) -> AsyncIterator[AsyncClient]:
    app = create_app(ReportPositions(queue, monitor), KEY)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://ingestion") as client:
        yield client


async def post(client: AsyncClient, *positions: Any) -> Response:
    return await client.post("/v1/positions", json={"positions": positions}, headers=AUTH)


async def test_a_valid_batch_is_queued_with_deterministic_ids(
    client: AsyncClient, queue: FakeQueue
) -> None:
    response = await post(client, POSITION)

    assert response.status_code == 202
    assert response.json() == {"accepted": 1, "rejected": []}
    assert [event.id for event in queue.published] == ["BUS-001:1767225600250"]


@pytest.mark.parametrize("key", [None, b"wrong", "clé".encode()])
async def test_a_wrong_key_queues_nothing(
    client: AsyncClient, queue: FakeQueue, key: bytes | None
) -> None:
    headers = {} if key is None else {"X-Device-Key": key}

    response = await client.post("/v1/positions", json={"positions": [POSITION]}, headers=headers)

    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert not queue.published


@pytest.mark.parametrize(
    ("item", "field"),
    [
        (POSITION | {"latitude": 200}, "latitude"),
        (POSITION | {"latitude": "1"}, "latitude"),
        (POSITION | {"vehicleId": "a"}, "vehicleId"),
        (POSITION | {"recordedAt": "2026-01-01T00:00:00"}, "recordedAt"),
        (POSITION | {"extra": 1}, "extra"),
        ({key: value for key, value in POSITION.items() if key != "tripId"}, "tripId"),
        (None, "object"),
    ],
)
async def test_an_invalid_item_is_reported_by_index_and_reason(
    client: AsyncClient, queue: FakeQueue, item: Any, field: str
) -> None:
    response = await post(client, POSITION, item)

    body = response.json()
    assert (response.status_code, body["accepted"]) == (202, 1)
    assert [rejection["index"] for rejection in body["rejected"]] == [1]
    assert field in body["rejected"][0]["reason"]
    assert len(queue.published) == 1


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"not json",
        b"[]",
        b"{}",
        b'{"positions": []}',
        b'{"positions": {}}',
        b'{"positions": [' + b",".join([b"{}"] * 501) + b"]}",
    ],
    ids=["empty", "not json", "not an object", "missing", "no items", "not a list", "501 items"],
)
async def test_a_malformed_batch_is_a_problem(client: AsyncClient, body: bytes) -> None:
    response = await client.post("/v1/positions", content=body, headers=AUTH)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"


async def test_five_hundred_positions_fit_in_a_batch(client: AsyncClient) -> None:
    response = await post(client, *[POSITION] * 500)

    assert response.json()["accepted"] == 500


@pytest.mark.parametrize(("backlog", "status"), [(LIMIT, 202), (LIMIT + 1, 503)])
async def test_only_a_backlog_over_the_limit_refuses_positions(
    client: AsyncClient,
    probe: FakeProbe,
    monitor: BacklogMonitor,
    backlog: int,
    status: int,
) -> None:
    probe.value = backlog
    await monitor.refresh()

    response = await post(client, POSITION)

    assert response.status_code == status
    assert ("retry-after" in response.headers) == (status == 503)


async def test_requests_do_not_measure_the_backlog(client: AsyncClient, probe: FakeProbe) -> None:
    await post(client, POSITION)

    assert probe.measures == 0


async def test_an_unreachable_queue_asks_to_retry(client: AsyncClient, queue: FakeQueue) -> None:
    queue.down = True

    response = await post(client, POSITION)

    assert response.status_code == 503
    assert response.headers["retry-after"] == "2"
    assert response.headers["content-type"] == "application/problem+json"


async def test_a_failed_measure_keeps_the_last_one(
    probe: FakeProbe, monitor: BacklogMonitor
) -> None:
    probe.value = LIMIT + 1
    await monitor.refresh()
    probe.value = None
    await monitor.refresh()

    assert monitor.saturated


async def test_the_monitor_measures_every_second_and_recovers(probe: FakeProbe) -> None:
    clock = FakeClock()
    monitor = BacklogMonitor(probe, LIMIT, clock)

    async def until_measured(times: int) -> None:
        for _ in range(100):
            if probe.measures >= times:
                return
            await asyncio.sleep(0)
        pytest.fail("the monitor stopped measuring")

    probe.value = None
    running = asyncio.create_task(monitor.run())
    await until_measured(2)
    probe.value = LIMIT + 1
    await until_measured(probe.measures + 2)

    running.cancel()
    with suppress(asyncio.CancelledError):
        await running
    assert monitor.saturated
    assert set(clock.sleeps) == {REFRESH_SECONDS}


@pytest.mark.parametrize("key", [None, ""])
def test_the_device_key_is_required(monkeypatch: pytest.MonkeyPatch, key: str | None) -> None:
    monkeypatch.delenv("DEVICE_KEY", raising=False)
    if key is not None:
        monkeypatch.setenv("DEVICE_KEY", key)

    with pytest.raises(ValidationError, match="device_key"):
        Settings(redis_url="redis://localhost")


async def test_health(client: AsyncClient) -> None:
    assert (await client.get("/health")).status_code == 200

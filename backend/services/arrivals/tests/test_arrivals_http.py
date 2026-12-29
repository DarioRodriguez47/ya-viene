"""The HTTP behaviour that needs no database."""

from collections.abc import AsyncIterator

import pytest
from arrivals.application.get_accuracy import GetAccuracy
from arrivals.application.ports import ObservedPrediction
from arrivals.domain.horizon import Horizon
from arrivals.domain.measurement import PredictionRecord
from arrivals.domain.prediction import Arrival
from arrivals.entrypoints.http import create_app
from arrivals_builders import TRIP, at
from arrivals_fakes import MemoryStore
from httpx import ASGITransport, AsyncClient
from yaviene_platform.testing import FakeClock


def observed(stop: str, horizon: Horizon, expected: float, seen: float) -> ObservedPrediction:
    arrival = Arrival(stop, at(expected - 10), at(expected), at(expected + 10))
    return ObservedPrediction(PredictionRecord(TRIP, horizon, arrival, at(100)), at(seen))


@pytest.fixture
def store() -> MemoryStore:
    return MemoryStore()


@pytest.fixture
async def client(store: MemoryStore) -> AsyncIterator[AsyncClient]:
    app = create_app(GetAccuracy(store, FakeClock(at(3600))))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://arrivals") as client:
        yield client


async def test_no_observations_means_no_buckets(client: AsyncClient, store: MemoryStore) -> None:
    response = await client.get("/v1/accuracy")

    assert response.json() == {"windowMinutes": 60, "observedArrivals": 0, "buckets": []}
    assert store.asked_since == at(0)


async def test_an_arrival_backs_every_horizon_but_counts_once(
    client: AsyncClient, store: MemoryStore
) -> None:
    store.observed = [
        observed("s1", Horizon.NEAR, expected=60, seen=65),
        observed("s1", Horizon.MID, expected=200, seen=65),
    ]

    report = (await client.get("/v1/accuracy")).json()

    assert report["observedArrivals"] == 1
    assert report["buckets"][0] == {
        "horizonMinutes": "0-3",
        "samples": 1,
        "meanAbsoluteErrorSeconds": 5.0,
        "baselineErrorSeconds": 35.0,
        "intervalCoverage": 1.0,
    }
    assert [bucket["horizonMinutes"] for bucket in report["buckets"]] == ["0-3", "3-10"]


async def test_health(client: AsyncClient) -> None:
    assert (await client.get("/health")).status_code == 200


async def test_errors_are_problems(client: AsyncClient) -> None:
    response = await client.get("/v1/nothing")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"

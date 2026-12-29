from typing import Any

from httpx import ASGITransport, AsyncClient
from ingestion.entrypoints import http
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader

POSITION: dict[str, Any] = {
    "vehicleId": "BUS-001",
    "tripId": "6f1c0b9e-1111-4222-8333-444455556666",
    "lineId": "trole-c1",
    "direction": "northbound",
    "recordedAt": "2026-01-01T00:00:00Z",
    "latitude": -0.21,
    "longitude": -78.5,
    "speedKmh": 20,
}


class SilentReport:
    async def __call__(self, positions: object) -> None:
        return None


async def test_counts_accepted_and_rejected_positions(monkeypatch: Any) -> None:
    reader = InMemoryMetricReader()
    provider = MeterProvider(metric_readers=[reader])
    monkeypatch.setattr(http.metrics, "get_meter", provider.get_meter)
    app = http.create_app(SilentReport(), "key")  # type: ignore[arg-type]

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://ingestion") as client:
        await client.post(
            "/v1/positions",
            json={"positions": [POSITION, POSITION | {"latitude": 200}, POSITION]},
            headers={"X-Device-Key": "key"},
        )

    data = reader.get_metrics_data()
    (metric,) = data.resource_metrics[0].scope_metrics[0].metrics
    assert {p.attributes["outcome"]: p.value for p in metric.data.data_points} == {
        "accepted": 2,
        "rejected": 1,
    }

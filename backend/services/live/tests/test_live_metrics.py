from datetime import timedelta
from typing import Any

import pytest
from live.domain.pipeline import ConsumerProgress
from live.entrypoints import events
from live.infrastructure.lag_metrics import LAG_GAUGE, ConsumerLagGauge
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from yaviene_platform.contracts import Channel
from yaviene_platform.testing import FakeClock


class IgnoringHub:
    def move(self, position: Any) -> None:
        return None


class FixedProbe:
    async def consumer_progress(self, group: str, channel: str) -> ConsumerProgress:
        return ConsumerProgress(group, lag=7, pending=3)

    async def partition_owners(self, group: str) -> tuple[()]:
        return ()


class Recorder:
    def __init__(self) -> None:
        self.values: list[float] = []

    def record(self, value: float) -> None:
        self.values.append(value)


def test_measures_the_delay_from_the_recording_to_the_view(
    monkeypatch: pytest.MonkeyPatch, moved: Any
) -> None:
    clock, delay = FakeClock(), Recorder()
    monkeypatch.setattr(events, "_delay", delay)
    event = moved(clock.now() - timedelta(seconds=2))

    events.EventHandler(IgnoringHub(), clock).handle(Channel.VEHICLES_MOVED, event.to_json())  # type: ignore[arg-type]

    assert delay.values == [2.0]


async def test_the_lag_of_a_group_counts_unread_and_unacknowledged_events() -> None:
    reader = InMemoryMetricReader()
    meter = MeterProvider(metric_readers=[reader]).get_meter("test")
    gauge = ConsumerLagGauge(FixedProbe(), [("tracking", "positions.reported")], meter)

    await gauge.measure()

    (metric,) = reader.get_metrics_data().resource_metrics[0].scope_metrics[0].metrics
    assert metric.name == LAG_GAUGE
    assert [(p.attributes["group"], p.value) for p in metric.data.data_points] == [("tracking", 10)]

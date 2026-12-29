"""Every event derived from a traced one is published under a span of its own."""

from typing import Any

import pytest
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from yaviene_platform import publisher
from yaviene_platform.contracts import Channel, event_from_json

TRACE_ID = "0af7651916cd43dd8448eb211c80319c"
PARENT_ID = "b7ad6b7169203331"
TRACEPARENT = f"00-{TRACE_ID}-{PARENT_ID}-01"


class RecordingPipeline:
    def __init__(self) -> None:
        self.added: list[str] = []

    async def __aenter__(self) -> "RecordingPipeline":
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    def xadd(self, _: str, fields: dict[str, str], **__: object) -> None:
        self.added.append(fields["event"])

    async def execute(self) -> None:
        return None


class RecordingRedis:
    def __init__(self) -> None:
        self.recorded = RecordingPipeline()

    def pipeline(self, **_: object) -> RecordingPipeline:
        return self.recorded


@pytest.fixture
def spans(monkeypatch: pytest.MonkeyPatch) -> InMemorySpanExporter:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(publisher, "_tracer", provider.get_tracer("test"))
    return exporter


async def published(*events: Any) -> list[Any]:
    redis = RecordingRedis()
    await publisher.EventPublisher(redis).publish(Channel.POSITIONS_REPORTED, events)  # type: ignore[arg-type]
    return [event_from_json(Channel.POSITIONS_REPORTED, raw) for raw in redis.recorded.added]


def forwarded(exporter: InMemorySpanExporter) -> list[ReadableSpan]:
    return [s for s in exporter.get_finished_spans() if s.name.startswith("forward ")]


async def test_each_position_gets_a_child_span_and_carries_its_context(
    spans: InMemorySpanExporter, position_event
) -> None:
    events = [
        position_event(vehicle).model_copy(update={"traceparent": TRACEPARENT})
        for vehicle in ("AAA", "BBB")
    ]

    sent = await published(*events)

    children = forwarded(spans)
    assert [child.attributes["vehicle.id"] for child in children] == ["AAA", "BBB"]
    for event, child in zip(sent, children, strict=True):
        assert format(child.parent.span_id, "016x") == PARENT_ID
        assert event.traceparent == f"00-{TRACE_ID}-{child.context.span_id:016x}-01"


async def test_an_unsampled_trace_stays_unsampled(
    spans: InMemorySpanExporter, monkeypatch: pytest.MonkeyPatch, position_event
) -> None:
    monkeypatch.setenv("OTEL_TRACES_SAMPLER", "parentbased_always_on")
    provider = TracerProvider()
    monkeypatch.setattr(publisher, "_tracer", provider.get_tracer("test"))
    unsampled = position_event().model_copy(update={"traceparent": f"00-{TRACE_ID}-{PARENT_ID}-00"})

    (event,) = await published(unsampled)

    assert event.traceparent.endswith("-00")


async def test_an_event_without_a_trace_gets_no_span_of_its_own(
    spans: InMemorySpanExporter, position_event
) -> None:
    await published(position_event())

    assert forwarded(spans) == []

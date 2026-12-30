import asyncio
from typing import Any

import pytest
from live.entrypoints.events import EventHandler
from live.infrastructure.event_feed import RedisEventFeed
from opentelemetry import trace
from redis.exceptions import ConnectionError as RedisConnectionError
from yaviene_platform.contracts import Channel
from yaviene_platform.testing import FakeClock

TRACE_ID = "0af7651916cd43dd8448eb211c80319c"


class RecordingHub:
    def __init__(self) -> None:
        self.positions: list[Any] = []
        self.trace_ids: list[str] = []

    def move(self, position: Any) -> None:
        self.positions.append(position)
        context = trace.get_current_span().get_span_context()
        self.trace_ids.append(format(context.trace_id, "032x"))


@pytest.mark.parametrize(
    "raw",
    [None, "", "not json", "{}", '{"id":"x","type":"vehicle.moved","data":{}}', "\ufffd"],
)
def test_malformed_events_are_skipped(raw: str | None) -> None:
    hub = RecordingHub()

    EventHandler(hub).handle(Channel.VEHICLES_MOVED, raw)  # type: ignore[arg-type]

    assert hub.positions == []


@pytest.mark.parametrize(("endpoint", "trace_id"), [("http://collector", TRACE_ID), ("", "0" * 32)])
def test_the_trace_of_the_event_is_continued_only_with_telemetry_on(
    moved: Any, monkeypatch: pytest.MonkeyPatch, endpoint: str, trace_id: str
) -> None:
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", endpoint)
    hub = RecordingHub()
    event = moved(FakeClock().now()).model_copy(
        update={"traceparent": f"00-{TRACE_ID}-b7ad6b7169203331-01"}
    )

    EventHandler(hub).handle(Channel.VEHICLES_MOVED, event.to_json())  # type: ignore[arg-type]

    assert hub.trace_ids == [trace_id]


class FlakyRedis:
    """Fails the first read of each kind, then serves one entry and goes quiet."""

    def __init__(self) -> None:
        self.failed: set[str] = set()
        self.cursors: list[str] = []
        self.settled = asyncio.Event()

    def _fail_once(self, command: str) -> None:
        if command not in self.failed:
            self.failed.add(command)
            raise RedisConnectionError("down")

    async def xrange(self, stream: str, min: str) -> list[tuple[str, dict[str, str]]]:
        self._fail_once("xrange")
        if stream == "vehicles.moved.0" and min == "(1767225510000-0":
            return [("1767225599000-0", {"event": "replayed"})]
        return []

    async def xread(self, streams: dict[str, str], **_: Any) -> list[Any]:
        self._fail_once("xread")
        self.cursors.append(streams["vehicles.moved.0"])
        if len(self.cursors) == 3:
            self.settled.set()
        if streams["vehicles.moved.0"] == "1767225599000-0":
            return [("vehicles.moved.0", [("1767225600000-0", {"event": "live"})])]
        await asyncio.sleep(0)
        return []


async def test_the_feed_resumes_where_it_was_after_redis_fails() -> None:
    redis, clock = FlakyRedis(), FakeClock()
    seen: list[str | None] = []
    feed = RedisEventFeed(redis, lambda _, raw: seen.append(raw), clock)  # type: ignore[arg-type]
    caught_up = asyncio.Event()

    task = asyncio.create_task(feed.run(caught_up))
    async with asyncio.timeout(5):
        await redis.settled.wait()
    task.cancel()

    assert caught_up.is_set()
    assert seen == ["replayed", "live"]
    assert redis.cursors[:3] == ["1767225599000-0", "1767225600000-0", "1767225600000-0"]
    assert clock.sleeps == [1.0, 1.0]

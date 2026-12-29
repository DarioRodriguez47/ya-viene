from collections.abc import Sequence

from opentelemetry import trace
from redis.asyncio import Redis

from yaviene_platform.contracts import Channel, Event, VehicleData
from yaviene_platform.partitions import partition_of, stream_name
from yaviene_platform.telemetry import inject_traceparent, position_spans

STREAM_MAXLEN = 20_000
EVENT_FIELD = "event"

_tracer = trace.get_tracer(__name__)


class EventPublisher:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def publish[T: VehicleData](self, channel: Channel, events: Sequence[Event[T]]) -> None:
        """Append the events, keeping the order given within each vehicle."""
        if not events:
            return
        with (
            _tracer.start_as_current_span(f"publish {channel}", kind=trace.SpanKind.PRODUCER),
            position_spans(_tracer, f"forward {channel}", events) as traced,
        ):
            await self._append(channel, traced)

    async def _append[T: VehicleData](self, channel: Channel, events: Sequence[Event[T]]) -> None:
        async with self._redis.pipeline(transaction=False) as pipeline:
            for event in events:
                stream = stream_name(channel, partition_of(event.data.vehicle_id))
                pipeline.xadd(
                    stream,
                    {EVENT_FIELD: inject_traceparent(event).to_json()},
                    maxlen=STREAM_MAXLEN,
                    approximate=True,
                )
            await pipeline.execute()

import json

import pytest
from opentelemetry.sdk.trace import TracerProvider
from redis.asyncio import Redis
from yaviene_platform.contracts import Channel
from yaviene_platform.partitions import partition_of, stream_name
from yaviene_platform.publisher import EventPublisher
from yaviene_platform.telemetry import inject_traceparent


@pytest.mark.integration
async def test_publishes_in_order_to_the_partition_of_each_vehicle(
    redis_client: Redis, position_event
) -> None:
    events = [position_event(vehicle, second) for second in range(3) for vehicle in ("AAA", "BBB")]

    await EventPublisher(redis_client).publish(Channel.POSITIONS_REPORTED, events)

    for vehicle in ("AAA", "BBB"):
        stream = stream_name(Channel.POSITIONS_REPORTED, partition_of(vehicle))
        stored = [json.loads(fields["event"]) for _, fields in await redis_client.xrange(stream)]
        ids = [event["id"] for event in stored if event["data"]["vehicleId"] == vehicle]
        assert ids == [event.id for event in events if event.data.vehicle_id == vehicle]


@pytest.mark.integration
async def test_publishing_nothing_writes_nothing(redis_client: Redis) -> None:
    await EventPublisher(redis_client).publish(Channel.POSITIONS_REPORTED, [])

    assert await redis_client.dbsize() == 0


def test_stamps_the_current_trace_only_once(position_event) -> None:
    tracer = TracerProvider().get_tracer("test")
    event = position_event()

    with tracer.start_as_current_span("request") as span:
        stamped = inject_traceparent(event)
        with tracer.start_as_current_span("child"):
            restamped = inject_traceparent(stamped)

    assert format(span.get_span_context().trace_id, "032x") in str(stamped.traceparent)
    assert restamped.traceparent == stamped.traceparent
    assert inject_traceparent(event).traceparent is None

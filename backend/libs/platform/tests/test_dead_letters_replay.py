import asyncio
import json
import os
import sys
from collections.abc import AsyncIterator, Sequence

import pytest
from redis.asyncio import Redis
from yaviene_platform.consumer import PartitionedConsumer
from yaviene_platform.contracts import Channel, Event, PositionReported
from yaviene_platform.dead_letters import DeadLetter, RedisDeadLetters, replay
from yaviene_platform.partition_stream import Entry, PartitionStream
from yaviene_platform.partitions import dead_stream_name, partition_of, stream_name

pytestmark = pytest.mark.integration

CHANNEL = Channel.POSITIONS_REPORTED
DEAD = dead_stream_name(CHANNEL)
GROUP = "tracking"


class Recorder:
    def __init__(self) -> None:
        self.ids: list[str] = []

    async def handle(self, events: Sequence[Event[PositionReported]]) -> None:
        self.ids.extend(event.id for event in events)


@pytest.fixture
async def raw_redis(redis_client: Redis, redis_url: str) -> AsyncIterator[Redis]:
    async with Redis.from_url(redis_url) as client:
        yield client


async def set_aside(redis: Redis, event: str, vehicle: str = "BUS-001") -> None:
    """Dead-letter an event the way a consumer does."""
    partition = partition_of(vehicle)
    stream = PartitionStream(redis, GROUP, CHANNEL, partition, owner="w", batch_size=1)
    await stream.ensure_group()
    await stream.dead_letter(Entry("0-1", {"event": event}), "consumer was too old")


async def operator(redis_url: str, command: str) -> tuple[int, str, str]:
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "yaviene_platform.dead_letters",
        command,
        CHANNEL,
        env={**os.environ, "REDIS_URL": redis_url},
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, err = await asyncio.wait_for(process.communicate(), 30)
    assert process.returncode is not None
    return process.returncode, out.decode(), err.decode()


async def test_once_the_cause_is_fixed_the_events_are_processed_and_leave(
    redis_client: Redis, redis_url: str, position_event
) -> None:
    events = [position_event(vehicle) for vehicle in ("BUS-001", "BUS-002")]
    for event in events:
        await set_aside(redis_client, event.to_json(), event.data.vehicle_id)

    code, listed, _ = await operator(redis_url, "list")

    assert code == 0
    shown = [json.loads(line) for line in listed.splitlines()]
    assert [entry["event"] for entry in shown] == [event.to_json() for event in events]
    assert shown[0]["partition"] == str(partition_of("BUS-001"))
    assert shown[0]["reason"] == "consumer was too old"
    assert shown[0]["id"]

    code, report, _ = await operator(redis_url, "replay")

    assert (code, report.strip()) == (0, "replayed 2, kept 0")
    assert await redis_client.xlen(DEAD) == 0
    handler = Recorder()
    consumer = PartitionedConsumer(redis_client, GROUP, CHANNEL, handler, "worker-a")
    running = asyncio.create_task(consumer.run())
    try:
        async with asyncio.timeout(10):
            while len(handler.ids) < len(events):  # noqa: ASYNC110 - no signal to wait on
                await asyncio.sleep(0.02)
    finally:
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    assert sorted(handler.ids) == sorted(event.id for event in events)


async def test_events_that_are_still_invalid_stay_and_are_reported(
    redis_client: Redis, redis_url: str, position_event
) -> None:
    await set_aside(redis_client, "{not json")
    await set_aside(redis_client, position_event().to_json())
    ((broken_id, _), _) = await redis_client.xrange(DEAD)

    code, report, errors = await operator(redis_url, "replay")

    assert (code, report.strip()) == (1, "replayed 1, kept 1")
    assert f"kept {broken_id}: " in errors
    assert [fields["event"] for _, fields in await redis_client.xrange(DEAD)] == ["{not json"]
    stream = stream_name(CHANNEL, partition_of("BUS-001"))
    assert await redis_client.xlen(stream) == 1


async def test_replay_stops_at_the_entries_present_when_it_began(
    redis_client: Redis, raw_redis: Redis, position_event
) -> None:
    event = position_event().to_json()
    for _ in range(3):
        await set_aside(redis_client, event)

    class SetAsideAgain(RedisDeadLetters):
        """A consumer that rejects the event again as soon as it is back."""

        async def move(self, letter: DeadLetter, stream: str) -> None:
            await super().move(letter, stream)
            await set_aside(redis_client, event)

    # Pages smaller than the backlog, so that later pages could pick up the new arrivals.
    result = await replay(SetAsideAgain(raw_redis, CHANNEL, page_size=2), CHANNEL)

    assert result.sent == 3
    assert await redis_client.xlen(DEAD) == 3

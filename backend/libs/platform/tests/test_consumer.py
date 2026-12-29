import asyncio
import sys
from collections import Counter
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from pathlib import Path

import pytest
from redis.asyncio import Redis
from yaviene_platform.consumer import ConsumerTimings, PartitionedConsumer
from yaviene_platform.contracts import Channel, Event, PositionReported
from yaviene_platform.leases import lease_key
from yaviene_platform.partitions import PARTITION_COUNT, partition_of, stream_name
from yaviene_platform.publisher import EventPublisher
from yaviene_platform.testing import FakeClock

pytestmark = pytest.mark.integration

CHANNEL = Channel.POSITIONS_REPORTED
GROUP = "tracking"
FAST = ConsumerTimings(lease_ttl=1.0, poll_interval=0.02)
VEHICLE = "BUS-001"
PARTITION = partition_of(VEHICLE)
STREAM = stream_name(CHANNEL, PARTITION)


class Recorder:
    def __init__(self, failures: int = 0) -> None:
        self.failures = failures
        self.events: list[Event[PositionReported]] = []

    async def handle(self, events: Sequence[Event[PositionReported]]) -> None:
        if self.failures:
            self.failures -= 1
            raise RuntimeError("database is down")
        self.events.extend(events)

    @property
    def ids(self) -> list[str]:
        return [event.id for event in self.events]


class Stuck:
    def __init__(self) -> None:
        self.started = asyncio.Event()
        self.cancelled = asyncio.Event()

    async def handle(self, events: Sequence[Event[PositionReported]]) -> None:
        self.started.set()
        try:
            await asyncio.Event().wait()
        finally:
            self.cancelled.set()


StartConsumer = Callable[..., asyncio.Task[None]]


@pytest.fixture
async def start(redis_client: Redis) -> AsyncIterator[StartConsumer]:
    tasks: list[asyncio.Task[None]] = []

    def start_consumer(
        handler: Recorder | Stuck,
        owner: str = "worker-a",
        timings: ConsumerTimings = FAST,
        clock: FakeClock | None = None,
    ) -> asyncio.Task[None]:
        consumer = PartitionedConsumer(
            redis_client, GROUP, CHANNEL, handler, owner, clock=clock, timings=timings
        )
        tasks.append(asyncio.create_task(consumer.run()))
        return tasks[-1]

    yield start_consumer
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


async def eventually(condition: Callable[[], Awaitable[bool]], within: float = 5.0) -> None:
    async with asyncio.timeout(within):
        while not await condition():  # noqa: ASYNC110 - the state is in Redis
            await asyncio.sleep(0.02)


async def until(condition: Callable[[], bool], within: float = 5.0) -> None:
    async def check() -> bool:
        return condition()

    await eventually(check, within)


async def owners(redis: Redis) -> Counter[str]:
    keys = [lease_key(GROUP, number) for number in range(PARTITION_COUNT)]
    return Counter(owner for owner in await redis.mget(keys) if owner)


async def pending(redis: Redis) -> int:
    return int((await redis.xpending(STREAM, GROUP))["pending"])


async def publish(redis: Redis, events: Sequence[Event[PositionReported]]) -> list[str]:
    await EventPublisher(redis).publish(CHANNEL, events)
    return [event.id for event in events]


async def test_two_workers_share_partitions_and_keep_the_order_of_each_vehicle(
    redis_client: Redis, start: StartConsumer, position_event
) -> None:
    first, second = Recorder(), Recorder()
    vehicles = [f"BUS-{number:03}" for number in range(24)]
    start(first, "worker-a")
    start(second, "worker-b")

    async def evenly_split() -> bool:
        return await owners(redis_client) == {"worker-a": 4, "worker-b": 4}

    await eventually(evenly_split)
    for tick in range(10):
        await publish(redis_client, [position_event(vehicle, tick) for vehicle in vehicles])

    await until(lambda: len(first.events) + len(second.events) == 240)
    assert first.events
    assert second.events
    for vehicle in vehicles:
        seen = [
            event.data.recorded_at.second
            for event in first.events + second.events
            if event.data.vehicle_id == vehicle
        ]
        assert seen == list(range(10))


async def test_a_newcomer_takes_over_part_of_a_busy_worker_without_losing_order(
    redis_client: Redis, start: StartConsumer, position_event
) -> None:
    handler = Recorder()
    vehicles = [f"BUS-{number:03}" for number in range(24)]
    start(handler, "worker-a")
    await until_owned(redis_client, {"worker-a": 8})

    for tick in range(30):
        await publish(redis_client, [position_event(vehicle, tick) for vehicle in vehicles])
        if tick in (5, 15):
            start(handler, f"worker-{tick}")
        await asyncio.sleep(0.05)

    await until(lambda: len(set(handler.ids)) == 720)
    await eventually(lambda: nobody_owns_more_than(redis_client, 3))
    for vehicle in vehicles:
        seen = [e.data.recorded_at for e in handler.events if e.data.vehicle_id == vehicle]
        assert seen == sorted(seen)


async def nobody_owns_more_than(redis: Redis, share: int) -> bool:
    return max((await owners(redis)).values()) <= share


async def until_owned(redis: Redis, expected: dict[str, int], within: float = 5.0) -> None:
    async def matches() -> bool:
        return await owners(redis) == expected

    await eventually(matches, within)


async def test_after_a_crash_the_next_owner_handles_pending_entries_first(
    redis_client: Redis, redis_url: str, start: StartConsumer, position_event
) -> None:
    abandoned = await publish(redis_client, [position_event(VEHICLE, n) for n in range(3)])
    script = Path(__file__).with_name("crashing_worker.py")
    doomed = await asyncio.create_subprocess_exec(
        sys.executable, str(script), redis_url, GROUP, stdout=asyncio.subprocess.PIPE
    )
    try:
        assert doomed.stdout
        line = await asyncio.wait_for(doomed.stdout.readline(), 20)
        assert line.decode().split() == abandoned
    finally:
        doomed.kill()
        await doomed.wait()
    newer = await publish(redis_client, [position_event(VEHICLE, n) for n in range(3, 5)])
    assert await pending(redis_client) == 3

    survivor = Recorder()
    start(survivor, "survivor", timings=ConsumerTimings())

    # The default lease: a lone survivor owns everything within the promised 7 seconds.
    await until_owned(redis_client, {"survivor": 8}, within=7)
    await until(lambda: len(survivor.events) == 5)
    assert survivor.ids == abandoned + newer


async def test_a_failing_handler_is_retried_with_growing_delay_and_loses_nothing(
    redis_client: Redis, start: StartConsumer, position_event
) -> None:
    ids = await publish(redis_client, [position_event(VEHICLE, n) for n in range(3)])
    handler, clock = Recorder(failures=7), FakeClock()

    start(handler, clock=clock)

    await until(lambda: handler.ids == ids)
    assert clock.sleeps == [0.2, 0.4, 0.8, 1.6, 3.2, 5.0, 5.0]
    await eventually(lambda: nothing_pending(redis_client))


async def nothing_pending(redis: Redis) -> bool:
    return await pending(redis) == 0


@pytest.mark.parametrize(
    ("poison", "reason"),
    [({"event": "{not json"}, "Invalid JSON"), ({"other": "x"}, "no event field")],
)
async def test_a_poison_entry_is_dead_lettered_and_does_not_block(
    redis_client: Redis,
    start: StartConsumer,
    position_event,
    poison: dict[str, str],
    reason: str,
) -> None:
    before = await publish(redis_client, [position_event(VEHICLE, 0)])
    poison_id = await redis_client.xadd(STREAM, poison)
    after = await publish(redis_client, [position_event(VEHICLE, 1)])
    handler = Recorder()

    start(handler)

    await until(lambda: handler.ids == before + after)
    await eventually(lambda: nothing_pending(redis_client))
    ((_, dead),) = await redis_client.xrange(f"{CHANNEL}.dead")
    assert reason in dead["reason"]
    assert (dead["entryId"], dead["event"]) == (poison_id, poison.get("event", ""))


async def test_a_pending_entry_that_was_trimmed_is_acknowledged(
    redis_client: Redis, start: StartConsumer, position_event
) -> None:
    await publish(redis_client, [position_event(VEHICLE, 0)])
    await redis_client.xgroup_create(STREAM, GROUP, id="0")
    await redis_client.xreadgroup(GROUP, str(PARTITION), {STREAM: ">"})
    await redis_client.xtrim(STREAM, maxlen=0, approximate=False)
    handler = Recorder()

    start(handler)

    await eventually(lambda: nothing_pending(redis_client))
    assert handler.events == []
    assert not await redis_client.exists(f"{CHANNEL}.dead")


async def test_losing_the_lease_stops_the_work_and_leaves_it_pending(
    redis_client: Redis, start: StartConsumer, position_event
) -> None:
    await publish(redis_client, [position_event(VEHICLE, 0)])
    handler = Stuck()
    start(handler)
    await asyncio.wait_for(handler.started.wait(), 5)

    await redis_client.set(lease_key(GROUP, PARTITION), "intruder")

    await asyncio.wait_for(handler.cancelled.wait(), 1)
    assert await pending(redis_client) == 1
    assert await redis_client.get(lease_key(GROUP, PARTITION)) == "intruder"


async def test_stopping_a_worker_frees_its_partitions_at_once(
    redis_client: Redis, start: StartConsumer
) -> None:
    task = start(Recorder())
    await until_owned(redis_client, {"worker-a": 8})

    task.cancel()
    await asyncio.gather(task, return_exceptions=True)

    assert await owners(redis_client) == {}
    assert await redis_client.zcard(f"workers:{GROUP}") == 0

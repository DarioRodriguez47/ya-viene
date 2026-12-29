"""Redis as Compose configures it, killed and started again under a live consumer and publisher."""

import asyncio
import logging
import socket
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Sequence

import pytest
from redis.asyncio import Redis
from redis.exceptions import RedisError
from testcontainers.community.redis import RedisContainer
from yaviene_platform.consumer import ConsumerTimings, PartitionedConsumer
from yaviene_platform.contracts import Channel, Event, PositionReported
from yaviene_platform.partitions import partition_of, stream_name
from yaviene_platform.publisher import EventPublisher
from yaviene_platform.testing.fixtures import REDIS_IMAGE

pytestmark = pytest.mark.integration

CHANNEL = Channel.POSITIONS_REPORTED
GROUP = "tracking"
STREAM = stream_name(CHANNEL, partition_of("BUS-001"))
TIMINGS = ConsumerTimings(
    lease_ttl=1.0, poll_interval=0.02, retry_first=0.05, retry_max=0.2, batch_size=2
)
SERVER = "redis-server --appendonly yes --appendfsync everysec --maxmemory-policy noeviction"


class Database:
    """A handler whose storage is down until told otherwise, so events stay unprocessed."""

    def __init__(self) -> None:
        self.up = False
        self.ids: list[str] = []

    async def handle(self, events: Sequence[Event[PositionReported]]) -> None:
        if not self.up:
            raise RuntimeError("database is down")
        self.ids.extend(event.id for event in events)


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("", 0))
        return probe.getsockname()[1]


@pytest.fixture
def broker() -> Iterator[tuple[RedisContainer, str]]:
    # A fixed host port: a random one would change when the container starts again.
    port = free_port()
    container = RedisContainer(REDIS_IMAGE).with_bind_ports(6379, port).with_command(SERVER)
    with container:
        yield container, f"redis://{container.get_container_host_ip()}:{port}/0"


@pytest.fixture
async def redis(broker: tuple[RedisContainer, str]) -> AsyncIterator[Redis]:
    async with Redis.from_url(broker[1], decode_responses=True) as client:
        yield client


async def eventually(condition: Callable[[], Awaitable[bool]], within: float = 20.0) -> None:
    async with asyncio.timeout(within):
        while not await condition():  # noqa: ASYNC110 - the state is outside this process
            await asyncio.sleep(0.05)


async def answers(redis: Redis) -> bool:
    try:
        return bool(await redis.ping())
    except RedisError:
        return False


async def test_queued_events_survive_a_restart_and_both_sides_reconnect(
    broker: tuple[RedisContainer, str], redis: Redis, position_event, caplog
) -> None:
    server = broker[0].get_wrapped_container()
    publisher = EventPublisher(redis)
    database = Database()
    queued = [position_event("BUS-001", second) for second in range(5)]
    later = position_event("BUS-001", 5)
    await publisher.publish(CHANNEL, queued)
    consumer = PartitionedConsumer(redis, GROUP, CHANNEL, database, "worker-a", timings=TIMINGS)
    running = asyncio.create_task(consumer.run())

    async def two_pending() -> bool:
        groups = await redis.xinfo_groups(STREAM)
        return bool(groups) and groups[0]["pending"] == 2

    async def outage_noticed() -> bool:
        return "cannot prove ownership" in caplog.text

    async def all_processed() -> bool:
        return len(database.ids) >= 6

    async def nothing_pending() -> bool:
        return (await redis.xpending(STREAM, GROUP))["pending"] == 0

    try:
        await eventually(two_pending)
        # SIGKILL, not a clean shutdown: nothing gets a chance to save on the way out.
        await asyncio.to_thread(server.kill)
        with caplog.at_level(logging.ERROR):
            await eventually(outage_noticed)
        with pytest.raises(RedisError):
            await publisher.publish(CHANNEL, [later])
        await asyncio.to_thread(server.start)
        await eventually(lambda: answers(redis))

        assert await redis.xlen(STREAM) == 5
        assert await two_pending()
        await publisher.publish(CHANNEL, [later])
        database.up = True
        await eventually(all_processed)
        await eventually(nothing_pending)
        assert database.ids == [event.id for event in [*queued, later]]
        assert not running.done()
    finally:
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)

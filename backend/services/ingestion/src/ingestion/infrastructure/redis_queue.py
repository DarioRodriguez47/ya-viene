from collections.abc import Sequence
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError, ResponseError
from yaviene_platform.contracts import Channel, Event, PositionReported
from yaviene_platform.partitions import PARTITION_COUNT, stream_name
from yaviene_platform.publisher import EventPublisher

from ingestion.domain.errors import QueueUnavailableError

CONSUMER_GROUP = "tracking"

_STREAMS = [stream_name(Channel.POSITIONS_REPORTED, number) for number in range(PARTITION_COUNT)]


class RedisPositionQueue:
    def __init__(self, redis: Redis) -> None:
        self._publisher = EventPublisher(redis)

    async def publish(self, events: Sequence[Event[PositionReported]]) -> None:
        try:
            await self._publisher.publish(Channel.POSITIONS_REPORTED, events)
        except RedisError as error:
            raise QueueUnavailableError from error


class RedisBacklogProbe:
    """Entries the tracking group has not read plus those it has not acknowledged."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def backlog(self) -> int:
        try:
            replies = await self._describe_streams()
            return sum(map(_backlog_of, replies[::2], replies[1::2]))
        except RedisError as error:
            raise QueueUnavailableError from error

    async def _describe_streams(self) -> list[Any]:
        async with self._redis.pipeline(transaction=False) as pipeline:
            for stream in _STREAMS:
                pipeline.xinfo_groups(stream)
                pipeline.xlen(stream)
            # A stream nobody has written to yet makes XINFO fail, which is not an outage.
            return await pipeline.execute(raise_on_error=False)


def _backlog_of(groups: Any, length: int) -> int:
    if isinstance(groups, ResponseError) and "no such key" in str(groups):
        return length
    if isinstance(groups, Exception):
        raise groups
    group = next((group for group in groups if group["name"] == CONSUMER_GROUP), None)
    if group is None:
        return length
    # Redis cannot always tell the lag. The whole stream is the safe upper bound, and it
    # becomes exact again once the group reaches the last entry.
    lag = length if group["lag"] is None else group["lag"]
    return int(lag) + int(group["pending"])

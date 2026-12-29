from typing import Any

from redis.asyncio import Redis
from redis.exceptions import ResponseError
from yaviene_platform.leases import lease_key
from yaviene_platform.partitions import PARTITION_COUNT, stream_name

from live.domain.pipeline import ConsumerProgress, PartitionOwner

# Far above the delay threshold, so a lag counted by hand never hides a delay.
LAG_COUNT_LIMIT = 1000


class RedisPipelineProbe:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def consumer_progress(self, group: str, channel: str) -> ConsumerProgress:
        progress = [
            await self._partition_progress(stream_name(channel, partition), group)
            for partition in range(PARTITION_COUNT)
        ]
        lags, pendings = zip(*progress, strict=True)
        return ConsumerProgress(group, sum(lags), sum(pendings))

    async def partition_owners(self, group: str) -> tuple[PartitionOwner, ...]:
        keys = [lease_key(group, partition) for partition in range(PARTITION_COUNT)]
        owners: list[Any] = await self._redis.mget(keys)
        return tuple(PartitionOwner(partition, owner) for partition, owner in enumerate(owners))

    async def _partition_progress(self, stream: str, group: str) -> tuple[int, int]:
        """Lag and pending of the group in one stream."""
        try:
            groups: list[Any] = await self._redis.xinfo_groups(stream)
        except ResponseError as error:
            if "no such key" in str(error):
                return 0, 0
            raise
        found = next((item for item in groups if item["name"] == group), None)
        # A group that does not exist yet has read nothing.
        if found is None:
            return await self._redis.xlen(stream), 0
        lag = found.get("lag")
        if lag is None:
            lag = await self._count_after(stream, found["last-delivered-id"])
        return lag, found["pending"]

    async def _count_after(self, stream: str, entry_id: str) -> int:
        """Redis cannot tell the lag after entries were deleted or the group was moved."""
        entries = await self._redis.xrange(stream, min=f"({entry_id}", count=LAG_COUNT_LIMIT)
        return len(entries or [])

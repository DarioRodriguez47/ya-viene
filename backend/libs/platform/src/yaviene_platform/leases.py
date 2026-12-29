"""Exclusive, expiring ownership of partitions within a consumer group (ADR 2)."""

from redis.asyncio import Redis

_RENEW = """
if redis.call('GET', KEYS[1]) ~= ARGV[1] then return 0 end
return redis.call('PEXPIRE', KEYS[1], ARGV[2])
"""

_RELEASE = """
if redis.call('GET', KEYS[1]) ~= ARGV[1] then return 0 end
return redis.call('DEL', KEYS[1])
"""


def lease_key(group: str, partition: int) -> str:
    """The key holding the id of the partition's owner."""
    return f"lease:{group}:{partition}"


class PartitionLeases:
    def __init__(self, redis: Redis, group: str, owner: str, ttl: float = 5.0) -> None:
        self._redis = redis
        self._group = group
        self._owner = owner
        self._ttl_ms = int(ttl * 1000)
        self._renew = redis.register_script(_RENEW)
        self._release = redis.register_script(_RELEASE)

    async def acquire(self, partition: int) -> bool:
        key = lease_key(self._group, partition)
        return bool(await self._redis.set(key, self._owner, nx=True, px=self._ttl_ms))

    async def renew(self, partition: int) -> bool:
        key = lease_key(self._group, partition)
        return bool(await self._renew(keys=[key], args=[self._owner, self._ttl_ms]))

    async def release(self, partition: int) -> bool:
        key = lease_key(self._group, partition)
        return bool(await self._release(keys=[key], args=[self._owner]))

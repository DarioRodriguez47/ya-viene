"""Which workers of a group are alive, so that they can split the partitions fairly."""

from redis.asyncio import Redis

# Expiry is measured with the server clock, so workers never compare their own clocks.
_HEARTBEAT = """
local time = redis.call('TIME')
local now = time[1] * 1000 + math.floor(time[2] / 1000)
redis.call('ZADD', KEYS[1], now + ARGV[2], ARGV[1])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now)
redis.call('PEXPIRE', KEYS[1], ARGV[2])
return redis.call('ZCARD', KEYS[1])
"""


class WorkerRegistry:
    def __init__(self, redis: Redis, group: str, owner: str, ttl: float) -> None:
        self._redis = redis
        self._key = f"workers:{group}"
        self._owner = owner
        self._ttl_ms = int(ttl * 1000)
        self._heartbeat = redis.register_script(_HEARTBEAT)

    async def heartbeat(self) -> int:
        """Stay registered for another ttl and return how many workers are alive."""
        return int(await self._heartbeat(keys=[self._key], args=[self._owner, self._ttl_ms]))

    async def leave(self) -> None:
        await self._redis.zrem(self._key, self._owner)

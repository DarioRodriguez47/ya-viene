from redis.asyncio import Redis

COOLDOWN_KEY = "faults:tracking:cooldown"
# Tracking workers BLPOP this list.
REQUEST_KEY = "faults:tracking"


class RedisFaultSwitch:
    """Shared through Redis, so the limit holds across replicas."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def claim_cooldown(self, seconds: int) -> int | None:
        if await self._redis.set(COOLDOWN_KEY, "1", nx=True, ex=seconds):
            return None
        # The key may expire between both commands.
        return max(await self._redis.ttl(COOLDOWN_KEY), 1)

    async def request_crash(self, expires_in: int) -> None:
        async with self._redis.pipeline(transaction=True) as pipeline:
            pipeline.rpush(REQUEST_KEY, "crash")
            pipeline.expire(REQUEST_KEY, expires_in)
            await pipeline.execute()

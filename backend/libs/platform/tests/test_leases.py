import asyncio

import pytest
from redis.asyncio import Redis
from yaviene_platform.leases import PartitionLeases, lease_key

pytestmark = pytest.mark.integration


async def test_only_the_owner_can_renew_or_release(redis_client: Redis) -> None:
    owner = PartitionLeases(redis_client, "tracking", "owner")
    other = PartitionLeases(redis_client, "tracking", "other")

    assert await owner.acquire(3)
    assert not await other.acquire(3)
    assert not await other.renew(3)
    assert not await other.release(3)
    assert await redis_client.get(lease_key("tracking", 3)) == "owner"
    assert await owner.renew(3)
    assert await owner.release(3)
    assert await other.acquire(3)


async def test_an_expired_lease_cannot_be_renewed(redis_client: Redis) -> None:
    leases = PartitionLeases(redis_client, "tracking", "owner", ttl=0.05)
    await leases.acquire(0)

    await asyncio.sleep(0.1)

    assert not await leases.renew(0)

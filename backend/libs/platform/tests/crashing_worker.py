"""A worker process that takes a batch and never finishes it, so that a test can kill it.

Usage: python crashing_worker.py <redis url> <group>
"""

import asyncio
import sys
from collections.abc import Sequence

from redis.asyncio import Redis
from yaviene_platform.consumer import PartitionedConsumer
from yaviene_platform.contracts import Channel, Event, PositionReported


class StuckHandler:
    async def handle(self, events: Sequence[Event[PositionReported]]) -> None:
        print(" ".join(event.id for event in events), flush=True)
        await asyncio.Event().wait()


async def main(redis_url: str, group: str) -> None:
    redis = Redis.from_url(redis_url)
    channel = Channel.POSITIONS_REPORTED
    await PartitionedConsumer(redis, group, channel, StuckHandler(), "doomed").run()


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))

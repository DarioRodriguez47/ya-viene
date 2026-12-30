"""Reads every partition without a consumer group, because each replica needs every event."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError
from yaviene_platform.clock import Clock
from yaviene_platform.contracts import Channel
from yaviene_platform.partitions import PARTITION_COUNT, stream_name
from yaviene_platform.publisher import EVENT_FIELD

# Longer than the 60 s a vehicle stays visible, with room for clock differences.
REPLAY_WINDOW = timedelta(seconds=90)
CHANNELS = (Channel.VEHICLES_MOVED, Channel.ARRIVALS_PREDICTED)

# Small, so that catching up after an outage does not flood the clients' queues.
_READ_COUNT = 10
_BLOCK_MS = 1000

EventSink = Callable[[Channel, str | None], None]

_logger = logging.getLogger(__name__)


class RedisEventFeed:
    def __init__(
        self, redis: Redis, sink: EventSink, clock: Clock, *, retry_seconds: float = 1.0
    ) -> None:
        self._redis = redis
        self._sink = sink
        self._clock = clock
        self._retry_seconds = retry_seconds
        self._channels = {
            stream_name(channel, partition): channel
            for channel in CHANNELS
            for partition in range(PARTITION_COUNT)
        }
        self._cursors: dict[str, str] = {}

    async def run(self, caught_up: asyncio.Event) -> None:
        """Replays the recent past, sets `caught_up` and follows until cancelled."""
        start = self._clock.now() - REPLAY_WINDOW
        self._cursors = dict.fromkeys(self._channels, f"{int(start.timestamp() * 1000)}-0")
        await self._until_redis_answers(self._replay)
        caught_up.set()
        while True:
            await self._until_redis_answers(self._follow)

    async def _until_redis_answers(self, step: Callable[[], Awaitable[None]]) -> None:
        while True:
            try:
                return await step()
            except RedisError:
                _logger.exception("cannot read the event streams, retrying")
                await self._clock.sleep(self._retry_seconds)

    async def _replay(self) -> None:
        for stream, cursor in list(self._cursors.items()):
            await self._deliver(stream, await self._redis.xrange(stream, min=f"({cursor}"))

    async def _follow(self) -> None:
        # redis-py types the keys and ids more widely than the dict of strings given here.
        cursors: dict[Any, Any] = self._cursors
        reply: Any = await self._redis.xread(cursors, count=_READ_COUNT, block=_BLOCK_MS)
        for stream, entries in reply or []:
            await self._deliver(stream, entries)

    async def _deliver(self, stream: str, entries: Any) -> None:
        for first in range(0, len(entries), _READ_COUNT):
            for entry_id, fields in entries[first : first + _READ_COUNT]:
                self._sink(self._channels[stream], fields.get(EVENT_FIELD))
                self._cursors[stream] = entry_id
            # Lets the clients' senders drain before their queues fill. Once per batch: a turn
            # of the loop for every event was itself a noticeable cost.
            await asyncio.sleep(0)

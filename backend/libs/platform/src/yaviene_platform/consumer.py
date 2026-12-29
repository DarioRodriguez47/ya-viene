"""Consumes the partitions of a channel that this worker holds a lease on."""

import asyncio
import logging
from collections.abc import Iterable
from contextlib import suppress
from math import ceil
from typing import NamedTuple

from redis.asyncio import Redis
from redis.exceptions import RedisError

from yaviene_platform.clock import Clock, SystemClock
from yaviene_platform.contracts import Channel, VehicleData
from yaviene_platform.leases import PartitionLeases
from yaviene_platform.membership import WorkerRegistry
from yaviene_platform.partition_stream import PartitionStream
from yaviene_platform.partition_worker import BatchHandler, ConsumerTimings, PartitionWorker
from yaviene_platform.partitions import PARTITION_COUNT

__all__ = ["BatchHandler", "ConsumerTimings", "PartitionedConsumer"]

_logger = logging.getLogger(__name__)


class _Running(NamedTuple):
    task: asyncio.Task[None]
    stop: asyncio.Event


class PartitionedConsumer[T: VehicleData]:
    """Workers of a group split the partitions evenly; each vehicle is handled by one at a time.

    `group` also names the leases, so use a different one for each channel a service consumes.
    `owner` must be unique among the running workers.
    """

    def __init__(
        self,
        redis: Redis,
        group: str,
        channel: Channel,
        handler: BatchHandler[T],
        owner: str,
        *,
        clock: Clock | None = None,
        timings: ConsumerTimings | None = None,
    ) -> None:
        self._redis = redis
        self._group = group
        self._channel = channel
        self._handler = handler
        self._owner = owner
        self._clock = clock or SystemClock()
        self._timings = timings or ConsumerTimings()
        self._leases = PartitionLeases(redis, group, owner, self._timings.lease_ttl)
        self._registry = WorkerRegistry(redis, group, owner, self._timings.lease_ttl)
        self._running: dict[int, _Running] = {}

    async def run(self) -> None:
        """Consume until cancelled."""
        try:
            while True:
                await self._supervise()
                await asyncio.sleep(self._timings.renew_interval)
        finally:
            await self._shutdown()

    async def _supervise(self) -> None:
        try:
            await self._rebalance()
        except RedisError:
            _logger.exception("cannot prove ownership, stopping every partition of %s", self._group)
            await self._cancel(list(self._running))

    async def _rebalance(self) -> None:
        share = ceil(PARTITION_COUNT / await self._registry.heartbeat())
        await self._cancel_lost()
        await self._release_stopped()
        self._shed_excess(share)
        await self._claim(share)

    async def _cancel_lost(self) -> None:
        lost = [number for number in self._running if not await self._leases.renew(number)]
        await self._cancel(lost)

    async def _release_stopped(self) -> None:
        stopped = [number for number, running in self._running.items() if running.task.done()]
        for number in stopped:
            await self._leases.release(number)
            del self._running[number]

    def _shed_excess(self, share: int) -> None:
        """Ask the partitions above the share to stop after their current batch."""
        active = [number for number, running in self._running.items() if not running.stop.is_set()]
        for number in sorted(active)[share:]:
            self._running[number].stop.set()

    async def _claim(self, share: int) -> None:
        for number in range(PARTITION_COUNT):
            if len(self._running) >= share:
                return
            if number not in self._running and await self._leases.acquire(number):
                self._running[number] = self._start(number)

    def _start(self, partition: int) -> _Running:
        stream = PartitionStream(
            self._redis,
            self._group,
            self._channel,
            partition,
            owner=self._owner,
            batch_size=self._timings.batch_size,
        )
        worker = PartitionWorker(stream, self._channel, self._handler, self._clock, self._timings)
        stop = asyncio.Event()
        return _Running(asyncio.create_task(worker.run(stop)), stop)

    async def _cancel(self, partitions: Iterable[int]) -> None:
        tasks = [self._running.pop(number).task for number in partitions]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _shutdown(self) -> None:
        owned = list(self._running)
        await self._cancel(owned)
        # If Redis is unreachable the leases simply expire.
        with suppress(RedisError):
            for number in owned:
                await self._leases.release(number)
            await self._registry.leave()

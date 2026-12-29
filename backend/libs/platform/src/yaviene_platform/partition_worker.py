"""Handles one owned partition, batch after batch, until asked to stop."""

import asyncio
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from opentelemetry import metrics, trace
from pydantic import ValidationError

from yaviene_platform.clock import Clock
from yaviene_platform.contracts import Channel, Event, VehicleData, event_from_json
from yaviene_platform.partition_stream import Entry, PartitionStream
from yaviene_platform.telemetry import span_links

_logger = logging.getLogger(__name__)
_tracer = trace.get_tracer(__name__)
_batch_duration = metrics.get_meter(__name__).create_histogram(
    "consumer.batch.duration",
    unit="s",
    description="Time to handle one batch, failed attempts included",
    explicit_bucket_boundaries_advisory=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5],
)


class BatchHandler[T: VehicleData](Protocol):
    async def handle(self, events: Sequence[Event[T]]) -> None:
        """Process events in order. Must be idempotent; raising retries the whole batch."""


@dataclass(frozen=True)
class ConsumerTimings:
    lease_ttl: float = 5.0
    poll_interval: float = 0.1
    retry_first: float = 0.2
    retry_max: float = 5.0
    batch_size: int = 100

    @property
    def renew_interval(self) -> float:
        return self.lease_ttl * 0.3


class PartitionWorker[T: VehicleData]:
    def __init__(
        self,
        stream: PartitionStream,
        channel: Channel,
        handler: BatchHandler[T],
        clock: Clock,
        timings: ConsumerTimings,
    ) -> None:
        self._stream = stream
        self._channel = channel
        self._handler = handler
        self._clock = clock
        self._timings = timings
        self._group_exists = False

    async def run(self, stop: asyncio.Event) -> None:
        delay = self._timings.retry_first
        while not stop.is_set():
            try:
                found_entries = await self._step()
            except Exception:  # The retry boundary: whatever failed, the batch stays pending.
                _logger.exception("batch of %s failed, retrying in %.1f s", self._channel, delay)
                self._group_exists = False
                await self._clock.sleep(delay)
                delay = min(delay * 2, self._timings.retry_max)
                continue
            delay = self._timings.retry_first
            if not found_entries:
                await asyncio.sleep(self._timings.poll_interval)

    async def _step(self) -> bool:
        if not self._group_exists:
            await self._stream.ensure_group()
            self._group_exists = True
        entries = await self._stream.read()
        batch = [(entry, await self._decode(entry)) for entry in entries]
        await self._handle([event for _, event in batch if event])
        await self._stream.acknowledge([entry.id for entry, event in batch if event])
        return bool(entries)

    async def _decode(self, entry: Entry) -> Event[T] | None:
        """Return the event, or dispose of an entry that can never be handled."""
        if not entry.fields:
            await self._stream.acknowledge([entry.id])
            return None
        if entry.event is None:
            await self._stream.dead_letter(entry, "entry has no event field")
            return None
        try:
            return event_from_json(self._channel, entry.event)  # type: ignore[return-value]
        except ValidationError as error:
            await self._stream.dead_letter(entry, str(error))
            return None

    async def _handle(self, events: Sequence[Event[T]]) -> None:
        if not events:
            return
        with _tracer.start_as_current_span(
            f"consume {self._channel}", kind=trace.SpanKind.CONSUMER, links=span_links(events)
        ):
            await self._handle_timed(events)

    async def _handle_timed(self, events: Sequence[Event[T]]) -> None:
        started = self._clock.now()
        try:
            await self._handler.handle(events)
        finally:
            elapsed = (self._clock.now() - started).total_seconds()
            _batch_duration.record(elapsed, {"channel": self._channel.value})

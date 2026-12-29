import logging
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import islice

from yaviene_platform.clock import Clock

from simulator.application.ports import BatchRejectedError, DeliveryError, PositionSink
from simulator.domain.fleet import Fleet
from simulator.domain.values import PositionReport

# The largest batch contracts/openapi/ingestion.yaml accepts.
MAX_BATCH = 500

_logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Pace:
    report_seconds: float = 2.0
    first_backoff_seconds: float = 1.0
    max_backoff_seconds: float = 30.0
    # Reports waiting beyond this are too old to be worth keeping: the oldest go first.
    queue_capacity: int = 2000

    def backoff_seconds(self, failures: int) -> float:
        # The exponent is capped because an outage can last long enough to overflow a float.
        doubled: float = self.first_backoff_seconds * 2.0 ** min(failures - 1, 30)
        return min(self.max_backoff_seconds, doubled)


class ReportFleet:
    """Move the fleet in real time and deliver what its devices report."""

    def __init__(self, fleet: Fleet, sink: PositionSink, clock: Clock, pace: Pace = Pace()) -> None:
        self._fleet = fleet
        self._sink = sink
        self._clock = clock
        self._pace = pace
        self._queue: deque[PositionReport] = deque(maxlen=pace.queue_capacity)
        self._failures = 0
        self._not_before: datetime = clock.now()

    async def run(self) -> None:
        while True:
            started = self._clock.now()
            await self.step()
            elapsed = (self._clock.now() - started).total_seconds()
            await self._clock.sleep(max(0.0, self._pace.report_seconds - elapsed))

    async def step(self) -> None:
        """One reporting period: the buses keep moving even while delivery is held back."""
        self._queue.extend(self._fleet.tick(self._clock))
        if self._clock.now() < self._not_before:
            return
        await self._flush()

    async def _flush(self) -> None:
        while self._queue:
            batch = tuple(islice(self._queue, MAX_BATCH))
            try:
                await self._sink.send(batch)
            except DeliveryError as error:
                self._hold_back(error)
                return
            except BatchRejectedError as error:
                _logger.error("dropping %d reports: %s", len(batch), error)
            self._discard(len(batch))

    def _hold_back(self, error: DeliveryError) -> None:
        self._failures += 1
        wait = max(error.retry_after_seconds, self._pace.backoff_seconds(self._failures))
        self._not_before = self._clock.now() + timedelta(seconds=wait)
        _logger.log(error.log_level, "%s; next attempt in %.0f s", error, wait)

    def _discard(self, count: int) -> None:
        self._failures = 0
        for _ in range(count):
            self._queue.popleft()

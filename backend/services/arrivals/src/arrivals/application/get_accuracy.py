from dataclasses import dataclass
from datetime import timedelta

from yaviene_platform.clock import Clock

from arrivals.application.ports import ArrivalsStore
from arrivals.domain.measurement import HorizonAccuracy, summarize

WINDOW = timedelta(hours=1)


@dataclass(frozen=True, slots=True)
class AccuracyReport:
    window_minutes: int
    observed_arrivals: int
    buckets: tuple[HorizonAccuracy, ...]


class GetAccuracy:
    def __init__(self, store: ArrivalsStore, clock: Clock) -> None:
        self._store = store
        self._clock = clock

    async def __call__(self) -> AccuracyReport:
        observed = await self._store.observed_since(self._clock.now() - WINDOW)
        # One arrival backs up to one prediction per horizon.
        arrivals = {(item.record.trip_id, item.record.arrival.stop_id) for item in observed}
        return AccuracyReport(
            window_minutes=WINDOW // timedelta(minutes=1),
            observed_arrivals=len(arrivals),
            buckets=summarize(item.record.observe(item.observed_at) for item in observed),
        )

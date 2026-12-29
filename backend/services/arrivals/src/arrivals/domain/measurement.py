from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import groupby
from statistics import fmean
from uuid import UUID

from arrivals.domain.horizon import Horizon
from arrivals.domain.prediction import Arrival, Prediction
from arrivals.domain.route import Route
from arrivals.domain.travel_time import BASELINE_METERS_PER_SECOND


@dataclass(frozen=True, slots=True)
class Outcome:
    """How a prediction compared with the real arrival."""

    horizon: Horizon
    error_seconds: float
    baseline_error_seconds: float
    covered: bool
    observed_at: datetime


@dataclass(frozen=True, slots=True)
class PredictionRecord:
    """A prediction waiting for its bus, with what a constant 18 km/h would have said."""

    trip_id: UUID
    horizon: Horizon
    arrival: Arrival
    baseline_at: datetime

    def observe(self, observed_at: datetime) -> Outcome:
        return Outcome(
            horizon=self.horizon,
            error_seconds=abs((observed_at - self.arrival.expected_at).total_seconds()),
            baseline_error_seconds=abs((observed_at - self.baseline_at).total_seconds()),
            covered=self.arrival.covers(observed_at),
            observed_at=observed_at,
        )


@dataclass(frozen=True, slots=True)
class HorizonAccuracy:
    horizon: Horizon
    samples: int
    mean_absolute_error_seconds: float
    baseline_error_seconds: float
    interval_coverage: float


def records_of(route: Route, prediction: Prediction) -> tuple[PredictionRecord, ...]:
    """One record per arrival close enough to be measured."""
    movement = prediction.movement
    meters = {stop.id: stop.progress_meters - movement.progress_meters for stop in route.stops}
    return tuple(
        PredictionRecord(
            movement.trip_id,
            horizon,
            arrival,
            movement.recorded_at
            + timedelta(seconds=meters[arrival.stop_id] / BASELINE_METERS_PER_SECOND),
        )
        for arrival in prediction.arrivals
        if (horizon := Horizon.of(arrival.expected_at - movement.recorded_at))
    )


class PendingPredictions:
    """Keeps only the first prediction per trip, stop and horizon until the bus arrives."""

    def __init__(self) -> None:
        self._trips: dict[UUID, dict[str, dict[Horizon, PredictionRecord]]] = {}

    def remember(self, records: Iterable[PredictionRecord]) -> tuple[PredictionRecord, ...]:
        """Returns the ones kept, those that were the first of their kind."""
        kept: list[PredictionRecord] = []
        for record in records:
            stops = self._trips.setdefault(record.trip_id, {})
            horizons = stops.setdefault(record.arrival.stop_id, {})
            if record.horizon not in horizons:
                horizons[record.horizon] = record
                kept.append(record)
        return tuple(kept)

    def resolve(self, trip_id: UUID, stop_id: str, observed_at: datetime) -> tuple[Outcome, ...]:
        waiting = self._trips.get(trip_id, {}).pop(stop_id, {})
        return tuple(
            waiting[horizon].observe(observed_at) for horizon in Horizon if horizon in waiting
        )

    def forget(self, trip_id: UUID) -> None:
        """Drops what a finished trip will never reach."""
        self._trips.pop(trip_id, None)


def summarize(outcomes: Iterable[Outcome]) -> tuple[HorizonAccuracy, ...]:
    """Accuracy per horizon, nearest first; horizons without arrivals are left out."""
    order = list(Horizon)
    ranked = sorted(outcomes, key=lambda outcome: order.index(outcome.horizon))
    return tuple(
        _accuracy(horizon, tuple(group))
        for horizon, group in groupby(ranked, key=lambda outcome: outcome.horizon)
    )


def _accuracy(horizon: Horizon, outcomes: tuple[Outcome, ...]) -> HorizonAccuracy:
    return HorizonAccuracy(
        horizon,
        len(outcomes),
        fmean(outcome.error_seconds for outcome in outcomes),
        fmean(outcome.baseline_error_seconds for outcome in outcomes),
        fmean(outcome.covered for outcome in outcomes),
    )

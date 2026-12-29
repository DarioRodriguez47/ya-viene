from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import sqrt

from arrivals.domain.calibration import Calibration
from arrivals.domain.horizon import Horizon
from arrivals.domain.movement import Movement
from arrivals.domain.route import Route
from arrivals.domain.travel_time import SegmentTimes

# Standard deviations on each side that hold 80 % of a normal distribution.
Z_80 = 1.28


@dataclass(frozen=True, slots=True)
class Arrival:
    stop_id: str
    earliest_at: datetime
    expected_at: datetime
    latest_at: datetime

    def covers(self, observed_at: datetime) -> bool:
        return self.earliest_at <= observed_at <= self.latest_at


@dataclass(frozen=True, slots=True)
class Prediction:
    """Arrivals of one vehicle at its remaining stops, replacing any earlier one."""

    movement: Movement
    arrivals: tuple[Arrival, ...]


@dataclass(frozen=True, slots=True)
class Wait:
    """Time still needed to reach a stop."""

    stop_index: int
    mean_seconds: float
    variance: float


class Predictor:
    def __init__(self, segments: SegmentTimes, calibration: Calibration) -> None:
        self._segments = segments
        self._calibration = calibration

    def predict(self, route: Route, movement: Movement) -> Prediction:
        arrivals: list[Arrival] = []
        half_width = 0.0
        for wait in self._waits(route, movement.progress_meters):
            # Factors differ per horizon; a farther stop must still never look more certain.
            half_width = max(half_width, self._half_width(wait))
            stop_id = route.stops[wait.stop_index].id
            arrivals.append(_arrival(stop_id, movement.recorded_at, wait, half_width))
        return Prediction(movement, tuple(arrivals))

    def _waits(self, route: Route, progress_meters: float) -> Iterator[Wait]:
        """Cumulative time to each stop ahead: the rest of this segment plus the next ones."""
        ahead = max(route.first_ahead(progress_meters), 1)
        mean = variance = 0.0
        for index in range(ahead, len(route.stops)):
            segment = self._segments.of(route, index - 1)
            left = route.stops[index].progress_meters - progress_meters
            share = min(left / route.segment_meters(index - 1), 1.0)
            mean += segment.mean_seconds * share
            variance += segment.variance * share
            yield Wait(index, mean, variance)

    def _half_width(self, wait: Wait) -> float:
        horizon = Horizon.of(timedelta(seconds=wait.mean_seconds)) or Horizon.FAR
        return Z_80 * sqrt(wait.variance) * self._calibration.factor(horizon)


def _arrival(stop_id: str, now: datetime, wait: Wait, half_width: float) -> Arrival:
    def after(seconds: float) -> datetime:
        return now + timedelta(seconds=seconds)

    return Arrival(
        stop_id,
        earliest_at=after(max(wait.mean_seconds - half_width, 0.0)),
        expected_at=after(wait.mean_seconds),
        latest_at=after(wait.mean_seconds + half_width),
    )

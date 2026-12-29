from collections.abc import Mapping
from dataclasses import dataclass

from arrivals.domain.route import Route, RouteKey

BASELINE_METERS_PER_SECOND = 18 / 3.6
INITIAL_VARIATION = 0.35
SMOOTHING = 0.2


@dataclass(frozen=True, slots=True)
class TravelTime:
    """Exponentially weighted mean and variance of the seconds a segment takes."""

    mean_seconds: float
    variance: float

    @classmethod
    def initial(cls, meters: float) -> "TravelTime":
        mean = meters / BASELINE_METERS_PER_SECOND
        return cls(mean, (mean * INITIAL_VARIATION) ** 2)

    def observe(self, seconds: float) -> "TravelTime":
        delta = seconds - self.mean_seconds
        return TravelTime(
            self.mean_seconds + SMOOTHING * delta,
            (1 - SMOOTHING) * (self.variance + SMOOTHING * delta**2),
        )


class SegmentTimes:
    """Travel time of every segment, falling back to the documented default."""

    def __init__(self, known: Mapping[tuple[RouteKey, int], TravelTime] | None = None) -> None:
        self._times = dict(known or {})

    def of(self, route: Route, index: int) -> TravelTime:
        known = self._times.get((route.key, index))
        return known or TravelTime.initial(route.segment_meters(index))

    def observe(self, route: Route, index: int, seconds: float) -> TravelTime:
        updated = self._times[route.key, index] = self.of(route, index).observe(seconds)
        return updated

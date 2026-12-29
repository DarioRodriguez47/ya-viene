from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from itertools import pairwise
from uuid import UUID

from arrivals.domain.movement import Movement
from arrivals.domain.route import Route

PUBLISH_EVERY = timedelta(seconds=5)


@dataclass(frozen=True, slots=True)
class Crossing:
    stop_index: int
    at: datetime


@dataclass(frozen=True, slots=True)
class SegmentRun:
    """How long one vehicle took to complete one segment."""

    segment_index: int
    seconds: float


@dataclass(frozen=True, slots=True)
class TripState:
    """Where a vehicle is on its trip. Progress never goes back, so GPS jitter counts once."""

    trip_id: UUID
    at: datetime
    progress_meters: float
    last_crossing: Crossing | None = None
    published_at: datetime | None = None

    @classmethod
    def starting(cls, movement: Movement) -> "TripState":
        return cls(movement.trip_id, movement.recorded_at, movement.progress_meters)

    def is_stale(self, movement: Movement) -> bool:
        """Redelivered or out of order: the fact is already accounted for."""
        return movement.recorded_at <= self.at

    def advance(self, route: Route, movement: Movement) -> tuple["TripState", tuple[Crossing, ...]]:
        progress = max(self.progress_meters, movement.progress_meters)
        crossings = tuple(
            Crossing(index, self._time_at(route.stops[index].progress_meters, progress, movement))
            for index in route.reached(self.progress_meters, progress)
        )
        last = crossings[-1] if crossings else self.last_crossing
        advanced = replace(
            self, at=movement.recorded_at, progress_meters=progress, last_crossing=last
        )
        return advanced, crossings

    def is_publication_due(self, *, crossed: bool) -> bool:
        """A new stop is news at once; otherwise every few seconds is enough."""
        if crossed or self.published_at is None:
            return True
        return self.at - self.published_at >= PUBLISH_EVERY

    def published(self) -> "TripState":
        return replace(self, published_at=self.at)

    def runs(self, crossings: tuple[Crossing, ...]) -> tuple[SegmentRun, ...]:
        """Segments completed by `crossings`, given the crossing that came before them."""
        known = (self.last_crossing, *crossings) if self.last_crossing else crossings
        return tuple(
            SegmentRun(start.stop_index, (end.at - start.at).total_seconds())
            for start, end in pairwise(known)
            if end.stop_index == start.stop_index + 1
        )

    def _time_at(self, target: float, progress: float, movement: Movement) -> datetime:
        """Linear interpolation by progress; a vehicle leaving the origin left at `self.at`."""
        share = (target - self.progress_meters) / (progress - self.progress_meters)
        return self.at + (movement.recorded_at - self.at) * max(share, 0.0)

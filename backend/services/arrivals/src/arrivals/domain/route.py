from bisect import bisect_right
from dataclasses import dataclass

from arrivals.domain.movement import Direction

type RouteKey = tuple[str, Direction]


@dataclass(frozen=True, slots=True)
class Stop:
    id: str
    progress_meters: float


@dataclass(frozen=True, slots=True)
class Route:
    """One direction of a line. Segment `i` goes from stop `i` to stop `i + 1`."""

    line_id: str
    direction: Direction
    stops: tuple[Stop, ...]

    @property
    def key(self) -> RouteKey:
        return (self.line_id, self.direction)

    def segment_meters(self, index: int) -> float:
        return self.stops[index + 1].progress_meters - self.stops[index].progress_meters

    def first_ahead(self, progress_meters: float) -> int:
        """Index of the first stop not yet reached; `len(stops)` at the end of the line."""
        return bisect_right(self.stops, progress_meters, key=lambda stop: stop.progress_meters)

    def reached(self, before: float, after: float) -> range:
        """Indexes of the stops passed when moving from `before` to `after`.

        A stop counts when the vehicle gets to it. The first one is the exception: nobody
        drives into it, so it counts when the vehicle leaves.
        """
        leaves_origin = before <= self.stops[0].progress_meters < after
        start = 0 if leaves_origin else self.first_ahead(before)
        return range(start, self.first_ahead(after))

"""Path geometry in local metres, accurate enough for the extent of a city."""

import math
from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

_METERS_PER_DEGREE = math.radians(6_371_008.8)
MIN_POINTS = 2


@dataclass(frozen=True, slots=True)
class GeoPoint:
    latitude: float
    longitude: float


@dataclass(frozen=True, slots=True)
class Projection:
    progress_meters: float
    offset_meters: float


def shifted(point: GeoPoint, east_meters: float, north_meters: float) -> GeoPoint:
    east_scale = _METERS_PER_DEGREE * math.cos(math.radians(point.latitude))
    return GeoPoint(
        point.latitude + north_meters / _METERS_PER_DEGREE,
        point.longitude + east_meters / east_scale,
    )


@dataclass(frozen=True, slots=True)
class _Segment:
    x: float
    y: float
    dx: float
    dy: float
    start_meters: float
    length_meters: float

    def closest(self, x: float, y: float, low: float, high: float) -> tuple[float, float]:
        """Squared distance to (x, y) and progress of the closest spot from low to high."""
        squared = self.length_meters * self.length_meters
        along = ((x - self.x) * self.dx + (y - self.y) * self.dy) / squared
        first = max(0.0, (low - self.start_meters) / self.length_meters)
        final = min(1.0, (high - self.start_meters) / self.length_meters)
        along = min(final, max(first, along))
        gap_x = x - self.x - along * self.dx
        gap_y = y - self.y - along * self.dy
        return gap_x * gap_x + gap_y * gap_y, self.start_meters + along * self.length_meters


class Polyline:
    """An ordered path measured in metres from its first point."""

    def __init__(self, points: Sequence[GeoPoint]) -> None:
        distinct = [point for i, point in enumerate(points) if i == 0 or point != points[i - 1]]
        if len(distinct) < MIN_POINTS:
            raise ValueError("a path needs at least two distinct points")
        self._origin = distinct[0]
        self._east_scale = _METERS_PER_DEGREE * math.cos(math.radians(self._origin.latitude))
        segments: list[_Segment] = []
        travelled = 0.0
        for (x0, y0), (x1, y1) in pairwise(map(self._local, distinct)):
            length = math.hypot(x1 - x0, y1 - y0)
            segments.append(_Segment(x0, y0, x1 - x0, y1 - y0, travelled, length))
            travelled += length
        self._segments = tuple(segments)
        self._starts = tuple(segment.start_meters for segment in segments)
        self._length = travelled

    @property
    def length_meters(self) -> float:
        return self._length

    def point_at(self, progress_meters: float) -> GeoPoint:
        progress = min(self._length, max(0.0, progress_meters))
        segment = self._segments[self._index_at(progress)]
        along = (progress - segment.start_meters) / segment.length_meters
        return GeoPoint(
            self._origin.latitude + (segment.y + along * segment.dy) / _METERS_PER_DEGREE,
            self._origin.longitude + (segment.x + along * segment.dx) / self._east_scale,
        )

    def nearest(
        self, point: GeoPoint, from_meters: float = 0.0, to_meters: float = math.inf
    ) -> Projection:
        """Closest spot within the given stretch of the path."""
        x, y = self._local(point)
        low = min(self._length, max(0.0, from_meters))
        high = min(self._length, max(low, to_meters))
        first = self._index_at(low)
        end = max(first + 1, bisect_left(self._starts, high))
        squared, progress = min(
            segment.closest(x, y, low, high) for segment in self._segments[first:end]
        )
        return Projection(progress, math.sqrt(squared))

    def _index_at(self, progress_meters: float) -> int:
        return max(0, bisect_right(self._starts, progress_meters) - 1)

    def _local(self, point: GeoPoint) -> tuple[float, float]:
        return (
            (point.longitude - self._origin.longitude) * self._east_scale,
            (point.latitude - self._origin.latitude) * _METERS_PER_DEGREE,
        )

import math
from collections.abc import Sequence
from dataclasses import dataclass

from yaviene_platform.geo import GeoPoint, Polyline, Projection

from tracking.domain.policy import TrackingPolicy


@dataclass(frozen=True, slots=True)
class SearchWindow:
    from_meters: float
    to_meters: float


_WHOLE_PATH = SearchWindow(0.0, math.inf)


class LinePath:
    """Path of one line in one direction, measured from its first stop."""

    def __init__(self, points: Sequence[GeoPoint], policy: TrackingPolicy) -> None:
        self._polyline = Polyline(points)
        self._policy = policy

    def project(self, point: GeoPoint, near: SearchWindow = _WHOLE_PATH) -> Projection:
        """Search around `near` first, because a path can pass twice close to itself."""
        found = self._least_advanced(point, near)
        if found.offset_meters <= self._policy.off_route_meters:
            return found
        return self._least_advanced(point, _WHOLE_PATH)

    def point_at(self, progress_meters: float) -> GeoPoint:
        return self._polyline.point_at(progress_meters)

    def _least_advanced(self, point: GeoPoint, window: SearchWindow) -> Projection:
        """Progress never goes back, so overshooting sticks while undershooting heals."""
        best = self._polyline.nearest(point, window.from_meters, window.to_meters)
        before = best.progress_meters - self._policy.rival_distance_meters
        if before <= max(0.0, window.from_meters):
            return best
        earlier = self._polyline.nearest(point, window.from_meters, before)
        # Closest at the cut means the distance is still falling towards `best`: the same stretch.
        if math.isclose(earlier.progress_meters, before):
            return best
        if earlier.offset_meters - best.offset_meters > self._policy.tie_margin_meters:
            return best
        return earlier

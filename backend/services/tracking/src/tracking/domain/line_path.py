from collections.abc import Sequence
from dataclasses import dataclass

from yaviene_platform.geo import GeoPoint, Polyline, Projection


@dataclass(frozen=True, slots=True)
class SearchWindow:
    from_meters: float
    to_meters: float


class LinePath:
    """Path of one line in one direction, measured from its first stop."""

    def __init__(self, points: Sequence[GeoPoint], off_route_meters: float) -> None:
        self._polyline = Polyline(points)
        self._off_route_meters = off_route_meters

    def project(self, point: GeoPoint, near: SearchWindow | None = None) -> Projection:
        """Search around `near` first, because a path can pass twice close to itself."""
        if near is None:
            return self._polyline.nearest(point)
        found = self._polyline.nearest(point, near.from_meters, near.to_meters)
        if found.offset_meters <= self._off_route_meters:
            return found
        return self._polyline.nearest(point)

    def point_at(self, progress_meters: float) -> GeoPoint:
        return self._polyline.point_at(progress_meters)

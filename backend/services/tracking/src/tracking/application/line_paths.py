from collections.abc import Iterable

from yaviene_platform.geo import GeoPoint
from yaviene_platform.network import Line

from tracking.domain.line_path import LinePath
from tracking.domain.policy import TrackingPolicy
from tracking.domain.tracker import LinePaths
from tracking.domain.values import Direction


def line_paths(lines: Iterable[Line], policy: TrackingPolicy) -> LinePaths:
    return {
        (line.id, Direction(leg.direction.value)): LinePath(
            [GeoPoint(latitude, longitude) for longitude, latitude in leg.path], policy
        )
        for line in lines
        for leg in line.directions
    }

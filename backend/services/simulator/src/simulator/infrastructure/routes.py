"""The network service's lines as the simulator drives them."""

from yaviene_platform.contracts import Direction
from yaviene_platform.geo import GeoPoint, Polyline
from yaviene_platform.network import Line, LineDirection

from simulator.domain.fleet import Line as DrivenLine
from simulator.domain.values import Route


def driven_line(line: Line) -> DrivenLine:
    routes = {each.direction: _route(line.id, each) for each in line.directions}
    return DrivenLine(routes[Direction.NORTHBOUND], routes[Direction.SOUTHBOUND])


def _route(line_id: str, direction: LineDirection) -> Route:
    path = Polyline([GeoPoint(latitude, longitude) for longitude, latitude in direction.path])
    # The network measures the path with its own geometry; stops follow ours proportionally.
    scale = path.length_meters / direction.length_meters
    stops = tuple(stop.progress_meters * scale for stop in direction.stops)
    return Route(line_id, direction.direction, path, stops)

from collections.abc import Iterable, Iterator

from yaviene_platform.network import Line

from arrivals.domain.movement import Direction
from arrivals.domain.route import Route, Stop


def routes_of(lines: Iterable[Line]) -> Iterator[Route]:
    """One route per direction of each line of the network."""
    for line in lines:
        for direction in line.directions:
            stops = tuple(Stop(stop.id, stop.progress_meters) for stop in direction.stops)
            yield Route(line.id, Direction(direction.direction.value), stops)

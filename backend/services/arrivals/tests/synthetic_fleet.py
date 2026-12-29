"""A seeded fleet that does not follow the model's assumptions.

Hidden speed per segment, traffic that drifts during the day, a pace shared by all segments
of a trip (so segment times are correlated), noise per traversal and dwell at stops.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from math import exp, pi, sin
from random import Random
from uuid import UUID

from arrivals.domain.movement import Direction, Movement
from arrivals.domain.route import Route, Stop

START = datetime(2026, 1, 5, 6, tzinfo=UTC)


@dataclass(frozen=True, slots=True)
class Conditions:
    speed_kmh: tuple[float, float] = (12.0, 32.0)
    traffic_swing: float = 0.25
    trip_spread: float = 0.12
    segment_spread: float = 0.25
    dwell_seconds: tuple[float, float] = (8.0, 30.0)


class SyntheticFleet:
    def __init__(
        self, seed: int, conditions: Conditions | None = None, stop_count: int = 16
    ) -> None:
        self._random = Random(seed)
        self._conditions = conditions or Conditions()
        self.route = self._build_route(stop_count)
        self._speeds = [
            self._random.uniform(*self._conditions.speed_kmh) / 3.6 for _ in range(stop_count - 1)
        ]

    def movements(
        self, hours: float, headway_seconds: int = 240, report_seconds: int = 4
    ) -> list[Movement]:
        departures = range(0, int(hours * 3600), headway_seconds)
        events = [
            movement
            for number, departure in enumerate(departures)
            for movement in self._trip(number, departure, report_seconds)
        ]
        return sorted(events, key=lambda movement: movement.recorded_at)

    def _build_route(self, stop_count: int) -> Route:
        progress = 0.0
        stops = [Stop("stop-0", progress)]
        for number in range(1, stop_count):
            progress += self._random.uniform(300, 800)
            stops.append(Stop(f"stop-{number}", progress))
        return Route("test-line", Direction.NORTHBOUND, tuple(stops))

    def _trip(self, number: int, departure: float, report_seconds: int) -> Iterator[Movement]:
        timeline = self._timeline(departure)
        trip_id = UUID(int=self._random.getrandbits(128))
        clock = departure
        leg = 0
        while clock < timeline[-1][0] + report_seconds:
            while leg < len(timeline) - 2 and timeline[leg + 1][0] < clock:
                leg += 1
            (t0, p0), (t1, p1) = timeline[leg], timeline[leg + 1]
            share = min(max((clock - t0) / (t1 - t0), 0.0), 1.0)
            yield Movement(
                f"bus-{number}",
                trip_id,
                self.route.line_id,
                self.route.direction,
                START + timedelta(seconds=clock),
                p0 + (p1 - p0) * share,
            )
            clock += report_seconds

    def _timeline(self, departure: float) -> list[tuple[float, float]]:
        """Breakpoints (seconds, meters) of one trip: drive a segment, dwell, repeat."""
        conditions = self._conditions
        pace = exp(self._random.gauss(0, conditions.trip_spread))
        clock = departure
        points = [(clock, 0.0)]
        for index, speed in enumerate(self._speeds):
            traffic = 1 + conditions.traffic_swing * sin(2 * pi * clock / (3 * 3600))
            noise = exp(self._random.gauss(0, conditions.segment_spread))
            clock += self.route.segment_meters(index) / speed * traffic * pace * noise
            end = self.route.stops[index + 1].progress_meters
            points.append((clock, end))
            clock += self._random.uniform(*conditions.dwell_seconds)
            points.append((clock, end))
        return points[:-1]

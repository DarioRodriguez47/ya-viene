from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime
from random import Random
from uuid import UUID

from simulator.domain.clock import Clock
from simulator.domain.speed import SpeedProfile
from simulator.domain.values import PositionReport, Route

_MAX_REPORTED_KMH = 120.0


@dataclass(frozen=True, slots=True)
class Dwell:
    """Seconds a bus stands at a stop or terminal."""

    min_seconds: float = 10.0
    max_seconds: float = 30.0

    def draw(self, rng: Random) -> float:
        return rng.uniform(self.min_seconds, self.max_seconds)


@dataclass(frozen=True, slots=True)
class Service:
    route: Route
    speed: SpeedProfile


class VirtualBus:
    """A bus shuttling between the two terminals of a line."""

    def __init__(
        self,
        vehicle_id: str,
        services: tuple[Service, Service],
        rng: Random,
        clock: Clock,
        start_meters: float = 0.0,
        dwell: Dwell = Dwell(),
    ) -> None:
        self._vehicle_id = vehicle_id
        self._current, self._following = services
        self._rng = rng
        self._dwell = dwell
        self._at = clock.now()
        self._trip_id = self._new_trip_id(self._at)
        self._halts = self._current.route.halts
        self._next_halt = bisect_right(self._halts, start_meters)
        self._progress = start_meters
        self._waiting_seconds = 0.0

    def advance(self, clock: Clock) -> PositionReport:
        now = clock.now()
        remaining = (now - self._at).total_seconds()
        while remaining > 0:
            remaining -= self._step(remaining, now)
        self._at = now
        return self._report(now)

    def _step(self, available: float, at: datetime) -> float:
        """Do one thing, waiting or driving, and return the seconds it took."""
        if self._waiting_seconds > 0:
            return self._wait(available)
        if self._next_halt == len(self._halts):
            self._turn_around(at)
        return self._drive(available, at)

    def _wait(self, available: float) -> float:
        waited = min(available, self._waiting_seconds)
        self._waiting_seconds -= waited
        return waited

    def _drive(self, available: float, at: datetime) -> float:
        speed = self._current.speed.speed_mps(self._progress, at)
        halt = self._halts[self._next_halt]
        reachable = self._progress + speed * available
        if reachable < halt:
            self._progress = reachable
            return available
        used = (halt - self._progress) / speed
        self._progress = halt
        self._next_halt += 1
        self._waiting_seconds = self._dwell.draw(self._rng)
        return used

    def _turn_around(self, at: datetime) -> None:
        self._current, self._following = self._following, self._current
        self._halts = self._current.route.halts
        self._next_halt = 0
        self._progress = 0.0
        self._trip_id = self._new_trip_id(at)

    def _new_trip_id(self, at: datetime) -> UUID:
        # Never from the seed alone: a restarted simulator would resume old trips from behind,
        # and tracking does not let a trip go backwards.
        departure = Random(f"{self._vehicle_id}:{at.isoformat()}")
        return UUID(int=departure.getrandbits(128), version=4)

    def _report(self, at: datetime) -> PositionReport:
        route = self._current.route
        return PositionReport(
            self._vehicle_id,
            self._trip_id,
            route.line_id,
            route.direction,
            at,
            route.path.point_at(self._progress),
            self._speed_kmh(at),
        )

    def _speed_kmh(self, at: datetime) -> float:
        if self._waiting_seconds > 0:
            return 0.0
        speed = self._current.speed.speed_mps(self._progress, at)
        return min(_MAX_REPORTED_KMH, speed * 3.6)

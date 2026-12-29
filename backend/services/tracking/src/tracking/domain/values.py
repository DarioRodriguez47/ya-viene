from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from yaviene_platform.geo import GeoPoint


class Direction(StrEnum):
    NORTHBOUND = "northbound"
    SOUTHBOUND = "southbound"


@dataclass(frozen=True, slots=True)
class Trip:
    """One terminal-to-terminal run; progress is only comparable inside it."""

    trip_id: UUID
    line_id: str
    direction: Direction


@dataclass(frozen=True, slots=True)
class PositionReport:
    vehicle_id: str
    trip: Trip
    recorded_at: datetime
    point: GeoPoint
    speed_kmh: float


@dataclass(frozen=True, slots=True)
class LastPosition:
    trip: Trip
    recorded_at: datetime
    progress_meters: float


class Reason(StrEnum):
    STALE = "stale"
    FUTURE = "future"
    UNKNOWN_LINE = "unknown_line"
    OFF_ROUTE = "off_route"


@dataclass(frozen=True, slots=True)
class Ignored:
    reason: Reason


@dataclass(frozen=True, slots=True)
class Moved:
    report: PositionReport
    point: GeoPoint
    progress_meters: float
    off_route_meters: float

    @property
    def last_position(self) -> LastPosition:
        return LastPosition(self.report.trip, self.report.recorded_at, self.progress_meters)

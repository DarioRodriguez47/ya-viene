from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from yaviene_platform.geo import GeoPoint, Polyline


class Direction(StrEnum):
    NORTHBOUND = "northbound"
    SOUTHBOUND = "southbound"


@dataclass(frozen=True, slots=True)
class Route:
    """One direction of a line, with its stops as metres along the path."""

    line_id: str
    direction: Direction
    path: Polyline
    stop_meters: tuple[float, ...]

    @property
    def halts(self) -> tuple[float, ...]:
        """Where a bus must stop: every intermediate stop and then the terminal."""
        end = self.path.length_meters
        return (*sorted(stop for stop in self.stop_meters if 0 < stop < end), end)


@dataclass(frozen=True, slots=True)
class PositionReport:
    vehicle_id: str
    trip_id: UUID
    line_id: str
    direction: Direction
    recorded_at: datetime
    point: GeoPoint
    speed_kmh: float

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from yaviene_platform.contracts import Direction
from yaviene_platform.geo import GeoPoint, Polyline

# Stops this close to an end of the path are the terminals themselves.
_TERMINAL_METERS = 30.0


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
        between = (
            stop for stop in self.stop_meters if _TERMINAL_METERS < stop < end - _TERMINAL_METERS
        )
        return (*sorted(between), end)


@dataclass(frozen=True, slots=True)
class PositionReport:
    vehicle_id: str
    trip_id: UUID
    line_id: str
    direction: Direction
    recorded_at: datetime
    point: GeoPoint
    speed_kmh: float

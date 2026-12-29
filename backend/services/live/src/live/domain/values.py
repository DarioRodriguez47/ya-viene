from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class Direction(StrEnum):
    NORTHBOUND = "northbound"
    SOUTHBOUND = "southbound"


@dataclass(frozen=True, slots=True)
class VehiclePosition:
    vehicle_id: str
    trip_id: UUID
    line_id: str
    direction: Direction
    recorded_at: datetime
    latitude: float
    longitude: float
    speed_kmh: float
    progress_meters: float
    off_route_meters: float

    @property
    def observed_at(self) -> datetime:
        return self.recorded_at


@dataclass(frozen=True, slots=True)
class Arrival:
    stop_id: str
    earliest_at: datetime
    expected_at: datetime
    latest_at: datetime


@dataclass(frozen=True, slots=True)
class VehicleArrivals:
    vehicle_id: str
    trip_id: UUID
    line_id: str
    direction: Direction
    based_on: datetime
    arrivals: tuple[Arrival, ...]

    @property
    def observed_at(self) -> datetime:
        return self.based_on


@dataclass(frozen=True, slots=True)
class Snapshot:
    sent_at: datetime
    vehicles: tuple[VehiclePosition, ...]
    arrivals: tuple[VehicleArrivals, ...]

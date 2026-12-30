"""What the domain reads of each event.

`payload` is the validated event data as the clients receive it; nothing here looks inside.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class VehiclePosition:
    vehicle_id: str
    trip_id: UUID
    line_id: str
    recorded_at: datetime
    payload: str

    @property
    def observed_at(self) -> datetime:
        return self.recorded_at


@dataclass(frozen=True, slots=True)
class VehicleArrivals:
    vehicle_id: str
    trip_id: UUID
    line_id: str
    based_on: datetime
    payload: str

    @property
    def observed_at(self) -> datetime:
        return self.based_on


@dataclass(frozen=True, slots=True)
class Snapshot:
    sent_at: datetime
    vehicles: tuple[VehiclePosition, ...]
    arrivals: tuple[VehicleArrivals, ...]

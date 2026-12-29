from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class Direction(StrEnum):
    NORTHBOUND = "northbound"
    SOUTHBOUND = "southbound"


@dataclass(frozen=True, slots=True)
class Movement:
    """The part of a `vehicle.moved` event the model needs."""

    vehicle_id: str
    trip_id: UUID
    line_id: str
    direction: Direction
    recorded_at: datetime
    progress_meters: float

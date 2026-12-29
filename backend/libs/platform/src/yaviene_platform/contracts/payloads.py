from enum import StrEnum
from typing import ClassVar
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class Contract(BaseModel):
    """Strict, immutable, camelCase on the wire."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
        serialize_by_alias=True,
        extra="forbid",
        frozen=True,
        strict=True,
        allow_inf_nan=False,
    )


class Direction(StrEnum):
    NORTHBOUND = "northbound"
    SOUTHBOUND = "southbound"


class EventType(StrEnum):
    POSITION_REPORTED = "position.reported"
    VEHICLE_MOVED = "vehicle.moved"
    ARRIVALS_PREDICTED = "arrivals.predicted"


class VehicleData(Contract):
    """Payload about one vehicle; the vehicle decides the partition."""

    event_type: ClassVar[EventType]

    vehicle_id: str


class PositionReported(VehicleData):
    event_type: ClassVar[EventType] = EventType.POSITION_REPORTED

    vehicle_id: str = Field(pattern=r"^[A-Z0-9-]{3,20}$")
    trip_id: UUID
    line_id: str = Field(pattern=r"^[a-z0-9-]{2,30}$")
    direction: Direction
    recorded_at: AwareDatetime
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed_kmh: float = Field(ge=0, le=120)


class VehicleMoved(VehicleData):
    event_type: ClassVar[EventType] = EventType.VEHICLE_MOVED

    trip_id: UUID
    line_id: str
    direction: Direction
    recorded_at: AwareDatetime
    latitude: float
    longitude: float
    speed_kmh: float = Field(ge=0)
    progress_meters: float = Field(ge=0)
    off_route_meters: float = Field(ge=0)


class StopArrival(Contract):
    stop_id: str
    earliest_at: AwareDatetime
    expected_at: AwareDatetime
    latest_at: AwareDatetime


class ArrivalsPredicted(VehicleData):
    event_type: ClassVar[EventType] = EventType.ARRIVALS_PREDICTED

    trip_id: UUID
    line_id: str
    direction: Direction
    based_on: AwareDatetime
    arrivals: tuple[StopArrival, ...]

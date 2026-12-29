from datetime import UTC, datetime, timedelta
from typing import Any, Literal, Self

from pydantic import AwareDatetime, Field, model_validator

from yaviene_platform.contracts.channels import CHANNEL_MODELS, Channel
from yaviene_platform.contracts.payloads import (
    ArrivalsPredicted,
    Contract,
    EventType,
    PositionReported,
    VehicleData,
    VehicleMoved,
)

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


class Event[T: VehicleData](Contract):
    id: str = Field(min_length=1)
    type: EventType
    version: Literal[1] = 1
    occurred_at: AwareDatetime
    traceparent: str | None = None
    data: T

    @model_validator(mode="after")
    def _type_matches_data(self) -> Self:
        if self.type != self.data.event_type:
            raise ValueError(f"type {self.type} does not describe {type(self.data).__name__}")
        return self

    def to_json(self) -> str:
        return self.model_dump_json()


def event_from_json(channel: Channel, raw: str | bytes) -> Event[VehicleData]:
    """Parse an envelope of a channel; raises pydantic.ValidationError when it breaks it."""
    data_model: Any = CHANNEL_MODELS[channel]
    model: type[Event[VehicleData]] = Event[data_model]
    return model.model_validate_json(raw, by_name=False)


def position_reported_event(data: PositionReported) -> Event[PositionReported]:
    return _event(Event[PositionReported], "", data, data.recorded_at)


def vehicle_moved_event(data: VehicleMoved) -> Event[VehicleMoved]:
    return _event(Event[VehicleMoved], "moved:", data, data.recorded_at)


def arrivals_predicted_event(data: ArrivalsPredicted) -> Event[ArrivalsPredicted]:
    return _event(Event[ArrivalsPredicted], "arrivals:", data, data.based_on)


def _event[T: VehicleData](
    model: type[Event[T]], prefix: str, data: T, moment: datetime
) -> Event[T]:
    epoch_ms = (moment - EPOCH) // timedelta(milliseconds=1)
    return model(
        id=f"{prefix}{data.vehicle_id}:{epoch_ms}",
        type=data.event_type,
        occurred_at=moment,
        data=data,
    )

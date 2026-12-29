from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType

from yaviene_platform.contracts.payloads import (
    ArrivalsPredicted,
    PositionReported,
    VehicleData,
    VehicleMoved,
)


class Channel(StrEnum):
    POSITIONS_REPORTED = "positions.reported"
    VEHICLES_MOVED = "vehicles.moved"
    ARRIVALS_PREDICTED = "arrivals.predicted"


CHANNEL_MODELS: Mapping[Channel, type[VehicleData]] = MappingProxyType(
    {
        Channel.POSITIONS_REPORTED: PositionReported,
        Channel.VEHICLES_MOVED: VehicleMoved,
        Channel.ARRIVALS_PREDICTED: ArrivalsPredicted,
    }
)

"""The messages of contracts/websocket/live-message.schema.json.

Everything encoded here was validated when its event was read, so the models are built with
`model_construct`: validating again took a large share of the work of this service.
"""

from typing import Literal

from pydantic import AwareDatetime
from yaviene_platform.contracts import (
    ArrivalsPredicted,
    Contract,
    Direction,
    StopArrival,
    VehicleMoved,
)

from live.domain.values import Arrival, Snapshot, VehicleArrivals, VehiclePosition


class _SnapshotMessage(Contract):
    type: Literal["snapshot"] = "snapshot"
    sent_at: AwareDatetime
    vehicles: tuple[VehicleMoved, ...]
    arrivals: tuple[ArrivalsPredicted, ...]


class _VehicleMessage(Contract):
    type: Literal["vehicle"] = "vehicle"
    vehicle: VehicleMoved


class _ArrivalsMessage(Contract):
    type: Literal["arrivals"] = "arrivals"
    arrivals: ArrivalsPredicted


class _VehicleGoneMessage(Contract):
    type: Literal["vehicle-gone"] = "vehicle-gone"
    vehicle_id: str


class JsonMessageEncoder:
    def snapshot(self, snapshot: Snapshot) -> str:
        return _SnapshotMessage.model_construct(
            sent_at=snapshot.sent_at,
            vehicles=tuple(map(_vehicle, snapshot.vehicles)),
            arrivals=tuple(map(_arrivals, snapshot.arrivals)),
        ).model_dump_json()

    def vehicle(self, position: VehiclePosition) -> str:
        return _VehicleMessage.model_construct(vehicle=_vehicle(position)).model_dump_json()

    def arrivals(self, arrivals: VehicleArrivals) -> str:
        return _ArrivalsMessage.model_construct(arrivals=_arrivals(arrivals)).model_dump_json()

    def vehicle_gone(self, vehicle_id: str) -> str:
        return _VehicleGoneMessage.model_construct(vehicle_id=vehicle_id).model_dump_json()


def _vehicle(position: VehiclePosition) -> VehicleMoved:
    return VehicleMoved.model_construct(
        vehicle_id=position.vehicle_id,
        trip_id=position.trip_id,
        line_id=position.line_id,
        direction=Direction(position.direction),
        recorded_at=position.recorded_at,
        latitude=position.latitude,
        longitude=position.longitude,
        speed_kmh=position.speed_kmh,
        progress_meters=position.progress_meters,
        off_route_meters=position.off_route_meters,
    )


def _arrivals(item: VehicleArrivals) -> ArrivalsPredicted:
    return ArrivalsPredicted.model_construct(
        vehicle_id=item.vehicle_id,
        trip_id=item.trip_id,
        line_id=item.line_id,
        direction=Direction(item.direction),
        based_on=item.based_on,
        arrivals=tuple(map(_stop_arrival, item.arrivals)),
    )


def _stop_arrival(arrival: Arrival) -> StopArrival:
    return StopArrival.model_construct(
        stop_id=arrival.stop_id,
        earliest_at=arrival.earliest_at,
        expected_at=arrival.expected_at,
        latest_at=arrival.latest_at,
    )

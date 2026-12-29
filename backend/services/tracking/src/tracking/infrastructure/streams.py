from collections.abc import Sequence

from yaviene_platform.contracts import (
    Channel,
    Direction,
    Event,
    VehicleMoved,
    vehicle_moved_event,
)
from yaviene_platform.publisher import EventPublisher

from tracking.application.ports import Movement


class StreamMovementPublisher:
    def __init__(self, publisher: EventPublisher) -> None:
        self._publisher = publisher

    async def publish(self, movements: Sequence[Movement]) -> None:
        await self._publisher.publish(Channel.VEHICLES_MOVED, list(map(_event, movements)))


def _event(movement: Movement) -> Event[VehicleMoved]:
    moved = movement.moved
    report = moved.report
    data = VehicleMoved(
        vehicle_id=report.vehicle_id,
        trip_id=report.trip.trip_id,
        line_id=report.trip.line_id,
        direction=Direction(report.trip.direction.value),
        recorded_at=report.recorded_at,
        latitude=moved.point.latitude,
        longitude=moved.point.longitude,
        speed_kmh=report.speed_kmh,
        progress_meters=moved.progress_meters,
        off_route_meters=moved.off_route_meters,
    )
    return vehicle_moved_event(data).model_copy(update={"traceparent": movement.traceparent})

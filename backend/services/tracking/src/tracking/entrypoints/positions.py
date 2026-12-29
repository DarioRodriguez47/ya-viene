"""Translates events of positions.reported into the use case."""

from collections.abc import Sequence

from yaviene_platform.contracts import Event, PositionReported
from yaviene_platform.geo import GeoPoint

from tracking.application.ports import Received
from tracking.application.track_positions import TrackPositions
from tracking.domain.values import Direction, PositionReport, Trip


class PositionsHandler:
    def __init__(self, track: TrackPositions) -> None:
        self._track = track

    async def handle(self, events: Sequence[Event[PositionReported]]) -> None:
        await self._track.execute(
            [Received(_report(event.data), event.traceparent) for event in events]
        )


def _report(data: PositionReported) -> PositionReport:
    return PositionReport(
        vehicle_id=data.vehicle_id,
        trip=Trip(data.trip_id, data.line_id, Direction(data.direction.value)),
        recorded_at=data.recorded_at,
        point=GeoPoint(data.latitude, data.longitude),
        speed_kmh=data.speed_kmh,
    )

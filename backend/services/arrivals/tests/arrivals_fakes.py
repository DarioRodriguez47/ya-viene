"""In-memory adapters and wire events for the tests of the use cases."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from arrivals.application.ports import Changes, ObservedPrediction
from arrivals.domain.state import ModelState
from arrivals_builders import TRIP, at
from yaviene_platform.contracts import (
    ArrivalsPredicted,
    Channel,
    Direction,
    Event,
    VehicleMoved,
    vehicle_moved_event,
)


def moved(
    seconds: float,
    meters: float,
    vehicle: str = "BUS-001",
    trip: UUID = TRIP,
    line: str = "line",
) -> Event[VehicleMoved]:
    return vehicle_moved_event(
        VehicleMoved(
            vehicle_id=vehicle,
            trip_id=trip,
            line_id=line,
            direction=Direction.NORTHBOUND,
            recorded_at=at(seconds),
            latitude=-0.2,
            longitude=-78.5,
            speed_kmh=18.0,
            progress_meters=float(meters),
            off_route_meters=0.0,
        )
    )


class MemoryStore:
    def __init__(self, journal: list[str] | None = None) -> None:
        self.journal = [] if journal is None else journal
        self.saved: list[Changes] = []
        self.expirations: list[datetime] = []
        self.observed: list[ObservedPrediction] = []
        self.asked_since: datetime | None = None
        self.failure: Exception | None = None

    async def load(self) -> ModelState:
        return ModelState()

    async def save(self, changes: Changes, expire_before: datetime) -> None:
        if self.failure:
            raise self.failure
        self.journal.append("save")
        self.saved.append(changes)
        self.expirations.append(expire_before)

    async def observed_since(self, since: datetime) -> Sequence[ObservedPrediction]:
        self.asked_since = since
        return self.observed


class MemoryPublisher:
    def __init__(self, journal: list[str] | None = None) -> None:
        self.journal = [] if journal is None else journal
        self.events: list[Event[ArrivalsPredicted]] = []
        self.failure: Exception | None = None

    async def publish(self, channel: Channel, events: Sequence[Event[ArrivalsPredicted]]) -> None:
        assert channel is Channel.ARRIVALS_PREDICTED
        if self.failure:
            raise self.failure
        self.journal.append("publish")
        self.events.extend(events)

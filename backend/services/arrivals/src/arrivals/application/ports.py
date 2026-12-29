from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from yaviene_platform.contracts import ArrivalsPredicted, Channel, Event

from arrivals.domain.horizon import Horizon
from arrivals.domain.measurement import PredictionRecord
from arrivals.domain.model import Step
from arrivals.domain.state import ModelState, Observation, SegmentKey
from arrivals.domain.travel_time import TravelTime
from arrivals.domain.trip import TripState


@dataclass(slots=True)
class Changes:
    """What a batch of movements changed, to be saved all at once."""

    trips: dict[str, TripState] = field(default_factory=dict)
    segments: dict[SegmentKey, TravelTime] = field(default_factory=dict)
    factors: dict[Horizon, float] = field(default_factory=dict)
    records: list[PredictionRecord] = field(default_factory=list)
    observations: list[Observation] = field(default_factory=list)

    def add(self, step: Step) -> None:
        self.trips[step.prediction.movement.vehicle_id] = step.state
        self.segments.update(step.segments)
        self.factors.update(step.factors)
        self.records.extend(step.records)
        self.observations.extend(step.observations)


@dataclass(frozen=True, slots=True)
class ObservedPrediction:
    record: PredictionRecord
    observed_at: datetime


class ArrivalsStore(Protocol):
    async def load(self) -> ModelState: ...

    async def save(self, changes: Changes, expire_before: datetime) -> None:
        """All or nothing; also drops the predictions older than `expire_before`."""
        ...

    async def observed_since(self, since: datetime) -> Sequence[ObservedPrediction]: ...


class Publisher(Protocol):
    async def publish(
        self, channel: Channel, events: Sequence[Event[ArrivalsPredicted]]
    ) -> None: ...

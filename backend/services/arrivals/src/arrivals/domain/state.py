"""What the model learns, as it is saved and restored."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from arrivals.domain.horizon import Horizon
from arrivals.domain.measurement import PredictionRecord
from arrivals.domain.route import RouteKey
from arrivals.domain.travel_time import TravelTime
from arrivals.domain.trip import TripState

type SegmentKey = tuple[RouteKey, int]


@dataclass(frozen=True, slots=True)
class Observation:
    """A vehicle got to a stop."""

    trip_id: UUID
    stop_id: str
    at: datetime


@dataclass(frozen=True, slots=True)
class ModelState:
    trips: Mapping[str, TripState] = field(default_factory=dict)
    segments: Mapping[SegmentKey, TravelTime] = field(default_factory=dict)
    factors: Mapping[Horizon, float] = field(default_factory=dict)
    pending: tuple[PredictionRecord, ...] = ()

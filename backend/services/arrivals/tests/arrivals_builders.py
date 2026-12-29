from datetime import UTC, datetime, timedelta
from uuid import UUID

from arrivals.domain.movement import Direction, Movement
from arrivals.domain.route import Route, Stop

T0 = datetime(2026, 1, 5, 8, tzinfo=UTC)
TRIP = UUID(int=1)

# 500 m segments take 100 s at the default 18 km/h.
ROUTE = Route("line", Direction.NORTHBOUND, tuple(Stop(f"s{n}", n * 500.0) for n in range(4)))


def at(seconds: float) -> datetime:
    return T0 + timedelta(seconds=seconds)


def movement(seconds: float, meters: float, trip: UUID = TRIP, vehicle: str = "bus") -> Movement:
    return Movement(vehicle, trip, "line", Direction.NORTHBOUND, at(seconds), meters)

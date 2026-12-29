from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from yaviene_platform.contracts import (
    ArrivalsPredicted,
    Direction,
    Event,
    PositionReported,
    StopArrival,
    VehicleMoved,
    position_reported_event,
)

NOON = datetime(2026, 1, 1, 12, tzinfo=UTC)
TRIP = UUID("6a0d8c7e-1111-4222-8333-944445555666")

PositionFactory = Callable[..., Event[PositionReported]]


def position(vehicle: str = "BUS-001", second: int = 0) -> PositionReported:
    return PositionReported(
        vehicle_id=vehicle,
        trip_id=TRIP,
        line_id="trole-c1",
        direction=Direction.NORTHBOUND,
        recorded_at=NOON + timedelta(seconds=second),
        latitude=-0.22,
        longitude=-78.51,
        speed_kmh=30.0,
    )


@pytest.fixture
def position_event() -> PositionFactory:
    def build(vehicle: str = "BUS-001", second: int = 0) -> Event[PositionReported]:
        return position_reported_event(position(vehicle, second))

    return build


@pytest.fixture
def sample_payloads() -> tuple[PositionReported, VehicleMoved, ArrivalsPredicted]:
    fix = position()
    moved = VehicleMoved(**dict(fix), progress_meters=120.5, off_route_meters=3.0)
    predicted = ArrivalsPredicted(
        vehicle_id=fix.vehicle_id,
        trip_id=TRIP,
        line_id=fix.line_id,
        direction=fix.direction,
        based_on=NOON,
        arrivals=(
            StopArrival(
                stop_id="trole-c1:northbound:villaflora",
                earliest_at=NOON,
                expected_at=NOON + timedelta(minutes=1),
                latest_at=NOON + timedelta(minutes=2),
            ),
        ),
    )
    return fix, moved, predicted

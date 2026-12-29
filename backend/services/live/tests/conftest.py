from collections.abc import Callable
from datetime import datetime, timedelta
from uuid import UUID

import pytest
from yaviene_platform.contracts import (
    ArrivalsPredicted,
    Direction,
    Event,
    StopArrival,
    VehicleMoved,
    arrivals_predicted_event,
    vehicle_moved_event,
)


@pytest.fixture
def moved() -> Callable[..., Event[VehicleMoved]]:
    def build(
        at: datetime, vehicle: str = "BUS-1", line: str = "trole-c1", trip: int = 1
    ) -> Event[VehicleMoved]:
        return vehicle_moved_event(
            VehicleMoved(
                vehicle_id=vehicle,
                trip_id=UUID(int=trip),
                line_id=line,
                direction=Direction.NORTHBOUND,
                recorded_at=at,
                latitude=-0.2,
                longitude=-78.5,
                speed_kmh=20.0,
                progress_meters=100.0,
                off_route_meters=1.0,
            )
        )

    return build


@pytest.fixture
def predicted() -> Callable[..., Event[ArrivalsPredicted]]:
    def build(
        at: datetime,
        vehicle: str = "BUS-1",
        line: str = "trole-c1",
        trip: int = 1,
        stops: int = 1,
    ) -> Event[ArrivalsPredicted]:
        soon = at + timedelta(minutes=2)
        return arrivals_predicted_event(
            ArrivalsPredicted(
                vehicle_id=vehicle,
                trip_id=UUID(int=trip),
                line_id=line,
                direction=Direction.NORTHBOUND,
                based_on=at,
                arrivals=tuple(
                    StopArrival(
                        stop_id=f"stop-{index}", earliest_at=soon, expected_at=soon, latest_at=soon
                    )
                    for index in range(stops)
                ),
            )
        )

    return build

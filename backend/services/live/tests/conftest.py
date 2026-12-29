from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime, timedelta
from uuid import UUID

import httpx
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
from yaviene_platform.network import Line
from yaviene_platform.network_client import NetworkClient


@pytest.fixture
def network_stub() -> NetworkClient:
    """A network service that knows two lines."""
    names = ("trole-c1", "ecovia-e1")
    lines = {name: Line(name, name, name, "trolebus", "S", "N", ()) for name in names}

    def answer(request: httpx.Request) -> httpx.Response:
        line_id = request.url.path.rsplit("/", 1)[-1]
        if line_id == "lines":
            return httpx.Response(200, json=[{"id": name} for name in lines])
        return httpx.Response(200, json=asdict(lines[line_id]))

    return NetworkClient("http://network", transport=httpx.MockTransport(answer))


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

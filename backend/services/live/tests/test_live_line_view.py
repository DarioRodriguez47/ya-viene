from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from live.domain.line_view import LineView
from live.domain.values import Direction, VehicleArrivals, VehiclePosition

T0 = datetime(2026, 1, 5, 8, tzinfo=UTC)


def at(seconds: float) -> datetime:
    return T0 + timedelta(seconds=seconds)


def position(seconds: float, vehicle: str = "bus", trip: int = 1) -> VehiclePosition:
    return VehiclePosition(
        vehicle, UUID(int=trip), "line", Direction.NORTHBOUND, at(seconds), -0.2, -78.5, 20, 100, 0
    )


def arrivals(seconds: float, vehicle: str = "bus", trip: int = 1) -> VehicleArrivals:
    return VehicleArrivals(vehicle, UUID(int=trip), "line", Direction.NORTHBOUND, at(seconds), ())


def test_the_snapshot_holds_the_latest_state_of_each_vehicle() -> None:
    view = LineView()
    view.move(position(0), at(0))
    view.move(position(5), at(5))
    view.move(position(3, "other"), at(5))
    view.predict(arrivals(5), at(5))

    snapshot = view.snapshot(at(6))

    assert snapshot.sent_at == at(6)
    assert snapshot.vehicles == (position(5), position(3, "other"))
    assert snapshot.arrivals == (arrivals(5),)


@pytest.mark.parametrize("seconds", [5, 10])
def test_older_and_repeated_positions_change_nothing(seconds: float) -> None:
    view = LineView()
    view.move(position(10), at(10))

    assert view.move(position(seconds), at(11)) is False
    assert view.snapshot(at(11)).vehicles == (position(10),)


def test_older_arrivals_change_nothing() -> None:
    view = LineView()
    view.move(position(10), at(10))

    assert view.predict(arrivals(10), at(10)) is True
    assert view.predict(arrivals(5), at(11)) is False


def test_a_silent_vehicle_is_reported_gone_once_after_60_seconds() -> None:
    view = LineView()
    view.move(position(0), at(0))
    view.predict(arrivals(0), at(0))

    assert view.expire(at(59)) == ()
    assert view.expire(at(60)) == ("bus",)
    assert view.expire(at(61)) == ()
    assert view.snapshot(at(61)).arrivals == ()


def test_a_snapshot_omits_a_silent_vehicle_even_before_expiring_it() -> None:
    view = LineView()
    view.move(position(0), at(0))

    assert view.snapshot(at(60)).vehicles == ()


def test_a_replayed_position_that_is_already_expired_is_not_announced() -> None:
    view = LineView()

    assert view.move(position(0), at(75)) is False
    assert view.expire(at(75)) == ()


def test_arrivals_known_before_the_position_appear_with_it() -> None:
    view = LineView()
    view.predict(arrivals(0), at(0))
    assert view.snapshot(at(0)).arrivals == ()

    view.move(position(0), at(1))

    assert view.snapshot(at(1)).arrivals == (arrivals(0),)


def test_arrivals_of_a_previous_trip_are_hidden() -> None:
    view = LineView()
    view.predict(arrivals(0, trip=1), at(0))
    view.move(position(5, trip=2), at(5))

    assert view.snapshot(at(5)).arrivals == ()


def test_stale_arrivals_are_hidden_while_the_vehicle_keeps_moving() -> None:
    view = LineView()
    view.predict(arrivals(0), at(0))
    view.move(position(70), at(70))

    assert view.snapshot(at(70)).arrivals == ()

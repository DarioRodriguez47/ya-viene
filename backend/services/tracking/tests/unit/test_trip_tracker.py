from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from uuid import UUID

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from tracking.domain.line_path import LinePath
from tracking.domain.policy import TrackingPolicy
from tracking.domain.tracker import TripTracker
from tracking.domain.values import (
    Direction,
    Ignored,
    LastPosition,
    Moved,
    PositionReport,
    Reason,
    Trip,
)
from yaviene_platform.geo import GeoPoint, shifted

ORIGIN = GeoPoint(-0.2, -78.5)
START = datetime(2026, 1, 1, 12, tzinfo=UTC)
TRIP = Trip(UUID(int=1), "trole-c1", Direction.NORTHBOUND)
NEXT_TRIP = Trip(UUID(int=2), "trole-c1", Direction.NORTHBOUND)


def at(east: float, north: float) -> GeoPoint:
    return shifted(ORIGIN, east, north)


# North leg, short turn, and a return leg only 50 m away.
PATH = LinePath([at(0, 0), at(0, 2000), at(50, 2000), at(50, 0)], TrackingPolicy())


@dataclass(frozen=True, slots=True)
class FixedClock:
    instant: datetime

    def now(self) -> datetime:
        return self.instant


def tracker(now: datetime = START + timedelta(hours=1)) -> TripTracker:
    paths = {("trole-c1", Direction.NORTHBOUND): PATH}
    return TripTracker(paths, FixedClock(now), TrackingPolicy())


def report(seconds: float, east: float, north: float, trip: Trip = TRIP) -> PositionReport:
    recorded_at = START + timedelta(seconds=seconds)
    return PositionReport("BUS-001", trip, recorded_at, at(east, north), 30)


def last(seconds: float, progress: float, trip: Trip = TRIP) -> LastPosition:
    return LastPosition(trip, START + timedelta(seconds=seconds), progress)


def moved(outcome: Moved | Ignored) -> Moved:
    assert isinstance(outcome, Moved), outcome
    return outcome


def test_noisy_position_is_snapped_to_the_path() -> None:
    outcome = moved(tracker().advance(None, report(0, -15, 400)))

    assert outcome.progress_meters == pytest.approx(400, abs=0.5)
    assert outcome.off_route_meters == pytest.approx(15, abs=0.1)
    assert outcome.point.longitude == pytest.approx(ORIGIN.longitude, abs=1e-7)


@pytest.mark.parametrize("seconds", [10, 4])
def test_position_not_newer_than_the_last_one_is_stale(seconds: float) -> None:
    outcome = tracker().advance(last(10, 100), report(seconds, 0, 300))

    assert outcome == Ignored(Reason.STALE)


def test_stale_applies_across_trips() -> None:
    outcome = tracker().advance(last(10, 100), report(4, 0, 300, NEXT_TRIP))

    assert outcome == Ignored(Reason.STALE)


def test_position_too_far_in_the_future_is_ignored() -> None:
    outcome = tracker(now=START).advance(None, report(31, 0, 100))

    assert outcome == Ignored(Reason.FUTURE)


def test_small_clock_drift_is_accepted() -> None:
    assert isinstance(tracker(now=START).advance(None, report(30, 0, 100)), Moved)


def test_unknown_line_is_ignored() -> None:
    trip = Trip(UUID(int=1), "ghost", Direction.NORTHBOUND)

    assert tracker().advance(None, report(0, 0, 100, trip)) == Ignored(Reason.UNKNOWN_LINE)


def test_position_far_from_the_path_is_ignored() -> None:
    outcome = tracker().advance(None, report(0, -400, 100))

    assert outcome == Ignored(Reason.OFF_ROUTE)


def test_jitter_behind_keeps_progress_and_point() -> None:
    outcome = moved(tracker().advance(last(0, 500), report(2, 0, 490)))

    assert outcome.progress_meters == 500
    assert outcome.point == PATH.point_at(500)


def test_new_trip_starts_from_the_new_position() -> None:
    outcome = moved(tracker().advance(last(0, 1800), report(2, 0, 30, NEXT_TRIP)))

    assert outcome.progress_meters == pytest.approx(30, abs=0.5)


def test_search_stays_near_the_last_progress_where_the_path_doubles_back() -> None:
    outcome = moved(tracker().advance(last(0, 390), report(2, 40, 400)))

    assert outcome.progress_meters == pytest.approx(400, abs=0.5)


def test_noise_near_a_terminal_loop_does_not_jump_to_the_way_back() -> None:
    outcome = moved(tracker().advance(last(0, 1900), report(2, 45, 1900)))

    assert outcome.progress_meters == pytest.approx(1900, abs=0.5)


def test_a_bus_that_turned_at_the_terminal_advances_along_the_way_back() -> None:
    outcome = moved(tracker().advance(last(0, 2040), report(6, 50, 1900)))

    assert outcome.progress_meters == pytest.approx(2150, abs=0.5)


def test_an_elapsed_gap_widens_the_search_to_the_way_back() -> None:
    outcome = moved(tracker().advance(last(0, 1900), report(60, 50, 1500)))

    assert outcome.progress_meters == pytest.approx(2550, abs=0.5)


@pytest.mark.parametrize(("east", "accepted"), [(-149, True), (-151, False)])
def test_off_route_limit(east: float, accepted: bool) -> None:
    outcome = tracker().advance(None, report(0, east, 400))

    assert isinstance(outcome, Moved) is accepted


@pytest.mark.parametrize(
    ("incoming", "expected"),
    [
        (report(5, -400, 100), Reason.STALE),
        (report(7200, -400, 100), Reason.FUTURE),
        (
            report(20, -400, 100, Trip(UUID(int=1), "ghost", Direction.NORTHBOUND)),
            Reason.UNKNOWN_LINE,
        ),
    ],
)
def test_report_rules_answer_before_the_path_is_consulted(
    incoming: PositionReport, expected: Reason
) -> None:
    assert tracker().advance(last(10, 100), incoming) == Ignored(expected)


def test_moved_becomes_the_next_last_position() -> None:
    outcome = moved(tracker().advance(None, report(2, 0, 100)))

    assert outcome.last_position == LastPosition(
        TRIP, START + timedelta(seconds=2), outcome.progress_meters
    )


def replay(reports: Iterable[PositionReport]) -> list[Moved]:
    subject = tracker()
    state: LastPosition | None = None
    accepted: list[Moved] = []
    for incoming in reports:
        outcome = subject.advance(state, incoming)
        if isinstance(outcome, Moved):
            state = outcome.last_position
            accepted.append(outcome)
    return accepted


fixes = st.lists(
    st.tuples(st.integers(0, 120), st.floats(0, 2000), st.floats(-60, 60), st.floats(-60, 60)),
    min_size=1,
    max_size=40,
)


@st.composite
def messy_streams(draw: st.DrawFn) -> list[PositionReport]:
    """Two consecutive trips, noisy, then duplicated and shuffled."""
    reports = [
        report(offset + seconds, east, north + jitter, trip)
        for trip, offset in ((TRIP, 0), (NEXT_TRIP, 200))
        for seconds, north, east, jitter in draw(fixes)
    ]
    duplicates = draw(st.lists(st.sampled_from(reports), max_size=20))
    return draw(st.permutations(reports + duplicates))


@settings(max_examples=200, deadline=None)
@given(messy_streams())
def test_progress_never_decreases_within_a_trip(stream: list[PositionReport]) -> None:
    for before, after in pairwise(replay(stream)):
        assert after.report.recorded_at > before.report.recorded_at
        assert after.report.trip != before.report.trip or (
            after.progress_meters >= before.progress_meters
        )

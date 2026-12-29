import pytest

from arrivals.domain.trip import Crossing, SegmentRun, TripState
from arrivals_builders import ROUTE, at, movement


def advance(state: TripState, seconds: float, meters: float) -> tuple[TripState, list[Crossing]]:
    advanced, crossings = state.advance(ROUTE, movement(seconds, meters))
    return advanced, list(crossings)


def test_crossing_time_is_interpolated_by_progress() -> None:
    state = TripState.starting(movement(0, 400))

    _, crossings = advance(state, 10, 600)

    assert crossings == [Crossing(1, at(5))]


def test_skipped_stops_are_all_interpolated_and_give_segment_runs() -> None:
    state = TripState.starting(movement(0, 250))

    _, crossings = state.advance(ROUTE, movement(150, 1750))

    assert [(c.stop_index, c.at) for c in crossings] == [(1, at(25)), (2, at(75)), (3, at(125))]
    assert state.runs(crossings) == (SegmentRun(1, 50), SegmentRun(2, 50))


def test_the_first_stop_counts_when_the_vehicle_leaves_it() -> None:
    state = TripState.starting(movement(0, 0))
    state, waiting = advance(state, 60, 0)

    _, leaving = advance(state, 70, 40)

    assert waiting == []
    assert leaving == [Crossing(0, at(60))]


def test_reaching_a_stop_exactly_counts_once() -> None:
    state = TripState.starting(movement(0, 450))
    state, reached = advance(state, 10, 500)

    _, leaving = advance(state, 40, 520)

    assert reached == [Crossing(1, at(10))]
    assert leaving == []


def test_jitter_backwards_does_not_count_a_stop_twice() -> None:
    state = TripState.starting(movement(0, 450))
    state, _ = advance(state, 10, 505)
    state, _ = advance(state, 14, 495)

    _, crossings = advance(state, 18, 510)

    assert crossings == []


def test_a_run_needs_both_ends_observed() -> None:
    state = TripState.starting(movement(0, 450))

    _, crossings = state.advance(ROUTE, movement(10, 550))

    assert state.runs(crossings) == ()


@pytest.mark.parametrize(("seconds", "stale"), [(9, True), (10, True), (11, False)])
def test_only_newer_movements_count(seconds: float, stale: bool) -> None:
    assert TripState.starting(movement(10, 100)).is_stale(movement(seconds, 100)) is stale

from uuid import UUID

import pytest
from arrivals.domain.errors import UnknownRouteError
from arrivals.domain.horizon import Horizon
from arrivals.domain.measurement import Outcome, PendingPredictions, PredictionRecord, summarize
from arrivals.domain.model import ArrivalModel
from arrivals.domain.movement import Direction, Movement
from arrivals.domain.prediction import Arrival
from arrivals_builders import ROUTE, TRIP, at, movement


def record(expected: float, horizon: Horizon = Horizon.NEAR) -> PredictionRecord:
    arrival = Arrival("s1", at(expected - 10), at(expected), at(expected + 10))
    return PredictionRecord(TRIP, horizon, arrival, baseline_at=at(100))


def test_only_the_first_prediction_per_horizon_is_kept() -> None:
    pending = PendingPredictions()
    pending.remember([record(60), record(200, Horizon.MID)])
    pending.remember([record(90)])

    outcomes = pending.resolve(TRIP, "s1", at(65))

    assert [(o.horizon, o.error_seconds, o.covered) for o in outcomes] == [
        (Horizon.NEAR, 5, True),
        (Horizon.MID, 135, False),
    ]
    assert outcomes[0].baseline_error_seconds == 35


def test_an_arrival_is_counted_once() -> None:
    pending = PendingPredictions()
    pending.remember([record(60)])
    pending.resolve(TRIP, "s1", at(65))

    assert pending.resolve(TRIP, "s1", at(65)) == ()


def test_the_report_averages_per_horizon_and_omits_empty_ones() -> None:
    outcomes = [
        Outcome(Horizon.FAR, 30, 90, False, at(0)),
        Outcome(Horizon.NEAR, 10, 20, True, at(0)),
        Outcome(Horizon.FAR, 50, 110, True, at(0)),
    ]

    near, far = summarize(outcomes)

    assert (near.horizon, near.samples, near.interval_coverage) == (Horizon.NEAR, 1, 1)
    assert (far.horizon, far.samples, far.interval_coverage) == (Horizon.FAR, 2, 0.5)
    assert (far.mean_absolute_error_seconds, far.baseline_error_seconds) == (40, 100)


def test_no_observations_means_no_buckets() -> None:
    assert summarize([]) == ()


def test_a_redelivered_movement_changes_nothing() -> None:
    model = ArrivalModel([ROUTE])
    model.apply(movement(0, 400))
    first = model.apply(movement(20, 600))

    assert first is not None
    assert len(first.outcomes) == 1
    assert model.apply(movement(20, 600)) is None


def test_a_new_trip_starts_over() -> None:
    model = ArrivalModel([ROUTE])
    model.apply(movement(0, 1400))

    step = model.apply(movement(10, 100, trip=UUID(int=2)))

    assert step is not None
    assert step.crossings == ()
    assert step.prediction is not None
    assert len(step.prediction.arrivals) == 3


def test_an_old_trip_redelivered_after_a_new_one_is_ignored() -> None:
    model = ArrivalModel([ROUTE])
    model.apply(movement(0, 1400))
    model.apply(movement(10, 100, trip=UUID(int=2)))

    assert model.apply(movement(0, 1400)) is None


def test_an_unknown_route_is_rejected() -> None:
    stray = Movement("bus", TRIP, "other", Direction.SOUTHBOUND, at(0), 0)

    with pytest.raises(UnknownRouteError):
        ArrivalModel([ROUTE]).apply(stray)


def test_jitter_backwards_does_not_bring_a_passed_stop_back() -> None:
    model = ArrivalModel([ROUTE])
    model.apply(movement(0, 400))
    model.apply(movement(10, 505))

    step = model.apply(movement(16, 495))

    assert step is not None
    assert step.prediction is not None
    assert [arrival.stop_id for arrival in step.prediction.arrivals] == ["s2", "s3"]

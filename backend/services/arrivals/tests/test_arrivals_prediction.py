from datetime import timedelta

import pytest

from arrivals.domain.calibration import MAX_FACTOR, MIN_FACTOR, Calibration
from arrivals.domain.horizon import Horizon
from arrivals.domain.prediction import Arrival, Predictor
from arrivals.domain.travel_time import SegmentTimes, TravelTime
from arrivals_builders import ROUTE, at, movement


def predict(meters: float, segments: SegmentTimes | None = None) -> tuple[Arrival, ...]:
    predictor = Predictor(segments or SegmentTimes(), Calibration())
    return predictor.predict(ROUTE, movement(0, meters)).arrivals


def test_initial_travel_time_is_18_kmh_with_35_percent_variation() -> None:
    assert TravelTime.initial(500) == TravelTime(100, 35**2)


def test_observations_move_mean_and_variance_with_weight_02() -> None:
    updated = TravelTime(100, 100).observe(150)

    assert updated.mean_seconds == pytest.approx(110)
    assert updated.variance == pytest.approx(0.8 * (100 + 0.2 * 50**2))


def test_only_remaining_stops_are_predicted() -> None:
    assert [arrival.stop_id for arrival in predict(600)] == ["s2", "s3"]


def test_nothing_is_predicted_at_the_end_of_the_line() -> None:
    assert predict(1500) == ()


def test_the_wait_is_the_rest_of_the_segment_plus_the_next_ones() -> None:
    near, far = predict(750)

    assert (near.expected_at, far.expected_at) == (at(50), at(150))


def test_the_range_is_1_28_deviations_around_the_expected_time() -> None:
    first = predict(0)[0]

    assert first.earliest_at == at(100 - 1.28 * 35)
    assert first.latest_at == at(100 + 1.28 * 35)


def test_a_range_never_starts_in_the_past() -> None:
    segments = SegmentTimes()
    segments.observe(ROUTE, 0, 2000)

    assert predict(0, segments)[0].earliest_at == at(0)


def test_slower_traffic_increases_later_predictions() -> None:
    segments = SegmentTimes()
    segments.observe(ROUTE, 1, 300)

    assert predict(0, segments)[1].expected_at > predict(0)[1].expected_at


def test_a_miss_widens_four_times_more_than_a_hit_narrows() -> None:
    calibration = Calibration()

    calibration.observe(Horizon.NEAR, covered=False)
    calibration.observe(Horizon.MID, covered=True)

    widened = calibration.factor(Horizon.NEAR) - 1
    narrowed = 1 - calibration.factor(Horizon.MID)
    assert widened == pytest.approx(4 * narrowed)
    assert calibration.factor(Horizon.FAR) == 1


@pytest.mark.parametrize(("covered", "limit"), [(False, MAX_FACTOR), (True, MIN_FACTOR)])
def test_the_factor_stays_within_limits(covered: bool, limit: float) -> None:
    calibration = Calibration()

    for _ in range(1000):
        calibration.observe(Horizon.NEAR, covered=covered)

    assert calibration.factor(Horizon.NEAR) == limit


@pytest.mark.parametrize(
    ("minutes", "horizon"),
    [(0, Horizon.NEAR), (3, Horizon.NEAR), (4, Horizon.MID), (30, Horizon.FAR), (31, None)],
)
def test_horizon_buckets(minutes: int, horizon: Horizon | None) -> None:
    assert Horizon.of(timedelta(minutes=minutes)) is horizon

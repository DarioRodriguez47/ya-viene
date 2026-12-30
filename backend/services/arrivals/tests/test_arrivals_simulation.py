from collections.abc import Iterable
from datetime import timedelta
from functools import cache
from itertools import pairwise
from statistics import fmean

import pytest
from arrivals.domain import calibration
from arrivals.domain.horizon import Horizon
from arrivals.domain.measurement import HorizonAccuracy, Outcome, summarize
from arrivals.domain.model import ArrivalModel, Step
from synthetic_fleet import START, Conditions, SyntheticFleet

# Hours of simulated traffic: pure computation, several times slower on a busy machine.
pytestmark = pytest.mark.timeout(240)

DEFAULT = Conditions()
HOURS = 8
WARM_UP = START + timedelta(hours=1)


@cache
def run(seed: int, conditions: Conditions = DEFAULT) -> tuple[Step, ...]:
    fleet = SyntheticFleet(seed, conditions)
    model = ArrivalModel([fleet.route])
    steps = (model.apply(movement) for movement in fleet.movements(HOURS))
    return tuple(step for step in steps if step)


def settled(steps: Iterable[Step]) -> list[Outcome]:
    return [outcome for step in steps for outcome in step.outcomes if outcome.observed_at > WARM_UP]


def report(seed: int) -> dict[Horizon, HorizonAccuracy]:
    return {accuracy.horizon: accuracy for accuracy in summarize(settled(run(seed)))}


@pytest.mark.parametrize("seed", [1, 7, 42])
def test_coverage_converges_on_every_horizon(seed: int) -> None:
    accuracy = report(seed)

    assert set(accuracy) == set(Horizon)
    for bucket in accuracy.values():
        assert bucket.samples > 500
        assert 0.75 <= bucket.interval_coverage <= 0.85


@pytest.mark.parametrize("seed", [1, 7, 42])
def test_model_beats_the_constant_speed_baseline(seed: int) -> None:
    for bucket in report(seed).values():
        assert bucket.mean_absolute_error_seconds < bucket.baseline_error_seconds


def test_every_range_is_ordered_and_never_narrows_with_distance() -> None:
    predictions = [step.prediction for step in run(1) if step.prediction]
    assert predictions
    for prediction in predictions:
        arrivals = prediction.arrivals
        assert all(a.earliest_at <= a.expected_at <= a.latest_at for a in arrivals)
        for near, far in pairwise(arrivals):
            assert near.expected_at < far.expected_at
            # Timestamps are rounded to microseconds.
            tolerance = timedelta(microseconds=2)
            assert far.latest_at - far.earliest_at >= near.latest_at - near.earliest_at - tolerance


def test_overall_coverage_is_near_the_target() -> None:
    assert 0.77 <= fmean(outcome.covered for outcome in settled(run(1))) <= 0.83


def test_without_calibration_the_ranges_are_far_too_narrow(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(calibration, "STEP", 0.0)

    far = summarize(settled(run.__wrapped__(1)))[-1]

    assert far.horizon is Horizon.FAR
    assert far.interval_coverage < 0.65


def test_a_perfect_baseline_is_matched_but_not_beaten() -> None:
    """Every bus drives at 18 km/h on average: there is nothing to learn about speed."""
    flat = Conditions(speed_kmh=(18, 18), traffic_swing=0, dwell_seconds=(0, 0.1))

    for bucket in summarize(settled(run(1, flat))):
        assert bucket.mean_absolute_error_seconds < 1.05 * bucket.baseline_error_seconds

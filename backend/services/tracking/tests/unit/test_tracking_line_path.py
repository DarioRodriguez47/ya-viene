import pytest
from tracking.domain.line_path import LinePath, SearchWindow
from tracking.domain.policy import TrackingPolicy
from yaviene_platform.geo import GeoPoint, shifted

ORIGIN = GeoPoint(-0.2, -78.5)


def at(east: float, north: float) -> GeoPoint:
    return shifted(ORIGIN, east, north)


def path(*corners: tuple[float, float]) -> LinePath:
    return LinePath([at(*corner) for corner in corners], TrackingPolicy())


STRAIGHT = path((0, 0), (0, 2000))
# North, a loop at the terminal, and back along the same street.
SAME_STREET = path((0, 0), (0, 1000), (30, 1030), (0, 1000), (0, 0))
# Two legs 60 m apart.
PARALLEL = path((0, 0), (0, 2000), (60, 2000), (60, 0))


def test_a_first_report_on_a_shared_stretch_takes_the_least_advanced_spot() -> None:
    found = SAME_STREET.project(at(0, 400))

    assert found.progress_meters == pytest.approx(400, abs=0.5)


def test_a_slightly_closer_later_leg_does_not_win() -> None:
    found = PARALLEL.project(at(50, 400))

    assert found.progress_meters == pytest.approx(400, abs=0.5)


def test_a_clearly_closer_later_leg_wins() -> None:
    found = PARALLEL.project(at(60, 400))

    assert found.progress_meters == pytest.approx(3660, abs=0.5)


@pytest.mark.parametrize("offset", [50, 90, 120, 149])
def test_a_noisy_report_on_a_single_stretch_is_not_dragged_back(offset: float) -> None:
    found = STRAIGHT.project(at(offset, 500))

    assert found.progress_meters == pytest.approx(500, abs=0.5)
    assert found.offset_meters == pytest.approx(offset, abs=0.1)


def test_the_window_picks_the_way_back_over_the_shared_street() -> None:
    found = SAME_STREET.project(at(0, 400), SearchWindow(1600, 1900))

    assert found.progress_meters > 1600


def test_the_whole_path_is_searched_when_the_window_is_off_route() -> None:
    found = STRAIGHT.project(at(0, 1500), SearchWindow(0, 100))

    assert found.progress_meters == pytest.approx(1500, abs=0.5)

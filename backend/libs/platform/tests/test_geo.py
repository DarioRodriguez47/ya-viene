import pytest
from yaviene_platform.geo import GeoPoint, Polyline, shifted

ORIGIN = GeoPoint(-0.2, -78.5)


def at(east: float, north: float) -> GeoPoint:
    return shifted(ORIGIN, east, north)


# 1 km north, 50 m east, then 1 km south: two legs that run close to each other.
HAIRPIN = Polyline([at(0, 0), at(0, 1000), at(50, 1000), at(50, 0)])


def test_length_adds_every_segment() -> None:
    assert HAIRPIN.length_meters == pytest.approx(2050, abs=0.5)


@pytest.mark.parametrize(
    ("progress", "expected"),
    [(1030.0, at(30, 1000)), (-10.0, at(0, 0)), (9999.0, at(50, 0))],
)
def test_point_at_walks_the_path_and_stays_inside_it(progress: float, expected: GeoPoint) -> None:
    point = HAIRPIN.point_at(progress)

    assert point.latitude == pytest.approx(expected.latitude, abs=1e-6)
    assert point.longitude == pytest.approx(expected.longitude, abs=1e-6)


def test_nearest_reports_progress_and_offset() -> None:
    found = HAIRPIN.nearest(at(-15, 400))

    assert found.progress_meters == pytest.approx(400, abs=0.5)
    assert found.offset_meters == pytest.approx(15, abs=0.1)


def test_nearest_only_searches_the_requested_stretch() -> None:
    near_return_leg = at(40, 400)

    anywhere = HAIRPIN.nearest(near_return_leg)
    windowed = HAIRPIN.nearest(near_return_leg, 200, 600)

    assert anywhere.progress_meters == pytest.approx(1650, abs=0.5)
    assert windowed.progress_meters == pytest.approx(400, abs=0.5)


def test_stretch_beyond_the_end_uses_the_last_segment() -> None:
    assert HAIRPIN.nearest(at(50, 0), 5000, 6000).progress_meters == pytest.approx(2050, abs=0.5)


def test_repeated_points_are_skipped() -> None:
    path = Polyline([at(0, 0), at(0, 0), at(0, 100)])

    assert path.nearest(at(0, 50)).progress_meters == pytest.approx(50, abs=0.1)


def test_a_path_needs_two_distinct_points() -> None:
    with pytest.raises(ValueError, match="two distinct points"):
        Polyline([ORIGIN, ORIGIN])

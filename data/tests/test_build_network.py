from __future__ import annotations

import json
from itertools import pairwise
from typing import Any

import build_network as bn
import pytest

NETWORK: dict[str, Any] = json.loads(bn.OUTPUT_FILE.read_text(encoding="utf-8"))
DIRECTIONS = [
    pytest.param(line, direction, id=f"{line['id']}-{direction['direction']}")
    for line in NETWORK["lines"]
    for direction in line["directions"]
]
# Quito runs south to north; stations and loops may step back a little (about 330 m).
LATITUDE_BACKTRACK_DEGREES = 0.003
HEADINGS = {"northbound": 1, "southbound": -1}


def point(longitude: float, latitude: float = 0.0) -> bn.Point:
    return bn.Point(longitude, latitude)


def position(stop: dict[str, Any]) -> bn.Point:
    return bn.Point(stop["longitude"], stop["latitude"])


def test_join_reverses_a_first_way_that_points_away_from_the_second() -> None:
    ways = [(point(0.001), point(0.0)), (point(0.001), point(0.002))]

    assert bn.join_ways(ways) == (point(0.0), point(0.001), point(0.002))


def test_join_reverses_a_later_way_drawn_against_the_travel_direction() -> None:
    ways = [(point(0.0), point(0.001)), (point(0.002), point(0.001))]

    assert bn.join_ways(ways) == (point(0.0), point(0.001), point(0.002))


def test_join_keeps_both_ends_of_a_small_gap() -> None:
    ways = [(point(0.0), point(0.001)), (point(0.0011), point(0.002))]

    assert bn.join_ways(ways) == (point(0.0), point(0.001), point(0.0011), point(0.002))


def test_join_rejects_a_large_gap() -> None:
    ways = [(point(0.0), point(0.001)), (point(0.01), point(0.011))]

    with pytest.raises(bn.PathGapError):
        bn.join_ways(ways)


def test_projection_measures_offset_and_progress() -> None:
    path = (point(0.0), point(0.001), point(0.002))

    found = bn.project(point(0.0015, 0.0001), path)

    assert found.point.longitude == pytest.approx(0.0015)
    assert found.offset_meters == pytest.approx(11.12, abs=0.01)
    assert found.progress_meters == pytest.approx(bn.distance(path[0], point(0.0015)))


def test_projection_stops_at_the_ends_of_the_path() -> None:
    path = (point(0.0), point(0.001))

    assert bn.project(point(-0.001), path).progress_meters == 0.0
    assert bn.project(point(0.002), path).point == path[-1]


def test_placing_orders_by_progress_and_drops_far_and_repeated_stops() -> None:
    path = (point(0.0), point(0.01))
    stops = [
        bn.Stop("B", point(0.008)),
        bn.Stop("A", point(0.002, 0.0003)),
        bn.Stop("Far", point(0.005, 0.001)),
        bn.Stop("A", point(0.003)),
    ]

    placed = bn.place(stops, path)

    assert [p.stop for p in placed] == [stops[3], stops[0]]


def test_cut_keeps_only_the_path_between_two_projections() -> None:
    path = (point(0.0), point(0.001), point(0.002), point(0.003))
    start = bn.project(point(0.0005), path)
    end = bn.project(point(0.0025), path)

    assert bn.cut(path, start, end) == (start.point, path[1], path[2], end.point)


def test_simplify_drops_only_points_within_the_tolerance() -> None:
    path = (point(0.0), point(0.001, 0.00001), point(0.002), point(0.003, 0.001))

    assert bn.simplify(path, 3.0) == (path[0], path[2], path[3])


def test_a_direction_with_too_few_stops_is_rejected() -> None:
    relation = bn.Relation(((point(0.0), point(0.001)),), (bn.Stop("Only", point(0.0)),))

    with pytest.raises(bn.TooFewStopsError):
        bn.build_direction("northbound", relation)


def test_unnamed_nodes_are_ignored_and_names_are_tidied() -> None:
    elements: list[dict[str, Any]] = [
        {"type": "node", "id": 1, "tags": {"name": 'Estación Sur "El Recreo"'}},
        {"type": "node", "id": 2, "tags": {}},
        {"type": "node", "id": 3},
    ]

    assert bn.parse_names(elements) == {1: "Estación El Recreo"}


def test_rebuilding_gives_exactly_the_committed_file() -> None:
    assert bn.render(bn.SOURCE_FILE).encode() == bn.OUTPUT_FILE.read_bytes()


def test_file_states_source_licence_and_extraction_date() -> None:
    assert NETWORK["source"]
    assert NETWORK["attribution"] == "© OpenStreetMap contributors"
    assert NETWORK["licence"] == "ODbL 1.0"
    assert NETWORK["extractionDate"] == "2026-12-29"


def test_file_has_the_three_trunk_lines() -> None:
    assert [(line["id"], line["code"], line["system"]) for line in NETWORK["lines"]] == [
        ("trole-c1", "C1", "trolebus"),
        ("trole-c4", "C4", "trolebus"),
        ("ecovia-e1", "E1", "ecovia"),
    ]


def test_stop_ids_are_unique() -> None:
    ids = [
        stop["id"]
        for line in NETWORK["lines"]
        for direction in line["directions"]
        for stop in direction["stops"]
    ]

    assert len(ids) == len(set(ids))


def test_el_recreo_has_one_name_everywhere() -> None:
    names = {
        stop["name"]
        for line in NETWORK["lines"]
        for direction in line["directions"]
        for stop in direction["stops"]
        if "Recreo" in stop["name"]
    }

    assert names == {"Estación El Recreo"}


@pytest.mark.parametrize(("line", "direction"), DIRECTIONS)
def test_direction_runs_between_the_line_terminals(
    line: dict[str, Any], direction: dict[str, Any]
) -> None:
    terminals = [line["southTerminal"], line["northTerminal"]]
    ends = [direction["stops"][0]["name"], direction["stops"][-1]["name"]]

    assert ends == terminals[:: HEADINGS[direction["direction"]]]


@pytest.mark.parametrize(("line", "direction"), DIRECTIONS)
def test_stops_have_strictly_increasing_progress_from_end_to_end(
    line: dict[str, Any], direction: dict[str, Any]
) -> None:
    progress = [stop["progressMeters"] for stop in direction["stops"]]

    assert len(progress) >= bn.MIN_STOPS
    assert all(behind < ahead for behind, ahead in pairwise(progress))
    assert progress[0] == 0
    assert progress[-1] == pytest.approx(direction["lengthMeters"], abs=0.2)


@pytest.mark.parametrize(("line", "direction"), DIRECTIONS)
def test_stops_lie_on_the_path_at_their_progress(
    line: dict[str, Any], direction: dict[str, Any]
) -> None:
    path = [bn.Point(*pair) for pair in direction["path"]]

    assert direction["lengthMeters"] == pytest.approx(bn.cumulative_lengths(path)[-1], abs=0.1)
    for stop in direction["stops"]:
        found = bn.project(position(stop), path)
        assert found.offset_meters <= bn.MAX_STOP_OFFSET_METERS, stop["name"]
        assert found.progress_meters == pytest.approx(stop["progressMeters"], abs=0.1)


@pytest.mark.parametrize(("line", "direction"), DIRECTIONS)
def test_stop_order_makes_geographic_sense(line: dict[str, Any], direction: dict[str, Any]) -> None:
    heading = HEADINGS[direction["direction"]]

    for behind, ahead in pairwise(direction["stops"]):
        step = (ahead["latitude"] - behind["latitude"]) * heading
        travelled = ahead["progressMeters"] - behind["progressMeters"]
        assert step > -LATITUDE_BACKTRACK_DEGREES, (behind["name"], ahead["name"])
        assert travelled >= bn.distance(position(behind), position(ahead)) - 1

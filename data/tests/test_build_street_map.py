from __future__ import annotations

import gzip
import json
import re
from itertools import accumulate, pairwise
from xml.etree import ElementTree

import build_network as bn
import build_street_map as sm
import pytest

ROUTES = sm.load_routes()
OUTPUTS = sm.render(sm.SOURCE_FILE, ROUTES)
SVG_NAMES = [sm.MAIN_NAME, sm.DETAIL_NAME]
SIZE_LIMIT_BYTES = 200_000
# Margin kept between any route and the edge of the drawn area.
EDGE_MARGIN_METERS = 2_000
# Rounding to map units may move a vertex this far.
ROUNDING_METERS = 5.0
MIN_DETAIL_VERTICES = 10_000


def committed(name: str) -> bytes:
    return (sm.OUTPUT_DIR / name).read_bytes()


def vertices(svg: str) -> list[bn.Point]:
    """Every vertex drawn by the paths of a layer that only has lines."""
    found = []
    for start, steps in re.findall(r"M([-\d ]+)l([-\d ]+)", svg):
        numbers = [int(n) for n in re.findall(r"-?\d+", f"{start} {steps}")]
        xs, ys = accumulate(numbers[::2]), accumulate(numbers[1::2])
        found += [
            bn.Point(
                sm.AREA.west + x / sm.UNITS_PER_DEGREE, sm.AREA.north - y / sm.UNITS_PER_DEGREE
            )
            for x, y in zip(xs, ys, strict=True)
        ]
    return found


def way(tags: dict[str, str], *points: tuple[float, float]) -> dict[str, object]:
    return {"tags": tags, "geometry": [{"lon": lon, "lat": lat} for lon, lat in points]}


def test_two_runs_give_identical_outputs() -> None:
    assert sm.render(sm.SOURCE_FILE, ROUTES) == OUTPUTS


@pytest.mark.parametrize("name", [*SVG_NAMES, sm.BOUNDS_NAME])
def test_committed_file_is_what_the_generator_produces(name: str) -> None:
    assert committed(name) == OUTPUTS[name].encode()


def test_bounds_file_states_area_licence_and_date() -> None:
    bounds = json.loads(committed(sm.BOUNDS_NAME))

    assert [bounds[key] for key in ("west", "south", "east", "north")] == list(sm.AREA)
    assert bounds["attribution"] == "© OpenStreetMap contributors"
    assert bounds["licence"] == "ODbL 1.0"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", bounds["extractionDate"])


def test_the_area_holds_every_line_with_margin() -> None:
    for point in (p for route in ROUTES for p in route):
        edges = (
            bn.Point(sm.AREA.west, point.latitude),
            bn.Point(sm.AREA.east, point.latitude),
            bn.Point(point.longitude, sm.AREA.south),
            bn.Point(point.longitude, sm.AREA.north),
        )
        assert sm.AREA.west < point.longitude < sm.AREA.east
        assert sm.AREA.south < point.latitude < sm.AREA.north
        assert min(bn.distance(point, edge) for edge in edges) > EDGE_MARGIN_METERS


@pytest.mark.parametrize("name", SVG_NAMES)
def test_both_layers_share_the_view_of_the_area(name: str) -> None:
    root = ElementTree.fromstring(committed(name))

    assert root.get("viewBox") == "0 0 4400 5000"


@pytest.mark.parametrize("name", SVG_NAMES)
def test_svg_has_only_shapes_without_scripts_or_references(name: str) -> None:
    root = ElementTree.fromstring(committed(name))

    assert {element.tag.split("}")[1] for element in root.iter()} == {"svg", "path"}
    attributes = [(key, value) for element in root.iter() for key, value in element.items()]
    assert not [key for key, _ in attributes if key.startswith("on") or "href" in key]
    assert not [value for _, value in attributes if "url(" in value or "://" in value]


def test_only_the_main_layer_paints_a_background() -> None:
    assert sm.BACKGROUND in OUTPUTS[sm.MAIN_NAME]
    assert re.findall(r'fill="([^"]+)"', OUTPUTS[sm.DETAIL_NAME]) == ["none"]


def test_detail_stays_within_one_kilometre_of_the_routes() -> None:
    segments = [pair for route in ROUTES for pair in pairwise(route)]
    drawn = vertices(OUTPUTS[sm.DETAIL_NAME])
    index = sm.RouteIndex(ROUTES)
    # The exact search is slow, so it only checks what the index cannot confirm, plus a sample.
    doubtful = [p for p in drawn if not index.near(p)] + drawn[::500]

    assert len(drawn) > MIN_DETAIL_VERTICES
    for point in doubtful:
        closest = min(
            bn.distance(point, bn.interpolate(a, b, bn.segment_fraction(point, a, b)))
            for a, b in segments
        )
        assert closest <= sm.DETAIL_RADIUS_METERS + ROUNDING_METERS


def test_both_layers_weigh_at_most_200_kb_compressed() -> None:
    total = sum(len(gzip.compress(committed(name), 9, mtime=0)) for name in SVG_NAMES)

    assert total <= SIZE_LIMIT_BYTES


def test_reduction_keeps_only_what_the_map_draws() -> None:
    routes = sm.RouteIndex([(bn.Point(-78.50, -0.20), bn.Point(-78.50, -0.21))])
    elements = [
        way({"highway": "primary_link", "name": "A"}, (-78.60, -0.20), (-78.59, -0.20)),
        way({"highway": "residential"}, (-78.501, -0.205), (-78.502, -0.205), (-78.55, -0.205)),
        way({"highway": "residential"}, (-78.56, -0.2), (-78.57, -0.2)),
        way({"highway": "tertiary"}, (-78.70, -0.2), (-78.69, -0.2)),
        way({"highway": "footway"}, (-78.50, -0.2), (-78.51, -0.2)),
        {"tags": {"natural": "water"}},
    ]
    answer = {"osm3s": {"timestamp_osm_base": "2030-01-02T03:04:05Z"}, "elements": elements}

    date, layers = sm.reduce_responses([answer], routes)

    assert date == "2030-01-02"
    assert layers == {
        "park": [],
        "water": [],
        "major": [[-7860000, -20000, 1000, 0]],
        "secondary": [],
        "tertiary": [],
        "minor": [[-7850100, -20500, -100, 0]],
    }
    extract = json.loads(sm.render_extract(date, layers))
    assert extract["layers"] == layers
    assert extract["licence"] == "ODbL 1.0"


def test_queries_cover_the_area_and_one_kilometre_around_the_routes() -> None:
    queries = sm.queries([(bn.Point(-78.50, -0.20), bn.Point(-78.49, -0.21))])

    assert "[bbox:-0.370,-78.630,-0.120,-78.410]" in queries["streets.json"]
    assert "[bbox:-0.220,-78.510,-0.190,-78.480]" in queries["small.json"]

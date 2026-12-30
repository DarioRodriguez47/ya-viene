"""Build the street background of the web map from a reduced OpenStreetMap extract.

    python data/build_street_map.py                      build the files, without network
    python data/build_street_map.py renew                download a new extract, then build
    python data/build_street_map.py renew --from DIR     same, from saved Overpass answers

Both SVGs share one viewBox that covers AREA, north up, with the same scale on both axes, so the
web places them by two corners. The detail layer is transparent and goes above the main one.
"""

from __future__ import annotations

import argparse
import json
import math
import urllib.parse
import urllib.request
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping, Sequence
from itertools import pairwise
from pathlib import Path
from typing import Any, NamedTuple

import build_network as bn

SOURCE_FILE = bn.DATA_DIR / "source" / "osm-quito-streets.json"
OUTPUT_DIR = bn.DATA_DIR.parent / "frontend" / "apps" / "web" / "public" / "map"
MAIN_NAME = "streets.svg"
DETAIL_NAME = "streets-detail.svg"
BOUNDS_NAME = "streetBounds.json"
# Beside the code that imports it, so the bounds are part of the build instead of one more request.
BOUNDS_DIR = bn.DATA_DIR.parent / "frontend" / "apps" / "web" / "src" / "features" / "line"


class Area(NamedTuple):
    west: float
    south: float
    east: float
    north: float


AREA = Area(-78.63, -0.37, -78.41, -0.12)
UNITS_PER_DEGREE = 20_000  # one map unit is about 5.6 m
DETAIL_RADIUS_METERS = 1_000.0
# The two simplifications add up to at most 6 m.
EXTRACT_TOLERANCE_METERS = 2.0
RENDER_TOLERANCE_METERS = 4.0
EXTRACT_SCALE = 100_000  # the extract stores integers of 1e-5 degrees
MIN_LINE_POINTS = 2

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "street-map-builder/1.0"
MAIN_QUERY = (
    "[out:json][timeout:120][bbox:{bbox}];"
    '(way[highway~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$"];'
    "way[leisure=park][name];way[natural=water];);out geom qt;"
)
MINOR_QUERY = (
    "[out:json][timeout:180][bbox:{bbox}];"
    'way[highway~"^(residential|unclassified|living_street|pedestrian)$"];out geom qt;'
)
MINOR_HIGHWAYS = ("residential", "unclassified", "living_street", "pedestrian")
LAYER_OF_HIGHWAY = {
    "motorway": "major",
    "trunk": "major",
    "primary": "major",
    "secondary": "secondary",
    "tertiary": "tertiary",
    **dict.fromkeys(MINOR_HIGHWAYS, "minor"),
}
AREA_LAYERS = ("park", "water")
MAIN_LAYERS = ("park", "water", "major", "secondary", "tertiary")

BACKGROUND = "#EFEFEB"
FILLS = {"park": "#DCE5D6", "water": "#D3DEE3"}
# (layer, colour, width in map units), in painting order. vector-effect has no effect inside an
# <image>, so widths scale with the zoom and are a compromise between 20 km and 600 m wide.
MAIN_STROKES = (
    ("tertiary", "#FFFFFF", 5),
    ("secondary", "#FFFFFF", 6.5),
    ("major", "#D2D2CB", 11),
    ("major", "#FFFFFF", 8),
)
DETAIL_STROKES = (("minor", "#FFFFFF", 3),)

Line = tuple[bn.Point, ...]
Layers = dict[str, list[Line]]


class RouteIndex:
    """Answers whether a point is within DETAIL_RADIUS_METERS of any route."""

    def __init__(self, routes: Sequence[Sequence[bn.Point]]) -> None:
        self._cells: defaultdict[tuple[int, int], list[tuple[bn.Point, bn.Point]]] = defaultdict(
            list
        )
        for route in routes:
            for start, end in pairwise(route):
                for cell in self._covered(start, end):
                    self._cells[cell].append((start, end))

    @staticmethod
    def _cell(point: bn.Point) -> tuple[int, int]:
        x, y = bn.to_meters(point)
        return math.floor(x / DETAIL_RADIUS_METERS), math.floor(y / DETAIL_RADIUS_METERS)

    def _covered(self, start: bn.Point, end: bn.Point) -> Iterator[tuple[int, int]]:
        """Cells that hold a point within one radius of the segment, and some more."""
        (ax, ay), (bx, by) = self._cell(start), self._cell(end)
        for x in range(min(ax, bx) - 1, max(ax, bx) + 2):
            for y in range(min(ay, by) - 1, max(ay, by) + 2):
                yield x, y

    def near(self, point: bn.Point) -> bool:
        return any(
            bn.distance(point, bn.interpolate(a, b, bn.segment_fraction(point, a, b)))
            <= DETAIL_RADIUS_METERS
            for a, b in self._cells.get(self._cell(point), ())
        )


def route_paths(network: Mapping[str, Any]) -> list[Line]:
    return [
        tuple(bn.Point(*pair) for pair in direction["path"])
        for line in network["lines"]
        for direction in line["directions"]
    ]


def load_routes() -> list[Line]:
    return route_paths(json.loads(bn.OUTPUT_FILE.read_text(encoding="utf-8")))


def touches_area(start: bn.Point, end: bn.Point) -> bool:
    return (
        min(start.longitude, end.longitude) <= AREA.east
        and max(start.longitude, end.longitude) >= AREA.west
        and min(start.latitude, end.latitude) <= AREA.north
        and max(start.latitude, end.latitude) >= AREA.south
    )


def runs(line: Line, keep: Callable[[bn.Point, bn.Point], bool]) -> Iterator[Line]:
    """The stretches of the line made of consecutive segments that pass `keep`."""
    current: list[bn.Point] = []
    for start, end in pairwise(line):
        if keep(start, end):
            current = [*current, end] if current else [start, end]
        elif current:
            yield tuple(current)
            current = []
    if current:
        yield tuple(current)


def clip(layer: str, line: Line, routes: RouteIndex) -> Iterator[Line]:
    if layer in AREA_LAYERS:
        # A filled shape is kept whole, because cutting it would change its outline.
        if any(touches_area(start, end) for start, end in pairwise(line)):
            yield line
    elif layer == "minor":
        yield from runs(line, lambda a, b: routes.near(a) and routes.near(b))
    else:
        yield from runs(line, touches_area)


def layer_of(tags: Mapping[str, str]) -> str | None:
    if "highway" in tags:
        return LAYER_OF_HIGHWAY.get(tags["highway"].removesuffix("_link"))
    if tags.get("natural") == "water":
        return "water"
    return "park" if tags.get("leisure") == "park" else None


def encode(line: Line) -> list[int]:
    """Flat list of x, y: the first point, then each step from the previous one."""
    points = [(round(p.longitude * EXTRACT_SCALE), round(p.latitude * EXTRACT_SCALE)) for p in line]
    steps = ((b[0] - a[0], b[1] - a[1]) for a, b in pairwise(points))
    return [*points[0], *(value for step in steps if step != (0, 0) for value in step)]


def decode(values: Sequence[int]) -> Line:
    x, y = 0, 0
    line = []
    for step_x, step_y in zip(values[::2], values[1::2], strict=True):
        x, y = x + step_x, y + step_y
        line.append(bn.Point(x / EXTRACT_SCALE, y / EXTRACT_SCALE))
    return tuple(line)


def reduce_responses(
    responses: Sequence[Mapping[str, Any]], routes: RouteIndex
) -> tuple[str, dict[str, list[list[int]]]]:
    """Extraction date and the geometry of the raw Overpass answers that the map draws."""
    layers: dict[str, list[list[int]]] = {name: [] for name in (*MAIN_LAYERS, "minor")}
    for element in (e for response in responses for e in response["elements"]):
        layer = layer_of(element.get("tags", {}))
        if layer is None or "geometry" not in element:
            continue
        line = tuple(map(bn.parse_point, element["geometry"]))
        for piece in clip(layer, line, routes):
            values = encode(bn.simplify(piece, EXTRACT_TOLERANCE_METERS))
            if len(values) >= 2 * MIN_LINE_POINTS:
                layers[layer].append(values)
    date = min(response["osm3s"]["timestamp_osm_base"] for response in responses)[:10]
    return date, layers


def compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def render_extract(date: str, layers: Mapping[str, Sequence[Sequence[int]]]) -> str:
    """One way per line, so that a renewal gives a readable diff."""
    head = {
        "source": "OpenStreetMap via Overpass API",
        "attribution": "© OpenStreetMap contributors",
        "licence": "ODbL 1.0",
        "extractionDate": date,
        "scale": EXTRACT_SCALE,
    }
    body = ",\n".join(
        f"{compact(name)}:[\n" + ",\n".join(map(compact, ways)) + "\n]"
        for name, ways in layers.items()
    )
    return compact(head)[:-1] + ',\n"layers":{\n' + body + "\n}}\n"


def to_units(point: bn.Point) -> tuple[int, int]:
    return (
        round((point.longitude - AREA.west) * UNITS_PER_DEGREE),
        round((AREA.north - point.latitude) * UNITS_PER_DEGREE),
    )


def join_numbers(values: Sequence[int]) -> str:
    """A minus sign already separates two numbers."""
    return " ".join(map(str, values)).replace(" -", "-")


def path_data(line: Line, closed: bool) -> str:
    points = [to_units(p) for p in bn.simplify(line, RENDER_TOLERANCE_METERS)]
    steps = [(b[0] - a[0], b[1] - a[1]) for a, b in pairwise(points) if a != b]
    if not steps:
        return ""
    flat = [value for step in steps for value in step]
    return f"M{join_numbers(points[0])}l{join_numbers(flat)}" + ("z" if closed else "")


def layer_data(layers: Layers, name: str) -> str:
    return "".join(path_data(line, name in AREA_LAYERS) for line in layers[name])


def stroke(layers: Layers, name: str, colour: str, width: float) -> str:
    return (
        f'<path d="{layer_data(layers, name)}" fill="none" stroke="{colour}" '
        f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def view_size() -> tuple[int, int]:
    return to_units(bn.Point(AREA.east, AREA.south))


def svg(shapes: Sequence[str]) -> str:
    width, height = view_size()
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        'preserveAspectRatio="none">\n' + "\n".join(shapes) + "\n</svg>\n"
    )


def main_svg(layers: Layers) -> str:
    width, height = view_size()
    background = f'<path fill="{BACKGROUND}" d="M0 0h{width}v{height}H0z"/>'
    fills = [f'<path fill="{FILLS[n]}" d="{layer_data(layers, n)}"/>' for n in AREA_LAYERS]
    return svg([background, *fills, *(stroke(layers, *style) for style in MAIN_STROKES)])


def detail_svg(layers: Layers) -> str:
    return svg([stroke(layers, *style) for style in DETAIL_STROKES])


def read_layers(extract: Mapping[str, Any], routes: RouteIndex) -> Layers:
    """The extract's geometry, clipped again in case the routes changed since it was made."""
    layers: Layers = {}
    for name, ways in extract["layers"].items():
        lines = [decode(values) for values in ways]
        if name == "minor":
            lines = [piece for line in lines for piece in clip(name, line, routes)]
        layers[name] = lines
    return layers


def render(source_file: Path, routes: Sequence[Line]) -> dict[str, str]:
    """Content of each output file, by name."""
    extract = json.loads(source_file.read_text(encoding="utf-8"))
    layers = read_layers(extract, RouteIndex(routes))
    bounds = {
        **AREA._asdict(),
        **{key: extract[key] for key in ("attribution", "licence", "extractionDate")},
    }
    return {
        MAIN_NAME: main_svg(layers),
        DETAIL_NAME: detail_svg(layers),
        BOUNDS_NAME: compact(bounds) + "\n",
    }


def bbox(south: float, west: float, north: float, east: float) -> str:
    return f"{south:.3f},{west:.3f},{north:.3f},{east:.3f}"


def queries(routes: Sequence[Line]) -> dict[str, str]:
    """Overpass query of each answer, by the file name `renew --from` expects."""
    points = [point for route in routes for point in route]
    # Just over DETAIL_RADIUS_METERS, in degrees.
    margin = 0.01
    around = bbox(
        min(p.latitude for p in points) - margin,
        min(p.longitude for p in points) - margin,
        max(p.latitude for p in points) + margin,
        max(p.longitude for p in points) + margin,
    )
    whole = bbox(AREA.south, AREA.west, AREA.north, AREA.east)
    return {
        "streets.json": MAIN_QUERY.format(bbox=whole),
        "small.json": MINOR_QUERY.format(bbox=around),
    }


def download(query: str) -> Any:
    request = urllib.request.Request(
        OVERPASS_URL,
        data=urllib.parse.urlencode({"data": query}).encode(),
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)


def renew(saved: Path | None) -> None:
    routes = load_routes()
    responses = [
        download(query) if saved is None else json.loads((saved / name).read_text(encoding="utf-8"))
        for name, query in queries(routes).items()
    ]
    date, layers = reduce_responses(responses, RouteIndex(routes))
    SOURCE_FILE.write_text(render_extract(date, layers), encoding="utf-8", newline="\n")


def output_file(name: str) -> Path:
    return (BOUNDS_DIR if name == BOUNDS_NAME else OUTPUT_DIR) / name


def build() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, content in render(SOURCE_FILE, load_routes()).items():
        output_file(name).write_text(content, encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the street background of the web map.")
    parser.add_argument("command", nargs="?", choices=["build", "renew"], default="build")
    parser.add_argument("--from", dest="saved", type=Path, help="folder with saved answers")
    arguments = parser.parse_args()
    if arguments.command == "renew":
        renew(arguments.saved)
    build()


if __name__ == "__main__":
    main()

"""Build network.json, the trunk lines of Quito, from an OpenStreetMap extract."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import accumulate, pairwise
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).parent
SOURCE_FILE = DATA_DIR / "source" / "osm-quito-lines.json"
OUTPUT_FILE = DATA_DIR / "network.json"

EARTH_RADIUS_METERS = 6_371_008.8
# Quito sits on the equator, so one reference latitude is accurate enough for a flat projection.
LONGITUDE_SCALE = math.cos(math.radians(-0.23))
MAX_STOP_OFFSET_METERS = 60.0
MAX_PATH_GAP_METERS = 150.0
SIMPLIFY_TOLERANCE_METERS = 3.0
MIN_STOPS = 15
COORDINATE_DECIMALS = 6
MIN_POINTS_TO_SIMPLIFY = 3

# OSM names some stations differently per direction and drops some accents.
STOP_NAMES: Mapping[str, str] = {
    'Estación Sur "El Recreo"': "Estación El Recreo",
    'Estación Ecovía "El Recreo"': "Estación El Recreo",
    "Plaza Marin": "Plaza Marín",
    "Capuli": "Capulí",
}


class NetworkBuildError(Exception):
    """The source data cannot produce a trustworthy network."""


class PathGapError(NetworkBuildError):
    """Two consecutive ways of a relation are too far apart."""


class TooFewStopsError(NetworkBuildError):
    """A direction kept fewer stops than a trunk line can have."""


class StopOrderError(NetworkBuildError):
    """Two stops share the same progress, so they cannot be ordered."""


@dataclass(frozen=True)
class Point:
    longitude: float
    latitude: float


@dataclass(frozen=True)
class Projection:
    point: Point
    offset_meters: float
    progress_meters: float


@dataclass(frozen=True)
class Stop:
    name: str
    position: Point


@dataclass(frozen=True)
class PlacedStop:
    stop: Stop
    projection: Projection


@dataclass(frozen=True)
class Relation:
    ways: tuple[tuple[Point, ...], ...]
    stops: tuple[Stop, ...]


@dataclass(frozen=True)
class Direction:
    name: str
    length_meters: float
    path: tuple[Point, ...]
    stops: tuple[PlacedStop, ...]


@dataclass(frozen=True)
class LineSpec:
    id: str
    code: str
    name: str
    system: str
    northbound_relation: int
    southbound_relation: int


LINES = (
    LineSpec("trole-c1", "C1", "Trolebús C1", "trolebus", 12113848, 12113850),
    LineSpec("trole-c4", "C4", "Trolebús C4", "trolebus", 85965, 2006760),
    LineSpec("ecovia-e1", "E1", "Ecovía E1", "ecovia", 12110365, 12110323),
)


def to_meters(point: Point) -> tuple[float, float]:
    x = math.radians(point.longitude) * EARTH_RADIUS_METERS * LONGITUDE_SCALE
    return x, math.radians(point.latitude) * EARTH_RADIUS_METERS


def distance(start: Point, end: Point) -> float:
    return math.dist(to_meters(start), to_meters(end))


def cumulative_lengths(path: Sequence[Point]) -> list[float]:
    return list(accumulate((distance(a, b) for a, b in pairwise(path)), initial=0.0))


def segment_fraction(point: Point, start: Point, end: Point) -> float:
    """Position, from 0 to 1, of the point of the segment closest to `point`."""
    (px, py), (ax, ay), (bx, by) = to_meters(point), to_meters(start), to_meters(end)
    dx, dy = bx - ax, by - ay
    squared = dx * dx + dy * dy
    if squared == 0:
        return 0.0
    return max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / squared))


def interpolate(start: Point, end: Point, fraction: float) -> Point:
    return Point(
        start.longitude + (end.longitude - start.longitude) * fraction,
        start.latitude + (end.latitude - start.latitude) * fraction,
    )


def project(point: Point, path: Sequence[Point]) -> Projection:
    """Closest location of the path to `point`."""
    lengths = cumulative_lengths(path)

    def onto(index: int) -> Projection:
        start, end = path[index], path[index + 1]
        fraction = segment_fraction(point, start, end)
        closest = interpolate(start, end, fraction)
        progress = lengths[index] + fraction * (lengths[index + 1] - lengths[index])
        return Projection(closest, distance(point, closest), progress)

    return min(map(onto, range(len(path) - 1)), key=lambda found: found.offset_meters)


def orient(way: Sequence[Point], anchors: Sequence[Point]) -> tuple[Point, ...]:
    """Return the way starting at whichever of its ends is closer to any anchor."""
    head = min(distance(anchor, way[0]) for anchor in anchors)
    tail = min(distance(anchor, way[-1]) for anchor in anchors)
    return tuple(way) if head <= tail else tuple(reversed(way))


def orient_first(ways: Sequence[Sequence[Point]]) -> tuple[Point, ...]:
    """The first way has no predecessor, so it must end where the second one begins."""
    if len(ways) == 1:
        return tuple(ways[0])
    second = ways[1]
    return tuple(reversed(orient(ways[0], (second[0], second[-1]))))


def join_ways(ways: Sequence[Sequence[Point]]) -> tuple[Point, ...]:
    """Chain the ways, in relation order, into one path in travel direction."""
    path = list(orient_first(ways))
    for way in ways[1:]:
        oriented = orient(way, (path[-1],))
        gap = distance(path[-1], oriented[0])
        if gap > MAX_PATH_GAP_METERS:
            raise PathGapError(f"gap of {gap:.0f} m near {path[-1]}")
        path.extend(oriented[1:] if oriented[0] == path[-1] else oriented)
    return tuple(path)


def cut(path: Sequence[Point], start: Projection, end: Projection) -> tuple[Point, ...]:
    inner = (
        point
        for point, length in zip(path, cumulative_lengths(path), strict=True)
        if start.progress_meters < length < end.progress_meters
    )
    return (start.point, *inner, end.point)


def simplify(path: Sequence[Point], tolerance_meters: float) -> tuple[Point, ...]:
    """Douglas-Peucker: drop the points that move the path less than the tolerance."""
    if len(path) < MIN_POINTS_TO_SIMPLIFY:
        return tuple(path)
    chord = (path[0], path[-1])
    offsets = [project(point, chord).offset_meters for point in path[1:-1]]
    farthest = max(range(len(offsets)), key=offsets.__getitem__)
    if offsets[farthest] <= tolerance_meters:
        return chord
    split = farthest + 1
    head = simplify(path[: split + 1], tolerance_meters)
    return (*head[:-1], *simplify(path[split:], tolerance_meters))


def rounded(point: Point) -> Point:
    return Point(
        round(point.longitude, COORDINATE_DECIMALS), round(point.latitude, COORDINATE_DECIMALS)
    )


def place(stops: Sequence[Stop], path: Sequence[Point]) -> tuple[PlacedStop, ...]:
    """Stops close enough to the path, one per name, ordered by progress."""
    placed = (PlacedStop(stop, project(stop.position, path)) for stop in stops)
    nearby = (p for p in placed if p.projection.offset_meters <= MAX_STOP_OFFSET_METERS)
    # Later entries win in a dict, so the closest duplicate of each name goes last.
    farthest_first = sorted(nearby, key=lambda p: p.projection.offset_meters, reverse=True)
    closest_by_name = {p.stop.name: p for p in farthest_first}
    return tuple(sorted(closest_by_name.values(), key=lambda p: p.projection.progress_meters))


def require_strict_order(name: str, stops: Sequence[PlacedStop]) -> None:
    for behind, ahead in pairwise(stops):
        if behind.projection.progress_meters >= ahead.projection.progress_meters:
            raise StopOrderError(f"{name}: {behind.stop.name} and {ahead.stop.name} overlap")


def build_direction(name: str, relation: Relation) -> Direction:
    full_path = join_ways(relation.ways)
    located = place(relation.stops, full_path)
    if len(located) < MIN_STOPS:
        raise TooFewStopsError(f"{name}: only {len(located)} stops")
    trimmed = cut(full_path, located[0].projection, located[-1].projection)
    path = tuple(map(rounded, simplify(trimmed, SIMPLIFY_TOLERANCE_METERS)))
    # Progress is measured on the published path, not on the detailed one.
    stops = place([p.stop for p in located], path)
    require_strict_order(name, stops)
    return Direction(name, cumulative_lengths(path)[-1], path, stops)


def parse_point(raw: Mapping[str, Any]) -> Point:
    return Point(float(raw["lon"]), float(raw["lat"]))


def parse_relation(element: Mapping[str, Any], names: Mapping[int, str]) -> Relation:
    members = element["members"]
    ways = tuple(
        tuple(map(parse_point, member["geometry"])) for member in members if member["type"] == "way"
    )
    # Unnamed nodes are absent from `names`, which drops them here.
    stops = tuple(
        Stop(names[member["ref"]], parse_point(member))
        for member in members
        if member["type"] == "node" and member["ref"] in names
    )
    return Relation(ways, stops)


def parse_names(elements: Sequence[Mapping[str, Any]]) -> dict[int, str]:
    tagged = {
        element["id"]: element.get("tags", {}).get("name", "").strip()
        for element in elements
        if element["type"] == "node"
    }
    return {node: STOP_NAMES.get(name, name) for node, name in tagged.items() if name}


def parse_relations(source: Mapping[str, Any]) -> dict[int, Relation]:
    elements = source["elements"]
    names = parse_names(elements)
    wanted = {r for line in LINES for r in (line.northbound_relation, line.southbound_relation)}
    return {
        element["id"]: parse_relation(element, names)
        for element in elements
        if element["type"] == "relation" and element["id"] in wanted
    }


def slugify(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


def stop_json(prefix: str, placed: PlacedStop) -> dict[str, Any]:
    return {
        "id": f"{prefix}:{slugify(placed.stop.name)}",
        "name": placed.stop.name,
        "latitude": placed.stop.position.latitude,
        "longitude": placed.stop.position.longitude,
        "progressMeters": round(placed.projection.progress_meters, 1),
    }


def direction_json(line_id: str, direction: Direction) -> dict[str, Any]:
    prefix = f"{line_id}:{direction.name}"
    return {
        "direction": direction.name,
        "lengthMeters": round(direction.length_meters, 1),
        "path": [[point.longitude, point.latitude] for point in direction.path],
        "stops": [stop_json(prefix, stop) for stop in direction.stops],
    }


def line_json(spec: LineSpec, relations: Mapping[int, Relation]) -> dict[str, Any]:
    northbound = build_direction("northbound", relations[spec.northbound_relation])
    southbound = build_direction("southbound", relations[spec.southbound_relation])
    return {
        "id": spec.id,
        "code": spec.code,
        "name": spec.name,
        "system": spec.system,
        "southTerminal": northbound.stops[0].stop.name,
        "northTerminal": northbound.stops[-1].stop.name,
        "directions": [direction_json(spec.id, d) for d in (northbound, southbound)],
    }


def build_network(source: Mapping[str, Any]) -> dict[str, Any]:
    relations = parse_relations(source)
    return {
        "source": "OpenStreetMap via Overpass API",
        "attribution": "© OpenStreetMap contributors",
        "licence": "ODbL 1.0",
        "extractionDate": source["osm3s"]["timestamp_osm_base"][:10],
        "lines": [line_json(spec, relations) for spec in LINES],
    }


def render(source_file: Path) -> str:
    source = json.loads(source_file.read_text(encoding="utf-8"))
    return json.dumps(build_network(source), ensure_ascii=False, separators=(",", ":")) + "\n"


def main() -> None:
    OUTPUT_FILE.write_text(render(SOURCE_FILE), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

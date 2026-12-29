// Builds fixture.json (an array of contract `Line`s) from the OpenStreetMap extract.
// It only feeds the fake server: swap it for data/network.json once the network service owns that file.
import { readFileSync, writeFileSync } from "node:fs";

const source = new URL("../../../../data/source/osm-quito-lines.json", import.meta.url);
const { elements } = JSON.parse(readFileSync(source, "utf8"));
const byId = new Map(elements.map((element) => [`${element.type}/${element.id}`, element]));

const LINES = [
  { id: "trole-c1", code: "C1", name: "Trolebús C1", system: "trolebus", south: "El Recreo", north: "El Labrador", relations: { northbound: 12113848, southbound: 12113850 } },
  { id: "trole-c4", code: "C4", name: "Trolebús C4", system: "trolebus", south: "Quitumbe", north: "La Colón", relations: { northbound: 85965, southbound: 2006760 } },
  { id: "ecovia-e1", code: "E1", name: "Ecovía E1", system: "ecovia", south: "Guamaní", north: "Universidades", relations: { northbound: 12110365, southbound: 12110323 } },
];

const METERS_PER_DEGREE = 111_320;
const meters = (a, b) =>
  Math.hypot((b[0] - a[0]) * METERS_PER_DEGREE, (b[1] - a[1]) * METERS_PER_DEGREE);
const round = (value) => Math.round(value * 1e5) / 1e5;
const slug = (name) =>
  name.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

/** Joins the relation's ways end to end, flipping the ones drawn backwards. */
function pathOf(relation) {
  const ways = relation.members
    .filter((member) => member.type === "way" && !/platform/.test(member.role) && member.geometry)
    .map((member) => member.geometry.map(({ lon, lat }) => [lon, lat]));
  const [first = [], second = []] = ways;
  const nearest = (point) => Math.min(meters(point, second[0]), meters(point, second.at(-1)));
  const path = nearest(first[0]) < nearest(first.at(-1)) ? [...first].reverse() : [...first];
  for (const way of ways.slice(1)) {
    const forward = meters(path.at(-1), way[0]) <= meters(path.at(-1), way.at(-1));
    path.push(...(forward ? way : [...way].reverse()));
  }
  return path;
}

function thin(path, spacing = 25) {
  const kept = [path[0]];
  for (const point of path.slice(1)) {
    if (meters(kept.at(-1), point) >= spacing) kept.push(point);
  }
  return kept;
}

function cumulative(path) {
  let total = 0;
  return path.map((point, index) => (total += index ? meters(path[index - 1], point) : 0));
}

function progressOf(point, path, distances) {
  let best = { gap: Infinity, progress: 0 };
  path.forEach((vertex, index) => {
    const gap = meters(point, vertex);
    if (gap < best.gap) best = { gap, progress: distances[index] };
  });
  return best.progress;
}

function directionOf(lineId, direction, relationId) {
  const relation = byId.get(`relation/${relationId}`);
  const full = thin(pathOf(relation));
  const fullDistances = cumulative(full);
  const located = relation.members
    .filter((member) => /^stop/.test(member.role))
    .flatMap((member) => {
      const name = byId.get(`node/${member.ref}`)?.tags?.name?.replaceAll('"', "").trim();
      if (!name) return [];
      return {
        id: `${lineId}:${direction}:${slug(name)}`,
        name,
        latitude: round(member.lat),
        longitude: round(member.lon),
        progressMeters: progressOf([member.lon, member.lat], full, fullDistances),
      };
    })
    .sort((a, b) => a.progressMeters - b.progressMeters);

  // Some relations carry ways beyond the terminals (depot access): keep first stop to last stop.
  const start = located[0].progressMeters;
  const end = located.at(-1).progressMeters;
  const path = full.filter((_, index) => fullDistances[index] >= start && fullDistances[index] <= end);
  const stops = located.map((stop) => ({ ...stop, progressMeters: Math.round(stop.progressMeters - start) }));

  return {
    direction,
    lengthMeters: Math.round(end - start),
    path: path.map(([lon, lat]) => [round(lon), round(lat)]),
    stops,
  };
}

const lines = LINES.map(({ id, code, name, system, south, north, relations }) => ({
  id,
  code,
  name,
  system,
  southTerminal: south,
  northTerminal: north,
  directions: Object.entries(relations).map(([direction, relation]) => directionOf(id, direction, relation)),
}));

writeFileSync(new URL("fixture.json", import.meta.url), `${JSON.stringify(lines)}\n`);
for (const line of lines) {
  for (const { direction, stops, lengthMeters } of line.directions) {
    console.log(line.id, direction, stops.length, "stops", lengthMeters, "m", stops[0].name, "->", stops.at(-1).name);
  }
}

// Virtual vehicles on the real paths of data/network.json. Shared by k6 and Node, so it uses
// neither. A report is a pure function of the vehicle and the time: senders keep no state.

const EARTH_RADIUS_METERS = 6371008.8;
const radians = (degrees) => (degrees * Math.PI) / 180;

export function distanceMeters(a, b) {
  const east = radians(b.longitude - a.longitude) * Math.cos(radians(a.latitude));
  const north = radians(b.latitude - a.latitude);
  return Math.hypot(east, north) * EARTH_RADIUS_METERS;
}

function routeOf(lineId, direction, path) {
  const points = [];
  let travelled = 0;
  for (const [longitude, latitude] of path) {
    const point = { latitude, longitude };
    if (points.length) travelled += distanceMeters(points[points.length - 1], point);
    points.push({ ...point, at: travelled });
  }
  return { lineId, direction, points, length: travelled };
}

export function routesOf(network) {
  return network.lines.flatMap((line) =>
    line.directions.map(({ direction, path }) => routeOf(line.id, direction, path)),
  );
}

function pointAt(route, progress) {
  const after = route.points.findIndex((point) => point.at > progress);
  if (after < 1) return route.points[route.points.length - 1];
  const from = route.points[after - 1];
  const to = route.points[after];
  const along = (progress - from.at) / (to.at - from.at);
  return {
    latitude: from.latitude + along * (to.latitude - from.latitude),
    longitude: from.longitude + along * (to.longitude - from.longitude),
  };
}

const hex = (value, length) => value.toString(16).padStart(length, "0");

/**
 * `run` is { id, startedAt }. `maxSeconds`, when given, keeps every vehicle short of its
 * terminus for that long; otherwise a vehicle that arrives starts a new trip.
 */
export function reportOf(routes, index, run, now, maxSeconds) {
  const route = routes[index % routes.length];
  const speed = 4 + (index % 9) * 0.5;
  const spread = (index * 0.6180339887) % 1;
  const room = maxSeconds ? route.length - speed * maxSeconds : route.length;
  const travelled = spread * room + (speed * (now - run.startedAt)) / 1000;
  const trip = Math.floor(travelled / route.length);
  const { latitude, longitude } = pointAt(route, travelled % route.length);
  return {
    vehicleId: `T${run.id}-${index}`,
    tripId: `${hex(run.id, 8)}-0000-4000-8000-${hex(index * 1000 + trip, 12)}`,
    lineId: route.lineId,
    direction: route.direction,
    recordedAt: new Date(now).toISOString(),
    latitude,
    longitude,
    speedKmh: speed * 3.6,
  };
}

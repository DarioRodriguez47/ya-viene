import type { LiveMessage, Prediction, Vehicle } from "../types";

/** Same shape as a snapshot message, so pure helpers work on both. */
export interface LineData {
  readonly vehicles: readonly Vehicle[];
  readonly arrivals: readonly Prediction[];
}

export const EMPTY_LINE: LineData = { vehicles: [], arrivals: [] };

type MessageType = LiveMessage["type"];
type Reducers = {
  [Type in MessageType]: (state: LineData, message: Extract<LiveMessage, { type: Type }>) => LineData;
};

interface Versioned {
  readonly vehicleId: string;
}

/** Delivery is at least once and may be reordered: an older fact never replaces a newer one. */
function upsertNewer<T extends Versioned>(items: readonly T[], next: T, at: (item: T) => string) {
  const current = items.find((item) => item.vehicleId === next.vehicleId);
  if (!current) return [...items, next];
  if (Date.parse(at(next)) < Date.parse(at(current))) return items;
  return items.map((item) => (item === current ? next : item));
}

const without = <T extends Versioned>(items: readonly T[], vehicleId: string) =>
  items.filter((item) => item.vehicleId !== vehicleId);

const reducers: Reducers = {
  snapshot: (_state, { vehicles, arrivals }) => ({ vehicles, arrivals }),
  vehicle: (state, { vehicle }) => {
    const vehicles = upsertNewer(state.vehicles, vehicle, (item) => item.recordedAt);
    if (vehicles === state.vehicles) return state;
    const arrivals = state.arrivals.filter(
      (item) => item.vehicleId !== vehicle.vehicleId || item.tripId === vehicle.tripId,
    );
    return { vehicles, arrivals };
  },
  arrivals: (state, { arrivals: prediction }) => ({
    ...state,
    arrivals: upsertNewer(state.arrivals, prediction, (item) => item.basedOn),
  }),
  "vehicle-gone": (state, { vehicleId }) => ({
    vehicles: without(state.vehicles, vehicleId),
    arrivals: without(state.arrivals, vehicleId),
  }),
};

export function reduceLine(state: LineData, message: LiveMessage): LineData {
  if (!Object.hasOwn(reducers, message.type)) return state;
  const reducer = reducers[message.type] as (state: LineData, message: LiveMessage) => LineData;
  return reducer(state, message);
}

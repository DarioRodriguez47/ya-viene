import type { LineData } from "../live/reduceLine";
import type { Direction } from "../types";

const MINUTE_MS = 60_000;

export interface VisibleArrival {
  readonly vehicleId: string;
  readonly direction: Direction;
  readonly stopId: string;
  /** Epoch milliseconds, server time. */
  readonly earliestAt: number;
  readonly expectedAt: number;
  readonly latestAt: number;
}

export interface MinuteRange {
  readonly fromMinutes: number;
  readonly toMinutes: number;
  readonly arriving: boolean;
}

export type StopArrival = VisibleArrival & MinuteRange;

/** Every predicted arrival that can still happen at `now` (server time). */
export function visibleArrivals(snapshot: LineData, now: number): VisibleArrival[] {
  return snapshot.arrivals.flatMap(({ vehicleId, direction, arrivals }) =>
    arrivals
      .map((arrival) => ({
        vehicleId,
        direction,
        stopId: arrival.stopId,
        earliestAt: Date.parse(arrival.earliestAt),
        expectedAt: Date.parse(arrival.expectedAt),
        latestAt: Date.parse(arrival.latestAt),
      }))
      .filter((arrival) => arrival.latestAt > now),
  );
}

/** Rounds outwards so the range never promises more precision than the prediction. */
export function toMinuteRange(earliestAt: number, latestAt: number, now: number): MinuteRange {
  const fromMinutes = Math.max(0, Math.floor((earliestAt - now) / MINUTE_MS));
  const roundedTo = Math.max(1, Math.ceil((latestAt - now) / MINUTE_MS));
  const collapsed = fromMinutes > 0 && roundedTo <= fromMinutes;
  return {
    fromMinutes,
    toMinutes: collapsed ? fromMinutes + 1 : roundedTo,
    arriving: earliestAt <= now && latestAt - now < MINUTE_MS,
  };
}

/** Arrivals at one stop, nearest first. */
export function arrivalsForStop(snapshot: LineData, stopId: string, now: number): StopArrival[] {
  return visibleArrivals(snapshot, now)
    .filter((arrival) => arrival.stopId === stopId)
    .sort((a, b) => a.expectedAt - b.expectedAt || a.earliestAt - b.earliestAt)
    .map((arrival) => ({ ...arrival, ...toMinuteRange(arrival.earliestAt, arrival.latestAt, now) }));
}

export function formatRange({ fromMinutes, toMinutes, arriving }: MinuteRange): string {
  if (arriving) return "Llegando";
  if (fromMinutes === 0) return `menos de ${toMinutes} min`;
  return `${fromMinutes} a ${toMinutes} min`;
}

/** The same range for screen readers, which would read "min" literally. */
export function speakRange({ fromMinutes, toMinutes, arriving }: MinuteRange): string {
  if (arriving) return "llegando";
  if (toMinutes === 1) return "en menos de 1 minuto";
  if (fromMinutes === 0) return `en menos de ${toMinutes} minutos`;
  return `entre ${fromMinutes} y ${toMinutes} minutos`;
}

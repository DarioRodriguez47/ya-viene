import type { Direction, Stop } from "@yaviene/client";

/** Line lives in the path; direction and stop in the query, so a link carries all three. */
export interface Selection {
  readonly direction: Direction;
  readonly stopId: string | null;
}

const DIRECTION_BY_PARAM = new Map<string, Direction>([
  ["norte", "northbound"],
  ["sur", "southbound"],
]);

const PARAM_BY_DIRECTION: Record<Direction, string> = { northbound: "norte", southbound: "sur" };

export const readSelection = (params: URLSearchParams): Selection => ({
  direction: DIRECTION_BY_PARAM.get(params.get("sentido") ?? "") ?? "northbound",
  stopId: params.get("parada"),
});

export function writeSelection({ direction, stopId }: Selection): URLSearchParams {
  const params = new URLSearchParams({ sentido: PARAM_BY_DIRECTION[direction] });
  if (stopId) params.set("parada", stopId);
  return params;
}

/** The stop with the same name on the other side of the street, if there is one. */
export function twinStop(
  stopId: string | null,
  from: readonly Stop[],
  to: readonly Stop[],
): string | null {
  const name = from.find((stop) => stop.id === stopId)?.name;
  return to.find((stop) => stop.name === name)?.id ?? null;
}

import type { Direction, LineSummary } from "@yaviene/client";

export const DIRECTION_WORD: Record<Direction, string> = {
  northbound: "norte",
  southbound: "sur",
};

export const OPPOSITE: Record<Direction, Direction> = {
  northbound: "southbound",
  southbound: "northbound",
};

const DESTINATION: Record<Direction, (line: LineSummary) => string> = {
  northbound: (line) => line.northTerminal,
  southbound: (line) => line.southTerminal,
};

/** What the windshield sign of a bus going this way reads. */
export const destinationOf = (line: LineSummary, direction: Direction): string =>
  DESTINATION[direction](line);

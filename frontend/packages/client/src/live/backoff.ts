const FIRST_DELAY_MS = 500;
const MAX_DELAY_MS = 15_000;
const JITTER = 0.3;

/** Doubles from 0.5 s to 15 s; the jitter spreads out clients that lost the server together. */
export function reconnectDelayMs(attempt: number, random: number): number {
  const base = Math.min(MAX_DELAY_MS, FIRST_DELAY_MS * 2 ** attempt);
  return Math.max(FIRST_DELAY_MS, Math.round(base * (1 - JITTER * random)));
}

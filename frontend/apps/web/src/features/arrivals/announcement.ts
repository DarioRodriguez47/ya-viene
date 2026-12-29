export interface Candidate {
  /** Changes when there is real news: another stop, or buses appearing, arriving or leaving. */
  readonly key: string;
  readonly text: string;
}

export interface Announcement extends Candidate {
  readonly at: number;
}

const QUIET_MS = 60_000;

/** Keeps screen readers informed without reading every correction of the estimate. */
export function nextAnnouncement(
  previous: Announcement | null,
  candidate: Candidate,
  now: number,
): Announcement {
  if (!previous || previous.key !== candidate.key) return { ...candidate, at: now };
  const tooSoon = now - previous.at < QUIET_MS;
  if (tooSoon || previous.text === candidate.text) return previous;
  return { ...candidate, at: now };
}

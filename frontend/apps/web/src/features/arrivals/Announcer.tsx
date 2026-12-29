import { useState } from "react";
import { nextAnnouncement, type Announcement, type Candidate } from "./announcement";

interface AnnouncerProps {
  readonly candidate: Candidate | null;
  readonly now: number;
}

export function Announcer({ candidate, now }: AnnouncerProps) {
  const [current, setCurrent] = useState<Announcement | null>(null);
  const next = candidate ? nextAnnouncement(current, candidate, now) : current;
  if (next !== current) setCurrent(next);

  return (
    <p className="sr-only" aria-live="polite" data-testid="announcement">
      {current?.text}
    </p>
  );
}

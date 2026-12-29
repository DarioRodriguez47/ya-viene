import type { FeedState } from "../../shared/feeds";
import { formatAge, formatClock } from "../../shared/time";
import { Notice } from "../../shared/ui/Notice";

interface FreshnessProps {
  readonly feed: FeedState;
  /** Phone time. */
  readonly now: number;
}

/** Says when what is on screen is not live, and from what time it is. */
export function Freshness({ feed, now }: FreshnessProps) {
  const { connection, updatedAt, clockOffsetMs } = feed;
  if (connection === "live") return null;
  if (connection === "unknown-line") return <Notice title="Esta línea ya no existe." />;
  const offline = connection === "reconnecting";
  if (updatedAt === null) {
    return offline ? (
      <Notice title="Sin conexión.">Todavía no logramos conectar con los buses en vivo.</Notice>
    ) : (
      <Notice title="Buscando buses" />
    );
  }
  const at = formatClock(updatedAt + clockOffsetMs);
  return (
    <Notice title={offline ? "Sin conexión." : "Conectando."}>
      {`Ves los datos de las ${at} (${formatAge(now - updatedAt)}).`}
    </Notice>
  );
}

import type { LineStreamState } from "@yaviene/client";
import { formatAge, formatClock } from "../../shared/time";
import styles from "./ConnectionNotice.module.css";

interface ConnectionNoticeProps {
  readonly live: LineStreamState;
  /** Device time. */
  readonly now: number;
}

export function ConnectionNotice({ live, now }: ConnectionNoticeProps) {
  if (live.status !== "reconnecting") return null;
  const { updatedAt, clockOffsetMs } = live;

  return (
    <div className={styles.notice}>
      <p role="status">
        <strong>Sin conexión.</strong>{" "}
        {updatedAt === null
          ? "Todavía no logramos conectar con los buses en vivo."
          : `Ves los datos de las ${formatClock(updatedAt + clockOffsetMs)}.`}{" "}
        Volvemos a intentar solos.
      </p>
      {updatedAt !== null && <p>Último dato {formatAge(now - updatedAt)}.</p>}
    </div>
  );
}

import type { Pipeline } from "@yaviene/client";
import { formatAge, formatClock } from "../../shared/time";
import styles from "./PipelineStatus.module.css";

const STATUS_WORD: Record<Pipeline["status"], string> = {
  flowing: "Fluyendo",
  delayed: "Con retraso",
  stopped: "Detenido",
};

/** How much of the square is filled: all, half or nothing. */
const FILL_WIDTH: Record<Pipeline["status"], number> = { flowing: 20, delayed: 10, stopped: 0 };

interface PipelineStatusProps {
  /** Missing when the server has never answered. */
  readonly pipeline: Pipeline | undefined;
  /** Device time of the last answer. */
  readonly answeredAt: number;
  /** The server stopped answering: whatever is shown is old. */
  readonly down: boolean;
  /** Device time. */
  readonly now: number;
}

export function PipelineStatus({ pipeline, answeredAt, down, now }: PipelineStatusProps) {
  return (
    <section className={styles.band} aria-labelledby="status-title">
      <h2 id="status-title" className="sr-only">
        Estado
      </h2>
      {down && (
        <p role="alert" className={styles.down}>
          <strong>El servidor no responde.</strong>{" "}
          {pipeline ? `Ves datos antiguos, de las ${formatClock(answeredAt)}.` : "Todavía no hay datos."}{" "}
          Seguimos intentando.
        </p>
      )}
      {pipeline && (
        <div className={styles.reading} data-old={down}>
          <p className={styles.state}>
            <svg className={styles.square} viewBox="0 0 20 20" aria-hidden="true">
              <rect width={FILL_WIDTH[pipeline.status]} height="20" fill="currentColor" />
              <rect x="1" y="1" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" />
            </svg>
            {STATUS_WORD[pipeline.status]}
          </p>
          <p className={styles.buses}>
            <strong>{pipeline.activeVehicles}</strong> buses activos
          </p>
          <p className={styles.movement}>
            {pipeline.lastMovementAt
              ? `Último movimiento ${formatAge(now - Date.parse(pipeline.lastMovementAt))}`
              : "Todavía no se ha movido ningún bus"}
          </p>
        </div>
      )}
    </section>
  );
}

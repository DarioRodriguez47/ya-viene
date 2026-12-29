import type { Pipeline } from "@yaviene/client";
import { formatAge } from "../../shared/time";
import styles from "./PipelineStatus.module.css";

const STATUS_WORD: Record<Pipeline["status"], string> = {
  flowing: "Fluyendo",
  delayed: "Con retraso",
  stopped: "Detenido",
};

const GROUP_WORD: Record<Pipeline["consumers"][number]["group"], string> = {
  tracking: "Seguimiento",
  arrivals: "Llegadas",
};

interface PipelineStatusProps {
  readonly pipeline: Pipeline;
  /** Device time. */
  readonly now: number;
}

export function PipelineStatus({ pipeline, now }: PipelineStatusProps) {
  const { status, activeVehicles, lastMovementAt, consumers } = pipeline;

  return (
    <section className={styles.status} aria-labelledby="status-title">
      <h2 id="status-title">Estado</h2>
      <p className={styles.sign} data-status={status}>
        {STATUS_WORD[status]}
      </p>
      <p>
        <strong className={styles.count}>{activeVehicles}</strong> buses activos
      </p>
      <p>
        {lastMovementAt
          ? `Último movimiento ${formatAge(now - Date.parse(lastMovementAt))}.`
          : "Todavía no se ha movido ningún bus."}
      </p>
      <table className={styles.table}>
        <caption>Cola de cada consumidor</caption>
        <thead>
          <tr>
            <th scope="col">Consumidor</th>
            <th scope="col">Atraso</th>
            <th scope="col">Sin confirmar</th>
          </tr>
        </thead>
        <tbody>
          {consumers.map(({ group, lag, pending }) => (
            <tr key={group}>
              <th scope="row">{GROUP_WORD[group]}</th>
              <td>{lag}</td>
              <td>{pending}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

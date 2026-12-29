import { formatClock } from "../../shared/time";
import { useNow } from "../../shared/useNow";
import { Accuracy } from "./Accuracy";
import { FaultControl } from "./FaultControl";
import styles from "./OperationsPage.module.css";
import { Partitions } from "./Partitions";
import { PipelineStatus } from "./PipelineStatus";
import { usePipeline } from "./usePipeline";

/** An answer older than this is no longer the present, even without an explicit error. */
const OLD_AFTER_MS = 4_000;

export function OperationsPage() {
  const { pipeline, recovery, startMeasurement, cancelMeasurement } = usePipeline();
  const now = useNow();
  const { data, dataUpdatedAt, errorUpdatedAt, isError } = pipeline;
  const old = data !== undefined && (isError || now - dataUpdatedAt > OLD_AFTER_MS);
  const silent = data === undefined && errorUpdatedAt > 0;
  const affected = recovery && recovery.phase !== "unseen" ? recovery.affected : [];

  return (
    <main className={styles.page}>
      <h1 className={styles.title}>Operación</h1>
      {(old || silent) && (
        <p role="alert" className={styles.down}>
          <strong>El servidor no responde.</strong>{" "}
          {data ? `Ves datos antiguos, de las ${formatClock(dataUpdatedAt)}.` : "Todavía no hay datos."}{" "}
          Seguimos intentando.
        </p>
      )}
      {data === undefined && !silent && <p role="status">Consultando el sistema</p>}
      <div className={styles.columns}>
        {data && (
          <>
            <div className={styles.live} data-old={old}>
              <PipelineStatus pipeline={data} now={now} />
            </div>
            <div className={styles.live} data-old={old}>
              <Partitions partitions={data.partitions} affected={affected} />
            </div>
          </>
        )}
        <FaultControl
          recovery={recovery}
          ready={data !== undefined && !old}
          now={now}
          onRequest={startMeasurement}
          onRefused={cancelMeasurement}
        />
      </div>
      <Accuracy />
    </main>
  );
}

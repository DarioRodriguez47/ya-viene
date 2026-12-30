import { useNow } from "../../shared/useNow";
import { useTitle } from "../../shared/useTitle";
import { Accuracy } from "./Accuracy";
import { FaultControl } from "./FaultControl";
import styles from "./OperationsPage.module.css";
import { Partitions } from "./Partitions";
import { PipelineStatus } from "./PipelineStatus";
import { Queue } from "./Queue";
import { usePipeline } from "./usePipeline";

/** An answer older than this is no longer the present, even without an explicit error. */
const OLD_AFTER_MS = 4_000;

export function OperationsPage() {
  const { pipeline, recovery, startMeasurement, cancelMeasurement } = usePipeline();
  const now = useNow();
  useTitle("Operación");
  const { data, dataUpdatedAt, errorUpdatedAt, isError } = pipeline;
  const old = data !== undefined && (isError || now - dataUpdatedAt > OLD_AFTER_MS);
  const silent = data === undefined && errorUpdatedAt > 0;
  const affected = recovery && recovery.phase !== "unseen" ? recovery.affected : [];

  return (
    <main className={styles.page}>
      <h1 className="sr-only">Operación</h1>
      {data || silent ? (
        <PipelineStatus pipeline={data} answeredAt={dataUpdatedAt} down={old || silent} now={now} />
      ) : (
        <p role="status" className={styles.loading}>
          Consultando el sistema
        </p>
      )}
      {/* The order here is the order on a phone; wider screens place each part in its column. */}
      <div className={styles.columns}>
        <div className={styles.fault}>
          <FaultControl
            recovery={recovery}
            ready={data !== undefined && !old}
            now={now}
            onRequest={startMeasurement}
            onRefused={cancelMeasurement}
          />
        </div>
        {data && (
          <>
            <div className={styles.partitions} data-old={old}>
              <Partitions partitions={data.partitions} affected={affected} />
            </div>
            <div className={styles.queue} data-old={old}>
              <Queue consumers={data.consumers} />
            </div>
          </>
        )}
        <div className={styles.accuracy}>
          <Accuracy />
        </div>
      </div>
    </main>
  );
}

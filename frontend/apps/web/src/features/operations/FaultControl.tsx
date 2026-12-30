import { useMutation } from "@tanstack/react-query";
import { ApiError } from "@yaviene/client";
import { useState } from "react";
import { useServices } from "../../shared/services";
import styles from "./FaultControl.module.css";
import type { Recovery } from "./recovery";
import section from "./Section.module.css";

const COOLDOWN_SECONDS = 30;

type Refusal =
  | { readonly kind: "wait"; readonly until: number }
  | { readonly kind: "disabled" }
  | { readonly kind: "failed" };

function refusalOf(error: unknown): Refusal {
  if (!(error instanceof ApiError)) return { kind: "failed" };
  if (error.status === 403) return { kind: "disabled" };
  if (error.status !== 429) return { kind: "failed" };
  return { kind: "wait", until: Date.now() + (error.retryAfterSeconds ?? COOLDOWN_SECONDS) * 1000 };
}

const spoken = (seconds: number) => seconds.toLocaleString("es-EC", { maximumFractionDigits: 1 });

const listed = (partitions: readonly number[]) =>
  new Intl.ListFormat("es-EC").format(partitions.map(String));

function outcomeOf(recovery: Recovery): string {
  if (recovery.phase === "unseen") {
    return "No vimos ningún cambio de dueño, así que no hay un tiempo que mostrar.";
  }
  if (recovery.phase === "measuring") {
    if (recovery.affected.length === 0) {
      return "Fallo pedido. Esperando a ver qué particiones se quedan sin dueño.";
    }
    return `Midiendo la recuperación. Particiones afectadas: ${listed(recovery.affected)}.`;
  }
  const bound = recovery.upperBound ? "como mucho " : "";
  const unseen = recovery.sawOrphan
    ? ""
    : " El cambio ocurrió entre dos consultas y no llegamos a verlas sin dueño.";
  return `Recuperado en ${bound}${spoken(recovery.seconds)} s. Particiones afectadas: ${listed(recovery.affected)}.${unseen}`;
}

interface FaultControlProps {
  readonly recovery: Recovery | null;
  /** False while there is no fresh picture to compare against. */
  readonly ready: boolean;
  /** Device time. */
  readonly now: number;
  onRequest(): void;
  onRefused(): void;
}

export function FaultControl({ recovery, ready, now, onRequest, onRefused }: FaultControlProps) {
  const { operations } = useServices();
  const [refusal, setRefusal] = useState<Refusal | null>(null);
  const crash = useMutation({
    mutationFn: () => operations.crashTrackingWorker(),
    onMutate: () => {
      setRefusal(null);
      onRequest();
    },
    onError: (error) => {
      setRefusal(refusalOf(error));
      onRefused();
    },
  });

  // The clock ticks once a second, so it can trail the answer that set `until`.
  const waitSeconds = refusal?.kind === "wait" ? Math.max(0, Math.ceil((refusal.until - now) / 1000)) : 0;
  const busy = crash.isPending || recovery?.phase === "measuring";
  const blocked = !ready || busy || waitSeconds > 0 || refusal?.kind === "disabled";
  const refused = waitSeconds > 0 || refusal?.kind === "disabled" || refusal?.kind === "failed";
  const idle = refused ? "" : "Todavía no has provocado ninguna caída.";

  return (
    <section className={section.section} aria-labelledby="fault-title">
      <h2 id="fault-title" className={section.title}>
        Provocar una caída
      </h2>
      <p className={styles.intro}>Se cae un worker de seguimiento y otro tiene que quedarse con sus particiones.</p>
      <button type="button" className={styles.button} disabled={blocked} onClick={() => crash.mutate()}>
        Tumbar un worker
      </button>
      <div className={styles.result}>
        <p role="status">{recovery ? outcomeOf(recovery) : idle}</p>
        <div role="status">
          {waitSeconds > 0 && <p>Hubo un fallo hace poco. Espera {waitSeconds} s para pedir otro.</p>}
          {refusal?.kind === "disabled" && <p>La provocación de fallos está desactivada en este servidor.</p>}
          {refusal?.kind === "failed" && <p>No se pudo pedir el fallo. Prueba de nuevo.</p>}
        </div>
      </div>
    </section>
  );
}

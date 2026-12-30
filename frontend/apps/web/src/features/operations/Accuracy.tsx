import { useQuery } from "@tanstack/react-query";
import type { AccuracyBucket, AccuracyReport } from "@yaviene/client";
import { useServices } from "../../shared/services";
import section from "./Section.module.css";
import styles from "./Accuracy.module.css";

const REFRESH_MS = 10_000;

const HORIZON_WORD: Record<AccuracyBucket["horizonMinutes"], string> = {
  "0-3": "0 a 3 min",
  "3-10": "3 a 10 min",
  "10-30": "10 a 30 min",
};

const seconds = (value: number) => `${Math.round(value)} s`;

export function Accuracy() {
  const { arrivals } = useServices();
  const report = useQuery({
    queryKey: ["accuracy"],
    queryFn: () => arrivals.getAccuracy(),
    staleTime: 0,
    refetchInterval: REFRESH_MS,
    retry: false,
  });

  return (
    <section className={section.section} aria-labelledby="accuracy-title">
      <h2 id="accuracy-title" className={section.title}>
        Precisión medida
      </h2>
      {report.isError && (
        <p role="status" className={styles.stale}>
          {report.data
            ? "No pudimos actualizar la precisión. Ves la medición anterior."
            : "No pudimos cargar la precisión. Seguimos intentando."}
        </p>
      )}
      {report.isPending && !report.isError && <p>Cargando la precisión</p>}
      {report.data && <Report report={report.data} />}
    </section>
  );
}

function Report({ report }: { readonly report: AccuracyReport }) {
  const { windowMinutes, observedArrivals, buckets } = report;

  if (buckets.length === 0) {
    return (
      <p className={styles.note}>
        Todavía no hay nada que medir: hace falta ver buses llegar a sus paradas y compararlos con lo que
        predijimos. Vuelve en unos minutos.
      </p>
    );
  }

  return (
    <>
      <p className={styles.note}>
        {observedArrivals} llegadas observadas en los últimos {windowMinutes} min. El objetivo es que el 80 %
        caiga dentro del rango.
      </p>
      <table className={`${section.table} ${section.figures} ${styles.table}`} aria-labelledby="accuracy-title">
        <thead>
          <tr>
            <th scope="col">Antelación</th>
            <th scope="col">Error medio</th>
            <th scope="col">Error a 18 km/h fijos</th>
            <th scope="col">Dentro del rango</th>
            <th scope="col">Muestras</th>
          </tr>
        </thead>
        <tbody>
          {buckets.map((bucket) => (
            <tr key={bucket.horizonMinutes}>
              <th scope="row">{HORIZON_WORD[bucket.horizonMinutes]}</th>
              <td data-label="Error medio">{seconds(bucket.meanAbsoluteErrorSeconds)}</td>
              <td data-label="Error a 18 km/h fijos">{seconds(bucket.baselineErrorSeconds)}</td>
              <td data-label="Dentro del rango">{Math.round(bucket.intervalCoverage * 100)} %</td>
              <td data-label="Muestras">{bucket.samples}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

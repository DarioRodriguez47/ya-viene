import type { LineDirection, LineSummary, Vehicle } from "@yaviene/client";
import { useMemo, useRef } from "react";
import { MapDrawing } from "./MapDrawing";
import { frameOf, mapModel } from "./mapModel";
import styles from "./RouteMap.module.css";
import { usePanelSize } from "./usePanelSize";
import { fitLine } from "./view";

interface RouteMapProps {
  readonly line: LineSummary;
  readonly route: LineDirection;
  readonly vehicles: readonly Vehicle[];
  readonly selectedId: string | null;
}

/** The real geometry of the line over the streets of Quito. */
export function RouteMap({ line, route, vehicles, selectedId }: RouteMapProps) {
  const panel = useRef<HTMLDivElement>(null);
  const size = usePanelSize(panel);
  const model = useMemo(() => mapModel(route), [route]);
  const frame = frameOf(model, size);

  return (
    <figure className={styles.figure} data-system={line.system}>
      <figcaption className={styles.title}>
        <h2>Trazado</h2>
      </figcaption>
      <div ref={panel} className={styles.canvas} data-testid="map-panel">
        <MapDrawing
          line={line}
          direction={route.direction}
          model={model}
          view={fitLine(frame)}
          frame={frame}
          vehicles={vehicles}
          selectedId={selectedId}
        />
        <p className={styles.north}>Norte</p>
        <p className={styles.south}>Sur</p>
      </div>
    </figure>
  );
}

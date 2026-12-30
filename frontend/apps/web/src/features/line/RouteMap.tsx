import type { LineDirection, LineSummary, Vehicle } from "@yaviene/client";
import { useMemo, useRef, type KeyboardEvent } from "react";
import { MapBackdrop } from "./MapBackdrop";
import { MapControls } from "./MapControls";
import { MapDrawing } from "./MapDrawing";
import { mapKey, ZOOM_STEP } from "./mapKeys";
import { frameOf, mapModel } from "./mapModel";
import styles from "./RouteMap.module.css";
import { useMapGestures } from "./useMapGestures";
import { useMapView } from "./useMapView";
import { usePanelSize } from "./usePanelSize";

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
  const frame = useMemo(() => frameOf(model, size), [model, size]);
  const selected = model.stops.find((stop) => stop.id === selectedId);
  const { view, whole, cameClose, zoomBy, panBy, showLine } = useMapView(
    `${line.id}:${route.direction}`,
    frame,
    selected,
  );
  useMapGestures(panel, { whole, panBy, zoomBy });

  const onKeyDown = (event: KeyboardEvent) => {
    // With Ctrl or ⌘ the same keys zoom the page, which stays the browser's.
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const moved = mapKey(event.key, {
      panBy,
      zoomBy: (factor) => zoomBy(factor, undefined, true),
      showLine,
    });
    if (moved) event.preventDefault();
  };

  return (
    <figure className={styles.figure} data-system={line.system}>
      <figcaption className={styles.title}>
        <h2>Trazado</h2>
        <MapControls
          onZoomIn={() => zoomBy(ZOOM_STEP, undefined, true)}
          onZoomOut={() => zoomBy(1 / ZOOM_STEP, undefined, true)}
          onShowLine={showLine}
        />
      </figcaption>
      {/* The map itself takes the keyboard, the way an interactive map does. */}
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions */}
      <div
        ref={panel}
        className={whole ? `${styles.canvas} ${styles.whole}` : styles.canvas}
        data-testid="map-panel"
        role="application"
        aria-label="Mapa: flechas para moverlo, + y − para acercar y alejar, 0 para ver toda la línea"
        // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
        tabIndex={0}
        onKeyDown={onKeyDown}
      >
        <MapBackdrop view={view} frame={frame} project={model.project} detail={cameClose} />
        <MapDrawing
          line={line}
          direction={route.direction}
          model={model}
          view={view}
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

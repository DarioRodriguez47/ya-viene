import styles from "./RouteMap.module.css";

interface MapControlsProps {
  onZoomIn(): void;
  onZoomOut(): void;
  onShowLine(): void;
}

export function MapControls({ onZoomIn, onZoomOut, onShowLine }: MapControlsProps) {
  return (
    <div className={styles.controls}>
      <button type="button" aria-label="Acercar el mapa" onClick={onZoomIn}>
        +
      </button>
      <button type="button" aria-label="Alejar el mapa" onClick={onZoomOut}>
        −
      </button>
      <button type="button" onClick={onShowLine}>
        Ver toda la línea
      </button>
    </div>
  );
}

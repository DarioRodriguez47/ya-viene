import { FONT_SIZE, LINE_HEIGHT, type PlacedLabel } from "./placeLabels";
import styles from "./RouteMap.module.css";

/** A name drawn in pixels of the panel; the chosen stop's carries its yellow tag. */
export function RouteLabel({ label }: { readonly label: PlacedLabel }) {
  const { box, lines, x, firstY, anchor, chosen = false } = label;
  return (
    <g data-testid="map-label">
      {chosen && (
        <rect
          className={styles.tag}
          x={box.left}
          y={box.top}
          width={box.right - box.left}
          height={box.bottom - box.top}
          rx={5}
        />
      )}
      <text className={chosen ? styles.chosenLabel : styles.label} textAnchor={anchor} fontSize={FONT_SIZE}>
        {lines.map((line, index) => (
          <tspan key={line} x={x} y={firstY + index * LINE_HEIGHT} dominantBaseline="central">
            {line}
          </tspan>
        ))}
      </text>
    </g>
  );
}

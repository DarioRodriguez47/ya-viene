import type { Direction } from "@yaviene/client";

const SHAPE: Record<Direction, { readonly path: string; readonly textY: number }> = {
  northbound: { path: "M0-12 11-3V12H-11V-3Z", textY: 7 },
  southbound: { path: "M0 12 11 3V-12H-11V3Z", textY: 0 },
};

interface BusShapeProps {
  readonly code: string;
  readonly direction: Direction;
}

/** A bus seen from above, its point towards where it is going. Drawn around 0,0 of an SVG. */
export function BusShape({ code, direction }: BusShapeProps) {
  const { path, textY } = SHAPE[direction];
  return (
    <g data-heading={direction === "northbound" ? "up" : "down"}>
      <path d={path} fill="var(--tinta)" stroke="var(--blanco)" strokeWidth="2" />
      <text
        y={textY}
        fill="var(--blanco)"
        fontFamily="var(--font-title)"
        fontSize="10"
        fontWeight="800"
        textAnchor="middle"
      >
        {code}
      </text>
    </g>
  );
}

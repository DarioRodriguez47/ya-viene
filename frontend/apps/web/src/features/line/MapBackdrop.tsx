/**
 * The streets, on a drawing of their own. Painting them again on every frame of a movement is far
 * too slow, so meanwhile the picture already painted is moved and scaled as a whole, and it is
 * painted anew once the view rests or the picture stops covering the panel.
 */
import { useEffect, useState } from "react";
import type { Projection } from "./projection";
import styles from "./RouteMap.module.css";
import { StreetLayer } from "./Streets";
import { backdropShift, coversPanel, viewBox, type Frame, type View } from "./view";

const REST_MS = 180;

interface MapBackdropProps {
  readonly view: View;
  readonly frame: Frame;
  readonly project: Projection["project"];
  /** Draws the minor streets too. */
  readonly detail: boolean;
}

export function MapBackdrop({ view, frame, project, detail }: MapBackdropProps) {
  const [painted, setPainted] = useState({ view, panel: frame.panel });
  const shift = backdropShift(painted.view, view, frame);
  const stale = painted.panel !== frame.panel || !coversPanel(shift, frame);
  if (stale) setPainted({ view, panel: frame.panel });

  const { x, y, width } = view;
  useEffect(() => {
    const resting = setTimeout(
      () => setPainted({ view: { x, y, width }, panel: frame.panel }),
      REST_MS,
    );
    return () => clearTimeout(resting);
  }, [x, y, width, frame.panel]);

  // Twice the panel each way, so a drag has streets to bring in.
  const wide = { ...painted.view, width: painted.view.width * 2 };
  return (
    <svg
      className={styles.backdrop}
      viewBox={viewBox(wide, frame)}
      style={{ transform: `translate(${shift.x}px, ${shift.y}px) scale(${shift.scale})` }}
      aria-hidden="true"
    >
      <StreetLayer src="/map/streets.svg" project={project} />
      {detail && <StreetLayer src="/map/streets-detail.svg" name="streets-detail" project={project} />}
    </svg>
  );
}

import { useState } from "react";
import type { Projection } from "./projection";
import bounds from "./streetBounds.json";

interface StreetLayerProps {
  readonly src: string;
  readonly name?: string;
  readonly project: Projection["project"];
}

/** An image of the whole drawn area, placed by two of its corners: it shares the map's projection. */
export function StreetLayer({ src, name = "streets", project }: StreetLayerProps) {
  // A missing file answers with the app's page and status 200, so only the image itself can tell.
  const [failed, setFailed] = useState(false);
  if (failed) return null;
  const from = project(bounds.west, bounds.north);
  const to = project(bounds.east, bounds.south);
  return (
    <image
      href={src}
      data-testid={name}
      x={from.x}
      y={from.y}
      width={to.x - from.x}
      height={to.y - from.y}
      preserveAspectRatio="none"
      onError={() => setFailed(true)}
    />
  );
}

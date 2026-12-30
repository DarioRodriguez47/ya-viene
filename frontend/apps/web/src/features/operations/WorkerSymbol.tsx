const SHAPES = {
  circle: <circle cx="6" cy="6" r="5" fill="currentColor" />,
  square: <rect x="2" y="2" width="8" height="8" fill="none" stroke="currentColor" strokeWidth="2" />,
  triangle: <path d="M6 1 11.5 11H.5Z" fill="currentColor" />,
  diamond: <path d="M6 0 12 6 6 12 0 6Z" fill="currentColor" />,
};

const ORDER = ["circle", "square", "triangle", "diamond"] as const;

/** Workers in the order they were first seen. It lasts as long as the page is open. */
const seen: string[] = [];

/**
 * A worker keeps its symbol through takeovers. There are four: from the fifth worker on they repeat,
 * and the identifier written next to the symbol still tells them apart.
 */
export function WorkerSymbol({ worker }: { readonly worker: string }) {
  if (!seen.includes(worker)) seen.push(worker);
  const shape = ORDER[seen.indexOf(worker) % ORDER.length] ?? "circle";

  return (
    <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" data-symbol={shape}>
      {SHAPES[shape]}
    </svg>
  );
}

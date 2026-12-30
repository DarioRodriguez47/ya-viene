/** Decorative: the text next to it already says the direction. */
export function Arrow({ direction }: { readonly direction: "up" | "down" }) {
  return (
    <svg width="1em" height="1em" viewBox="0 0 16 16" fill="none" stroke="currentColor" aria-hidden="true">
      <path
        d="M8 14V3M3 7.5 8 2.5l5 5"
        strokeWidth="2.5"
        transform={direction === "down" ? "rotate(180 8 8)" : undefined}
      />
    </svg>
  );
}

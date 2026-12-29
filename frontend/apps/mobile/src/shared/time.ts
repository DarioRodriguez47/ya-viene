/** Ecuador stays at UTC-5 all year; computing it avoids relying on the Intl of each phone. */
const QUITO_OFFSET_MS = -5 * 3_600_000;

const two = (value: number) => String(value).padStart(2, "0");

export function formatClock(epochMs: number): string {
  const quito = new Date(epochMs + QUITO_OFFSET_MS);
  return `${two(quito.getUTCHours())}:${two(quito.getUTCMinutes())}`;
}

export function formatAge(ms: number): string {
  const seconds = Math.max(0, Math.floor(ms / 1000));
  if (seconds < 60) return `hace ${seconds} s`;
  if (seconds < 3_600) return `hace ${Math.floor(seconds / 60)} min`;
  if (seconds < 86_400) return `hace ${Math.floor(seconds / 3_600)} h`;
  return `hace ${Math.floor(seconds / 86_400)} d`;
}

import { formatAge, formatClock } from "./time";

it("writes Quito wall-clock time whatever the phone's zone is", () => {
  expect(formatClock(Date.parse("2026-12-29T03:07:00Z"))).toBe("22:07");
});

it.each([
  [5_000, "hace 5 s"],
  [180_000, "hace 3 min"],
  [7_200_000, "hace 2 h"],
  [200_000_000, "hace 2 d"],
])("writes an age of %i ms as %s", (ms, text) => {
  expect(formatAge(ms)).toBe(text);
});

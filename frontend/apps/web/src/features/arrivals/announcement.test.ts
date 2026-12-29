import { expect, it } from "vitest";
import { nextAnnouncement } from "./announcement";

const first = nextAnnouncement(null, { key: "a|coming", text: "4 a 6" }, 0);

it("stays quiet about small corrections for a minute", () => {
  expect(nextAnnouncement(first, { key: "a|coming", text: "3 a 5" }, 30_000)).toBe(first);
  expect(nextAnnouncement(first, { key: "a|coming", text: "3 a 5" }, 60_000).text).toBe("3 a 5");
  expect(nextAnnouncement(first, { key: "a|coming", text: "4 a 6" }, 90_000)).toBe(first);
});

it("speaks at once when there is real news", () => {
  expect(nextAnnouncement(first, { key: "a|arriving", text: "llegando" }, 1_000).text).toBe("llegando");
});

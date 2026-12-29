import { expect, test } from "@playwright/test";
import { capture, expectAccessible, expectNoSidewaysScroll } from "./support";

test.beforeEach(async ({ page }) => {
  await page.goto("/operacion");
  await expect(page.getByRole("heading", { name: "Dueño de cada partición" })).toBeVisible();
});

test("shows the health of the system and the measured accuracy", async ({ page }, info) => {
  await expect(page.getByRole("row", { name: /0 a 3 min/ })).toBeVisible();
  await expect(page.getByText(/^tracking-\d$/)).toHaveCount(8);
  await expectAccessible(page);
  await expectNoSidewaysScroll(page);
  await capture(page, info, "operations");
});

test("crashing a worker marks its partitions and times the recovery", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "The fake server allows one crash every 30 s");
  await page.getByRole("button", { name: "Tumbar un worker" }).click();
  await expect(page.getByText("Sin dueño")).toHaveCount(4);
  await expectAccessible(page);
  await capture(page, info, "crashed");
  await expect(page.getByText(/Recuperado en \d+(,\d)? s/)).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("Afectada", { exact: true })).toHaveCount(4);
  await capture(page, info, "recovered");
});

test("says how long to wait when the crash comes too soon", async ({ page }, info) => {
  await page.route("**/api/live/v1/operations/faults", (route) =>
    route.fulfill({
      status: 429,
      headers: { "content-type": "application/problem+json", "retry-after": "17" },
      body: JSON.stringify({ type: "about:blank", title: "Too soon", status: 429 }),
    }),
  );
  await page.getByRole("button", { name: "Tumbar un worker" }).click();
  await expect(page.getByText(/Espera 1[78] s/)).toBeVisible();
  await capture(page, info, "too-soon");
});

test("keeps the last data, marked as old, while the API is down", async ({ page }, info) => {
  await page.route("**/api/live/v1/operations/pipeline", (route) => route.abort());
  await expect(page.getByRole("alert")).toContainText("Ves datos antiguos");
  await expect(page.getByText(/^tracking-\d$/)).toHaveCount(8);
  await expectAccessible(page);
  await expectNoSidewaysScroll(page);
  await capture(page, info, "api-down");
});

test("explains an accuracy report without samples", async ({ page }, info) => {
  await page.route("**/api/arrivals/v1/accuracy", (route) =>
    route.fulfill({ json: { windowMinutes: 60, observedArrivals: 0, buckets: [] } }),
  );
  await page.reload();
  await expect(page.getByText(/hace falta ver buses llegar/)).toBeVisible();
  await capture(page, info, "no-samples");
});

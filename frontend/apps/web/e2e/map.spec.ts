import { expect, test, type Locator, type Page } from "@playwright/test";
import { capture } from "./support";

const streets = (page: Page) => page.getByTestId("streets");
const panel = (page: Page) => page.getByTestId("map-panel");

async function boxOf(locator: Locator) {
  const box = await locator.boundingBox();
  if (!box) throw new Error(`${locator} is not on screen`);
  return box;
}

/** How far the image sticks out on each side of the panel; a negative side would be bare. */
async function spare(page: Page) {
  const image = await boxOf(streets(page));
  const box = await boxOf(panel(page));
  return Math.min(
    box.x - image.x,
    box.y - image.y,
    image.x + image.width - (box.x + box.width),
    image.y + image.height - (box.y + box.height),
  );
}

for (const [lineId, code] of [
  ["trole-c1", "C1"],
  ["trole-c4", "C4"],
  ["ecovia-e1", "E1"],
]) {
  test(`the streets fill the panel of line ${code} at every width`, async ({ page }, info) => {
    await page.goto(`/linea/${lineId}`);
    await expect(streets(page)).toBeAttached();
    for (const width of [320, 390, 768, 1440]) {
      await page.setViewportSize({ width, height: 844 });
      await expect.poll(() => spare(page)).toBeGreaterThanOrEqual(0);
    }
    await capture(page, info, `map-${code}`);
  });
}

test("a background that does not load leaves the plain panel with the route", async ({ page }) => {
  // What the real server answers for a missing file: the app's own page, with status 200.
  await page.route("**/map/*.svg", (route) =>
    route.fulfill({ status: 200, contentType: "text/html", body: "<!doctype html><title>Ya viene</title>" }),
  );
  await page.goto("/linea/trole-c1");

  await expect(page.getByRole("img", { name: /Trazado real/ }).locator("polyline")).toBeAttached();
  await expect(streets(page)).toHaveCount(0);
});

import { expect, test, type Locator, type Page } from "@playwright/test";
import {
  capture,
  expectAccessible,
  expectEveryActionReachable,
  expectNoSidewaysScroll,
  SHARED_LINK,
} from "./support";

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

const drawing = (page: Page) => page.getByRole("img", { name: /Trazado real/ });
const viewBox = async (page: Page) => String(await drawing(page).getAttribute("viewBox"));
const scrolled = (page: Page) => page.evaluate(() => window.scrollY);

/** Opens the line with the map in the middle of the window, and returns the middle of the map. */
async function middleOfMap(page: Page) {
  await page.goto("/linea/trole-c1");
  await expect(streets(page)).toBeAttached();
  await panel(page).evaluate((element) => element.scrollIntoView({ block: "center" }));
  const box = await boxOf(panel(page));
  return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
}

test("the wheel zooms the map, and scrolls the page once the whole line is shown", async ({
  page,
  isMobile,
}) => {
  test.skip(isMobile, "a phone has no wheel");
  await page.setViewportSize({ width: 800, height: 600 });
  const { x, y } = await middleOfMap(page);
  // Room left below, so that the page has somewhere to go.
  await page.evaluate(() => window.scrollBy(0, -100));
  const opened = await viewBox(page);
  const top = await scrolled(page);
  await page.mouse.move(x, y + 100);

  await page.mouse.wheel(0, 120);
  await expect.poll(() => scrolled(page)).toBeGreaterThan(top);
  expect(await viewBox(page)).toBe(opened);

  await panel(page).evaluate((element) => element.scrollIntoView({ block: "center" }));
  const centred = await scrolled(page);
  const box = await boxOf(panel(page));
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.wheel(0, -120);
  await expect.poll(() => viewBox(page)).not.toBe(opened);
  expect(await scrolled(page)).toBe(centred);

  const near = await viewBox(page);
  await page.keyboard.down("Control");
  await page.mouse.wheel(0, -120);
  await page.keyboard.up("Control");
  await expect.poll(() => viewBox(page)).not.toBe(near);
});

/** Real touches, as many as the points given, moved together from one place to another. */
async function touchScreen(page: Page) {
  const cdp = await page.context().newCDPSession(page);
  return async (from: { x: number; y: number }[], to: { x: number; y: number }[]) => {
    const at = (share: number) =>
      from.map((start, id) => ({
        id,
        x: start.x + ((to[id]?.x ?? start.x) - start.x) * share,
        y: start.y + ((to[id]?.y ?? start.y) - start.y) * share,
      }));
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: at(0) });
    for (let step = 1; step <= 8; step += 1) {
      await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: at(step / 8) });
      await page.waitForTimeout(30);
    }
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  };
}

test("one finger scrolls the page on the whole line, and moves the map up close", async ({
  page,
  isMobile,
}) => {
  test.skip(!isMobile, "touch only");
  const fingers = await touchScreen(page);
  const { x, y } = await middleOfMap(page);
  const window = page.viewportSize();
  expect((await boxOf(panel(page))).height).toBeLessThanOrEqual((window?.height ?? 0) * 0.7);

  const opened = await viewBox(page);
  const top = await scrolled(page);
  // The map is last on a phone, so the page can only be taken back up.
  await fingers([{ x, y }], [{ x, y: y + 120 }]);
  await expect.poll(() => scrolled(page)).toBeLessThan(top);
  expect(await viewBox(page)).toBe(opened);

  await panel(page).evaluate((element) => element.scrollIntoView({ block: "center" }));
  const apart = (half: number) => [
    { x, y: y - half },
    { x, y: y + half },
  ];
  await fingers(apart(40), apart(150));
  await expect.poll(() => viewBox(page)).not.toBe(opened);

  const near = await viewBox(page);
  const before = await scrolled(page);
  await fingers([{ x, y }], [{ x, y: y + 120 }]);
  await expect.poll(() => viewBox(page)).not.toBe(near);
  expect(await scrolled(page)).toBe(before);
});

test("the map is dragged with the mouse, and its buttons are large enough", async ({ page, isMobile }) => {
  const { x, y } = await middleOfMap(page);
  for (const name of ["Acercar el mapa", "Alejar el mapa", "Ver toda la línea"]) {
    const box = await boxOf(page.getByRole("button", { name }));
    expect(Math.min(box.width, box.height)).toBeGreaterThanOrEqual(44);
  }
  test.skip(isMobile, "a phone has no mouse");

  const opened = await viewBox(page);
  await page.getByRole("button", { name: "Acercar el mapa" }).click();
  await expect.poll(() => viewBox(page)).not.toBe(opened);
  await page.waitForTimeout(500);
  const near = await viewBox(page);
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 60, y + 40, { steps: 4 });
  await page.mouse.up();
  await expect.poll(() => viewBox(page)).not.toBe(near);
  await expect.poll(() => spare(page)).toBeGreaterThanOrEqual(0);
  await expectAccessible(page);
});

for (const width of [320, 390, 768, 1440]) {
  test(`up close on the chosen stop, the map works ${width} px wide`, async ({ page, isMobile }, info) => {
    test.skip(isMobile, "The sizes are set by the test");
    await page.setViewportSize({ width, height: 844 });
    await page.goto(SHARED_LINK);
    await expect(streets(page)).toBeAttached();
    const whole = await viewBox(page);
    // Opening shows the whole line; only another choice brings the map close.
    await page.getByRole("combobox", { name: "Tu parada" }).selectOption({ label: "La Alameda" });
    await expect(page.getByTestId("streets-detail")).toBeAttached();
    await expect.poll(() => viewBox(page)).not.toBe(whole);
    // The glide is over once two readings agree.
    await expect
      .poll(async () => {
        const before = await viewBox(page);
        await page.waitForTimeout(150);
        return (await viewBox(page)) === before;
      })
      .toBe(true);

    await panel(page).scrollIntoViewIfNeeded();
    const label = page.getByTestId("map-label").filter({ hasText: "La Alameda" });
    const [name, box] = [await boxOf(label), await boxOf(panel(page))];
    expect(name.x).toBeGreaterThanOrEqual(box.x);
    expect(name.y).toBeGreaterThanOrEqual(box.y);
    expect(name.x + name.width).toBeLessThanOrEqual(box.x + box.width);
    expect(name.y + name.height).toBeLessThanOrEqual(box.y + box.height);
    await panel(page).locator("..").screenshot({ path: info.outputPath(`close-${width}.png`) });

    for (const control of ["Acercar el mapa", "Alejar el mapa", "Ver toda la línea"]) {
      const button = await boxOf(page.getByRole("button", { name: control }));
      expect(Math.min(button.width, button.height)).toBeGreaterThanOrEqual(44);
    }
    await expectNoSidewaysScroll(page);
    await expectAccessible(page, "any");
    await expectEveryActionReachable(page);

    if (width === 390) {
      // Up close the map takes the wheel and the finger, so there must be page left around it.
      expect(box.height).toBeLessThanOrEqual(844 * 0.7);
      await panel(page).evaluate((element) => element.scrollIntoView({ block: "end" }));
      const top = await scrolled(page);
      await page.mouse.move(width / 2, (await boxOf(panel(page))).y / 2);
      await page.mouse.wheel(0, -300);
      await expect.poll(() => scrolled(page)).toBeLessThan(top);
    }
  });
}

import { expect, test, type Page } from "@playwright/test";
import {
  arrivalsList,
  capture,
  expectAccessible,
  expectEveryActionReachable,
  expectNoCutText,
  expectNoSidewaysScroll,
  SHARED_LINK,
} from "./support";

// Every screen is set here, so one browser is enough.
test.skip(({ isMobile }) => isMobile, "The sizes are set by the test");

const LINE_WITH_STOP = {
  name: "stop",
  path: SHARED_LINK,
  ready: (page: Page) => arrivalsList(page),
};

const PAGES = [
  {
    name: "no-stop",
    path: "/",
    ready: (page: Page) => page.getByRole("list", { name: "Dónde está cada bus" }),
  },
  LINE_WITH_STOP,
  {
    name: "operations",
    path: "/operacion",
    ready: (page: Page) => page.getByRole("row", { name: /0 a 3 min/ }),
  },
];

const SCREENS = [
  { width: 320, height: 700, text: 100 },
  { width: 390, height: 844, text: 100 },
  { width: 768, height: 1024, text: 100 },
  { width: 1440, height: 1024, text: 100 },
  { width: 320, height: 700, text: 200 },
  { width: 1440, height: 1024, text: 200 },
];

async function open(page: Page, { path, ready }: (typeof PAGES)[number], text: number) {
  await page.goto(path);
  await expect(ready(page)).toBeVisible();
  await page.evaluate((size) => {
    document.documentElement.style.fontSize = `${size}%`;
    return document.fonts.ready;
  }, text);
}

for (const { width, height, text } of SCREENS) {
  for (const screen of PAGES) {
    test(`${screen.name} works ${width} px wide with text at ${text} %`, async ({ page }, info) => {
      await page.setViewportSize({ width, height });
      await open(page, screen, text);
      await capture(page, info, `${screen.name}-${width}-${text}`);
      await expectNoSidewaysScroll(page);
      await expectNoCutText(page);
      await expectAccessible(page, "any");
      await expectEveryActionReachable(page);
    });
  }
}

const next = (page: Page) => arrivalsList(page).getByRole("listitem").first();

for (const { width, height, text } of SCREENS) {
  test(`the longest ranges fit ${width} px wide with text at ${text} %`, async ({ page }, info) => {
    await page.setViewportSize({ width, height });
    await open(page, LINE_WITH_STOP, text);
    for (const range of ["12 a 17 min", "menos de 1 min"]) {
      // The live data rarely gives the longest texts, so they are written in place.
      await next(page).evaluate((item, value) => {
        item.querySelector("[data-label] + span")?.replaceChildren(value);
      }, range);
      await expect(next(page)).toContainText(range);
      await capture(page, info, `${range}-${width}-${text}`);
      await expectNoSidewaysScroll(page);
      await expectNoCutText(page);
    }
  });
}

test("on a phone the next arrival stays in sight and covers no focused stop", async ({ page }, info) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page, LINE_WITH_STOP, 100);
  await expect(next(page)).toBeInViewport({ ratio: 0.99 });

  const stops = page.getByRole("group", { name: /Paradas/ }).getByRole("radio");
  await stops.last().focus();
  await expect(next(page)).toBeInViewport({ ratio: 0.99 });
  await expect.poll(async () => (await next(page).boundingBox())?.y).toBe(0);
  await page.screenshot({ path: info.outputPath("pinned.png") });

  // Going back up, each stop must land below the pinned block.
  for (const index of [12, 5, 0]) {
    await stops.nth(index).focus();
    const block = await next(page).boundingBox();
    const row = await stops.nth(index).locator("..").boundingBox();
    expect(row?.y).toBeGreaterThanOrEqual((block?.y ?? NaN) + (block?.height ?? NaN) - 1);
  }

  // Over a third of the window it lets go.
  await page.setViewportSize({ width: 390, height: 600 });
  await page.evaluate(() => (document.documentElement.style.fontSize = "200%"));
  await expect(next(page)).not.toHaveCSS("position", "sticky");
});

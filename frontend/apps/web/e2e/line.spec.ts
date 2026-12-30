import { expect, test, type Locator, type Page } from "@playwright/test";
import {
  arrivalsList,
  capture,
  expectAccessible,
  expectNoSidewaysScroll,
  RANGE,
  SHARED_LINK,
} from "./support";

test("a shared link opens with the same selection and its arrivals", async ({ page }, info) => {
  await page.goto(SHARED_LINK);
  await expect(page.getByRole("radio", { name: "sur", exact: true })).toBeChecked();
  await expect(page.getByRole("radio", { name: "Mariana de Jesús" })).toBeChecked();
  await expect(arrivalsList(page).getByRole("listitem").first()).toHaveText(RANGE);
  await expect(page.getByText(/Buses simulados.*OpenStreetMap/)).toBeVisible();
  await expectAccessible(page);
  await expectNoSidewaysScroll(page);
  await capture(page, info, "line");
});

async function tabTo(page: Page, target: Locator) {
  for (let presses = 0; presses < 20; presses += 1) {
    await page.keyboard.press("Tab");
    if (await target.evaluate((element) => element === document.activeElement)) return;
  }
  throw new Error(`Tab never reached ${target}`);
}

test("line, direction and stop can be chosen with the keyboard only", async ({ page }, info) => {
  await page.goto("/");
  const picker = page.getByRole("combobox", { name: "Tu parada" });
  await expect(picker).toBeVisible();

  const line = page.getByRole("link", { name: /^E1/ });
  await tabTo(page, line);
  await expect(line).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/linea\/ecovia-e1/);
  // The URL changes before the new line renders; keys sent in between would act on the old one.
  await expect(page.getByRole("heading", { name: /^Línea E1/ })).toBeAttached();
  await expect(picker).toBeVisible();

  await tabTo(page, page.getByRole("radio", { name: "norte", exact: true }));
  await page.keyboard.press("ArrowRight");
  await expect(page).toHaveURL(/sentido=sur/);

  await tabTo(page, picker);
  await expect(picker).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("ArrowDown");
  await expect(page).toHaveURL(/parada=ecovia-e1%3Asouthbound%3A/);
  await capture(page, info, "keyboard");
});

test("nothing moves when the visitor prefers reduced motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(SHARED_LINK);
  const bus = page.getByTestId("thread-bus").first();
  await expect(bus).toBeAttached();
  await expect(bus.locator("..")).toHaveCSS("transition-property", "none");
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
});

test("the overview of the buses stays short and reachable on a narrow screen", async ({ page }, info) => {
  await page.setViewportSize({ width: 320, height: 700 });
  await page.goto("/");
  const buses = page.getByRole("list", { name: "Dónde está cada bus" });
  await expect(buses.getByRole("listitem").first()).toBeVisible();
  expect((await buses.boundingBox())?.height).toBeLessThanOrEqual(350);
  await tabTo(page, buses);
  await expectAccessible(page);
  await expectNoSidewaysScroll(page);
  await capture(page, info, "overview");
});

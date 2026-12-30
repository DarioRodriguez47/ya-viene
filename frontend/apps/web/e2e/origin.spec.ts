import { expect, test } from "@playwright/test";
import { arrivalsList, SHARED_LINK } from "./support";

test("every request of a page load goes to its own origin", async ({ page, baseURL }) => {
  const hosts = new Set<string>();
  const record = (url: string) => hosts.add(new URL(url).host);
  page.on("request", (request) => record(request.url()));
  page.on("websocket", (socket) => record(socket.url()));

  await page.goto(SHARED_LINK);
  await expect(arrivalsList(page).getByRole("listitem").first()).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await page.goto("/operacion");
  await expect(page.getByRole("row", { name: /0 a 3 min/ })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);

  expect([...hosts]).toEqual([new URL(String(baseURL)).host]);
});

test("the icon is served by the site itself", async ({ page }) => {
  await page.goto("/");
  const href = await page.locator('link[rel="icon"]').getAttribute("href");
  const icon = await page.request.get(String(href));
  expect(icon.headers()["content-type"]).toContain("image/svg+xml");
});

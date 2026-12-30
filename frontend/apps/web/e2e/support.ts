import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, type TestInfo } from "@playwright/test";

export const SHARED_LINK = "/linea/trole-c1?sentido=sur&parada=trole-c1%3Asouthbound%3Amariana-de-jesus";
export const RANGE = /^(\d+ a \d+ min|menos de \d+ min|Llegando)$/;

export const arrivalsList = (page: Page) => page.getByRole("list", { name: /Próximos buses/ });

export async function expectAccessible(page: Page, level: "grave" | "any" = "grave") {
  const { violations } = await new AxeBuilder({ page }).analyze();
  const grave = violations
    .filter(({ impact }) => level === "any" || impact === "serious" || impact === "critical")
    .map(({ id, nodes }) => ({
      id,
      // The hidden heading of the line page stands outside its landmarks: it belongs to LinePage.
      targets: nodes.map((node) => node.target.join(" ")).filter((to) => id !== "region" || to !== "h1"),
    }))
    .filter(({ targets }) => targets.length > 0);
  expect(grave).toEqual([]);
}

export async function expectNoSidewaysScroll(page: Page) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
}

/** Text that runs off the window or out of a box that hides what overflows it. */
export async function expectNoCutText(page: Page) {
  const cut = await page.evaluate(() => {
    const found: string[] = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const text = node.textContent?.trim();
      const parent = node.parentElement;
      if (!text || !parent || parent.closest(".sr-only, option, thead")) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      for (const rect of range.getClientRects()) {
        let [left, right] = [0, document.documentElement.clientWidth];
        for (let box: Element | null = parent; box && box !== document.body; box = box.parentElement) {
          const { overflowX, overflowY } = getComputedStyle(box);
          const bounds = box.getBoundingClientRect();
          if (overflowX !== "visible") {
            [left, right] = [Math.max(left, bounds.left), Math.min(right, bounds.right)];
          }
          // A box that hides instead of scrolling must be as tall as its text.
          if (overflowY === "hidden" && box.scrollHeight > box.clientHeight + 1) found.push(text);
        }
        if (rect.left < left - 1 || rect.right > right + 1) found.push(text);
      }
    }
    return [...new Set(found)];
  });
  expect(cut).toEqual([]);
}

/** Each control, scrolled to, is inside the window and nothing lies on top of it. */
export async function expectEveryActionReachable(page: Page) {
  const hidden = await page.evaluate(() => {
    const controls = document.querySelectorAll("a[href], button, select, input, [tabindex='0']");
    return [...controls].flatMap((control) => {
      // A radio is drawn by its label.
      const target = (control.matches("[type=radio]") && control.closest("label")) || control;
      target.scrollIntoView({ block: "center", inline: "nearest" });
      const { left, right, top, width, height } = target.getBoundingClientRect();
      const hit = document.elementFromPoint(left + width / 2, top + height / 2);
      const inside = left >= -1 && right <= document.documentElement.clientWidth + 1;
      return inside && target.contains(hit) ? [] : [target.textContent?.trim() || target.outerHTML];
    });
  });
  expect(hidden).toEqual([]);
}

export async function capture(page: Page, info: TestInfo, name: string) {
  await page.screenshot({ path: info.outputPath(`${name}.png`), fullPage: true });
}

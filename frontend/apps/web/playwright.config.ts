import { defineConfig, devices } from "@playwright/test";

// Ports of their own, so a running dev server is never tested by mistake.
const FAKE_PORT = 4793;
const WEB_PORT = 4180;

export default defineConfig({
  testDir: "e2e",
  // One fake server is shared, and it allows one crash every 30 s.
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  reporter: "list",
  use: { baseURL: `http://localhost:${WEB_PORT}`, locale: "es-EC", trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1366, height: 800 } } },
    { name: "mobile", use: { ...devices["Pixel 7"] } },
  ],
  webServer: [
    {
      command: "pnpm fake",
      env: { FAKE_PORT: String(FAKE_PORT) },
      url: `http://localhost:${FAKE_PORT}/api/network/v1/lines`,
      reuseExistingServer: false,
    },
    {
      command: `pnpm build && pnpm preview --port ${WEB_PORT} --strictPort`,
      env: { API_TARGET: `http://localhost:${FAKE_PORT}` },
      url: `http://localhost:${WEB_PORT}`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});

import { defineConfig, devices } from "@playwright/test";

// Smoke tests run against a backend in demo mode (APP_MODE=demo) on :8000.
// Set PW_CHANNEL=msedge or chrome to use an installed browser instead of
// downloading Playwright's Chromium. In CI the production build is tested
// (`pnpm build` must run first) because on-demand dev compilation is slow.
export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  expect: { timeout: 15_000 },
  retries: process.env.CI ? 1 : 0,
  use: {
    baseURL: "http://localhost:3000",
    channel: process.env.PW_CHANNEL || undefined,
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: process.env.CI ? "pnpm start" : "pnpm dev",
    url: "http://localhost:3000",
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
  },
});

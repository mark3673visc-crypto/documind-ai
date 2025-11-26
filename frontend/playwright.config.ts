import { defineConfig, devices } from "@playwright/test";

// Smoke tests run against a backend in demo mode (APP_MODE=demo) on :8000.
// Set PW_CHANNEL=msedge or chrome to use an installed browser instead of
// downloading Playwright's Chromium.
export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  retries: process.env.CI ? 1 : 0,
  use: {
    baseURL: "http://localhost:3000",
    channel: process.env.PW_CHANNEL || undefined,
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "pnpm dev",
    url: "http://localhost:3000",
    reuseExistingServer: true,
    timeout: 180_000,
  },
});

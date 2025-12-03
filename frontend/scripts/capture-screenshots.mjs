// Captures README screenshots from a running demo (frontend :3000, backend APP_MODE=demo).
// Usage: PW_CHANNEL=msedge node scripts/capture-screenshots.mjs
import { chromium } from "@playwright/test";

const OUT = "../screenshots";
const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || undefined });

for (const theme of ["dark", "light"]) {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 1,
    colorScheme: theme,
  });
  await context.addInitScript((t) => localStorage.setItem("theme", t), theme);
  const page = await context.newPage();
  await page.goto("http://localhost:3000");
  await page.getByRole("status", { name: "Current page" }).waitFor();
  await page.getByText("Page 1 of 5", { exact: true }).first().waitFor();

  await page.getByRole("button", { name: "What is the termination notice period?" }).click();
  await page.getByRole("button", { name: "Go to page 4" }).first().waitFor();
  await page.getByRole("button", { name: "Go to page 4" }).first().click();
  await page.getByRole("button", { name: "Show evidence" }).click();
  await page.waitForTimeout(800);
  await page.screenshot({ path: `${OUT}/workspace-${theme}.png` });

  if (theme === "dark") {
    await page.getByRole("tab", { name: "Summary" }).click();
    await page.getByRole("button", { name: "Concise" }).click();
    await page.getByText(/precomputed demo summary/).waitFor();
    await page.screenshot({ path: `${OUT}/summary-dark.png` });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByRole("button", { name: "Assistant" }).click();
    await page.getByRole("tab", { name: "Ask" }).click();
    await page.waitForTimeout(500);
    await page.screenshot({ path: `${OUT}/mobile-dark.png` });
  }
  await context.close();
}

await browser.close();
console.log("Screenshots written to", OUT);

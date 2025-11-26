import { expect, test } from "@playwright/test";

test("demo sample: ask a question and navigate to the cited page", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByText("Demo mode", { exact: true })).toBeVisible();
  await expect(page.getByRole("status", { name: "Current page" })).toHaveText("Page 1 of 5", {
    timeout: 30_000,
  });

  await page.getByRole("button", { name: "What is the termination notice period?" }).click();
  const assistant = page.getByRole("complementary", { name: "AI assistant" });
  await expect(assistant.getByText(/30 days of written notice/)).toBeVisible();

  await page.getByRole("button", { name: "Go to page 4" }).first().click();
  await expect(page.getByRole("status", { name: "Current page" })).toHaveText("Page 4 of 5");

  await page.getByRole("button", { name: "Show evidence" }).click();
  await expect(assistant.getByText(/8.1 After the probation period/)).toBeVisible();

  await page.getByLabel("Ask about this document").fill("What is the capital of France?");
  await page.getByRole("button", { name: "Send question" }).click();
  await expect(page.getByText("Not enough evidence")).toBeVisible();

  await page.getByRole("tab", { name: "Summary" }).click();
  await page.getByRole("button", { name: "Concise" }).click();
  await expect(page.getByText(/precomputed demo summary/)).toBeVisible();
});

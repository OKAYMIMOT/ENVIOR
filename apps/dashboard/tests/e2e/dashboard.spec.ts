import { expect, test } from "@playwright/test";

test("dashboard opens the project registry", async ({ page }) => {
  await page.route("**/api/v1/**", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: "[]",
    }),
  );

  await page.goto("/");
  await expect(page).toHaveTitle("Overview — Universal POC Lab");
  await expect(page.getByText("POC LAB", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: /Projects/ }).click();
  await expect(page).toHaveTitle("Projects — Universal POC Lab");
  await expect(
    page.getByRole("heading", { name: "Projects — Workload Registry" }),
  ).toBeVisible();
  await page.screenshot({
    path: "test-results/dashboard-projects.png",
    fullPage: true,
  });
});

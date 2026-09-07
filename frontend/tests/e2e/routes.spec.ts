import { expect, test } from "@playwright/test";

test.describe("Alpha route smoke", () => {
  test("Today exposes the chronicle entry point", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("Today's chronicle")).toBeVisible();
    await expect(page.getByRole("link", { name: /Read chronicle/i })).toBeVisible();
  });

  test("Daily Decisions exposes supported and review-only actions", async ({ page }) => {
    await page.goto("/decisions");
    await expect(page.getByRole("heading", { name: "Daily Decisions" })).toBeVisible();
    await expect(page.getByText("Fund Sword Hall")).toBeVisible();
    await expect(page.getByText("Action contract pending").first()).toBeVisible();
  });

  test("protected route redirects without a session", async ({ page }) => {
    await page.goto("/notifications");
    await expect(page).toHaveURL(/\/login\?next=%2Fnotifications/);
  });
});

test.describe("Alpha accessibility contract", () => {
  test("login has labelled controls and a primary action", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByLabel("Email")).toBeVisible();
    await expect(page.getByLabel("Password")).toBeVisible();
    await expect(page.getByRole("button", { name: "Continue" })).toBeVisible();
  });
});
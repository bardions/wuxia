import { expect, test } from "@playwright/test";

test.describe("Alpha route smoke", () => {
  test("Today exposes the chronicle entry point", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("Arrival Letter")).toBeVisible();
    await expect(page.getByRole("button", { name: "Enter Today" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "What happened today?" })).toBeVisible();
    await expect(page.getByText("Your first mission")).toBeVisible();
    await expect(page.getByText("How will you meet them?")).toBeVisible();
    await expect(page.getByRole("button", { name: /Stay with them/ })).toBeVisible();
    await expect(page.getByRole("button", { name: /Ask what they saw/ })).toBeVisible();
    await expect(page.getByRole("button", { name: /Invite them to speak/ })).toBeVisible();
    await expect(page.getByText(/People in today.s account|Founding Circle/)).toBeVisible();
    await expect(page.getByText("You will see:")).toBeVisible();
    await expect(page.getByText("First day", { exact: true })).toBeVisible();
    await expect(page.getByText("Momentum", { exact: true })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "People" }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: /Diplomacy/i })).toHaveCount(0);
    await expect(page.getByRole("link", { name: /Operations/i })).toHaveCount(0);
    await expect(page.getByRole("link", { name: /Story Threads/i })).toHaveCount(0);
    await expect(page.getByText("Emerging Sect DNA")).toHaveCount(0);
    await expect(page.getByText("Daily Decisions")).toHaveCount(0);
  });

  test("Day 1 deep links remain brief until their chapter arrives", async ({ page }) => {
    await page.goto("/decisions");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toBeVisible();
    await expect(page.getByText("Fund Sword Hall")).toHaveCount(0);

    await page.goto("/sect/evolution");
    await expect(page).toHaveURL(/\/login\?next=%2Fsect%2Fevolution|\/sect\/evolution/);

    await page.goto("/diplomacy");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toBeVisible();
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
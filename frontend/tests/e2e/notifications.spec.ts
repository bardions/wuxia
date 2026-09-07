import { expect, test } from "@playwright/test";

test("notifications route is protected and reachable after authentication boundary", async ({ page }) => {
  await page.goto("/notifications");
  await expect(page).toHaveURL(/\/login\?next=%2Fnotifications/);
});
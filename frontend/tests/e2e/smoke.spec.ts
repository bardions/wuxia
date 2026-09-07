import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const localOrigins = ["http://127.0.0.1:3000", "http://localhost:3000"];

test("login route loads", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByRole("button", { name: "Continue" })).toBeVisible();
});

test("login route has no critical accessibility violations", async ({ page }) => {
  await page.goto("/login");
  const accessibilityScanResults = await new AxeBuilder({ page }).analyze();

  const critical = accessibilityScanResults.violations.filter(
    (violation) => violation.impact === "critical"
  );
  expect(critical, JSON.stringify(critical, null, 2)).toEqual([]);
});

test("daily decisions reuses idempotency key on retry and sends CSRF header", async ({
  page,
  context,
}) => {
  await context.addCookies(
    localOrigins.flatMap((url) => [
      {
        name: "wuxia_access_token",
        value: "access-token",
        url,
      },
      {
        name: "wuxia_csrf_token",
        value: "csrf-test-token",
        url,
      },
    ])
  );

  await page.route("**/api/backend/api/v1/player", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: "player-1",
        username: "keeper",
        email: "keeper@example.com",
        sects: [
          {
            id: "sect-1",
            name: "Iron Fist Sect",
            tier: "mortal",
            momentum_current: 80,
            momentum_cap: 100,
          },
        ],
      }),
    });
  });

  await page.route("**/api/backend/api/v1/events**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/notifications**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/sects/*/evolution", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        sect_id: "sect-1",
        mastery_states: [],
        identity_summary: {
          dominant_masteries: [],
          stage: "unknown",
          tradition_score: 0,
          support_masteries: [],
          tradition_scores: {},
          mastery_focus_tier: "individual",
        },
        identity_trend: {
          direction: "stable",
          headline: "",
          source: "summary",
          stage: "unknown",
          latest_event_at: null,
        },
        recent_discoveries: [],
        recent_identity_events: [],
      }),
    });
  });

  const idempotencyKeys: string[] = [];
  const csrfHeaders: string[] = [];
  let actionAttempts = 0;

  await page.route("**/api/backend/api/v1/sect-actions", async (route) => {
    const headers = route.request().headers();
    idempotencyKeys.push(headers["idempotency-key"] || "");
    csrfHeaders.push(headers["x-csrf-token"] || "");
    actionAttempts += 1;

    if (actionAttempts === 1) {
      await route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ error: { code: "API_500" } }),
      });
      return;
    }

    await route.fulfill({
      status: 201,
      contentType: "application/json",
      body: JSON.stringify({
        sect_id: "sect-1",
        player_id: "player-1",
        action: "train_disciple",
        cost: 10,
        momentum_before: 80,
        momentum_after: 70,
        qi_current: 0,
        momentum_current: 70,
        occurred_at: "2026-09-07T00:00:00Z",
      }),
    });
  });

  await page.goto("/decisions");
  await expect(page.getByRole("button", { name: "Fund Sword Hall" })).toBeVisible();
  await page.getByRole("button", { name: "Fund Sword Hall" }).click();
  await page.getByRole("button", { name: "Confirm decision" }).click();

  await expect(
    page.getByText("The decision was not committed. No Momentum was spent.")
  ).toBeVisible();

  await page.getByRole("button", { name: "Confirm decision" }).click();
  await expect(page.getByText("Decision recorded.")).toBeVisible();

  expect(actionAttempts).toBe(2);
  expect(idempotencyKeys[0]).not.toEqual("");
  expect(idempotencyKeys[1]).toEqual(idempotencyKeys[0]);
  expect(csrfHeaders[0]).toEqual("csrf-test-token");
  expect(csrfHeaders[1]).toEqual("csrf-test-token");
});

test("logout mutation route rejects missing CSRF and accepts matching token", async ({
  page,
  context,
}) => {
  await context.addCookies(
    localOrigins.flatMap((url) => [
      {
        name: "wuxia_access_token",
        value: "access-token",
        url,
      },
      {
        name: "wuxia_csrf_token",
        value: "csrf-logout-token",
        url,
      },
    ])
  );

  await page.goto("/settings");
  const missingCsrfStatus = await page.evaluate(async () => {
    const response = await fetch("/api/auth/logout", {
      method: "POST",
      credentials: "include",
      referrer: `${window.location.origin}/settings`,
    });
    return response.status;
  });
  expect(missingCsrfStatus).toBe(403);

  const validCsrfStatus = await page.evaluate(async () => {
    const csrfToken = document.cookie
      .split("; ")
      .find((entry) => entry.startsWith("wuxia_csrf_token="))
      ?.split("=")[1];

    const response = await fetch("/api/auth/logout", {
      method: "POST",
      credentials: "include",
      referrer: `${window.location.origin}/settings`,
      headers: csrfToken ? { "x-csrf-token": decodeURIComponent(csrfToken) } : {},
    });
    return response.status;
  });
  expect(validCsrfStatus).toBe(204);
});

import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import type { Locator } from "@playwright/test";
import {
  ResearchTimingEffectSchema,
  SectActionLifecycleSchema,
  SectActionResultSchema,
} from "../../lib/api-schemas";

const researchTiming = {
  ruleset_version: "wisdom_research_duration_v1",
  effect_enabled: true,
  effect_applied: true,
  researcher_id: "11111111-1111-4111-8111-111111111111",
  wisdom_snapshot: 60,
  wisdom_state: "recorded",
  base_duration_seconds: 14400,
  effective_duration_seconds: 13968,
  saved_duration_seconds: 432,
  reduction_basis_points: 300,
};

test("research timing contract rejects inconsistent snapshots and benefits", () => {
  expect(ResearchTimingEffectSchema.safeParse(researchTiming).success).toBe(true);
  for (const change of [
    { saved_duration_seconds: 433 },
    { wisdom_snapshot: null },
    { effect_enabled: false },
    { effect_applied: false },
    { researcher_id: null },
    { wisdom_snapshot: true },
    { unknown_field: 1 },
  ]) {
    expect(ResearchTimingEffectSchema.safeParse({ ...researchTiming, ...change }).success).toBe(false);
  }
  expect(ResearchTimingEffectSchema.safeParse({
    ...researchTiming, effect_enabled: false, effect_applied: false,
    effective_duration_seconds: 14400, saved_duration_seconds: 0, reduction_basis_points: 0,
  }).success).toBe(true);
  const result = {
    sect_id: "sect-1", player_id: "player-1", action: "research",
    acting_agent_id: researchTiming.researcher_id,
    cost: 20, momentum_before: 80, momentum_after: 60, qi_current: 0, momentum_current: 60,
    occurred_at: "2026-12-21T00:00:00Z", research_timing_effect: researchTiming,
  };
  expect(SectActionResultSchema.safeParse(result).success).toBe(true);
  expect(SectActionResultSchema.safeParse({ ...result, action: "train_disciple" }).success).toBe(false);
  expect(SectActionResultSchema.safeParse({ ...result, acting_agent_id: null }).success).toBe(false);
  const lifecycle = {
    id: "33333333-3333-4333-8333-333333333333",
    sect_id: "sect-1",
    action: "research",
    status: "committed",
    timing_era: "developing_sect",
    submitted_at: "2026-09-07T00:00:00Z",
    expected_return_at: "2026-09-07T03:52:48Z",
    completed_at: null,
    acting_agent_id: researchTiming.researcher_id,
    research_timing_effect: researchTiming,
  };
  expect(SectActionLifecycleSchema.safeParse(lifecycle).success).toBe(true);
  expect(SectActionLifecycleSchema.safeParse({ ...lifecycle, action: "training" }).success).toBe(false);
  expect(SectActionLifecycleSchema.safeParse({ ...lifecycle, acting_agent_id: null }).success).toBe(false);
  expect(SectActionLifecycleSchema.safeParse({ ...lifecycle, expected_return_at: "2026-09-07T04:00:00Z" }).success).toBe(false);
});

const localOrigins = [
  `http://localhost:${process.env.PLAYWRIGHT_PORT ?? "3000"}`,
  "http://127.0.0.1:3000",
  "http://localhost:3000",
  "http://127.0.0.1:13000",
  "http://localhost:13000",
];

async function expectMinimumTarget(locator: Locator) {
  await expect(locator).toBeVisible();
  const box = await locator.boundingBox();
  expect(box).not.toBeNull();
  if (box) {
    const label = (await locator.getAttribute("aria-label")) || (await locator.innerText()).trim();
    expect(box.width, `${label} width`).toBeGreaterThanOrEqual(44);
    expect(box.height, `${label} height`).toBeGreaterThanOrEqual(44);
  }
}

test("login route loads", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByRole("button", { name: "Continue" })).toBeVisible();
});

test("protected route redirects to login when no auth cookie exists", async ({ page }) => {
  await page.goto("/notifications");
  await expect(page).toHaveURL(/\/login\?next=%2Fnotifications$/);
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

test("keyboard focus remains visible on auth form fields", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").focus();
  await page.keyboard.press("Tab");

  const focusStyle = await page.evaluate(() => {
    const active = document.activeElement;
    if (!(active instanceof HTMLElement)) return null;
    const style = window.getComputedStyle(active);
    return {
      focusVisible: active.matches(":focus-visible"),
      outlineStyle: style.outlineStyle,
      outlineWidth: Number.parseFloat(style.outlineWidth),
    };
  });

  expect(focusStyle?.focusVisible).toBe(true);
  expect(focusStyle?.outlineStyle).not.toBe("none");
  expect(focusStyle?.outlineWidth).toBeGreaterThanOrEqual(2);
});

for (const timingState of ["scheduled", "status-retry", "completed", "disabled", "missing", "legacy"] as const) {
test(`research actor selection survives retry and sends CSRF header (${timingState})`, async ({
  page,
  context,
}) => {
  const focusEnabled = process.env.NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED === "true";
  await page.setViewportSize(timingState === "completed" ? { width: 1440, height: 900 } : { width: 390, height: 844 });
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
            sect_age: 20,
            momentum_current: 80,
            momentum_cap: 100,
          },
        ],
      }),
    });
  });

  await page.route("**/api/backend/api/v1/agents*", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: researchTiming.researcher_id,
          sect_id: "sect-1",
          name: "Elder Ren",
          cultivation_stage: "foundation",
          loyalty: 0.9,
          qi_affinity: 0.7,
        },
      ]),
    });
  });

  await page.route("**/api/backend/api/v1/events**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: "event-decision-unlock",
          sect_id: "sect-1",
          event_type: "decision",
          severity: 0,
          context: { system: "decision" },
          occurred_at: "2026-10-12T00:00:00Z",
        },
      ]),
    });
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

  await page.route("**/api/backend/api/v1/sects/sect-1/actions/preview", async (route) => {
    const body = route.request().postDataJSON() as { action: string };
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        sect_id: "sect-1",
        action: body.action,
        cost: 20,
        momentum_before: 80,
        momentum_after: 60,
        can_execute: true,
        blocking_reason: null,
        timing_era: "early_sect",
        estimated_return_at: null,
        expected_outcomes: ["Research records a server-confirmed result."],
        risks: [],
        impacted_factions: [],
      }),
    });
  });

  const idempotencyKeys: string[] = [];
  const csrfHeaders: string[] = [];
  const actionBodies: Record<string, unknown>[] = [];
  let actionAttempts = 0;
  let committedSpendCount = 0;
  let statusReads = 0;
  const actionId = "33333333-3333-4333-8333-333333333333";
  const eventId = "22222222-2222-4222-8222-222222222222";
  const timingEffect = timingState === "legacy" ? undefined : timingState === "disabled" ? {
    ...researchTiming, effect_enabled: false, effect_applied: false,
    effective_duration_seconds: 14400, saved_duration_seconds: 0, reduction_basis_points: 0,
  } : timingState === "missing" ? {
    ...researchTiming, effect_applied: false, wisdom_snapshot: null, wisdom_state: "missing",
    effective_duration_seconds: 14400, saved_duration_seconds: 0, reduction_basis_points: 0,
  } : researchTiming;
  const completedState = timingState === "completed" ||
    (timingState === "scheduled" && statusReads >= 2);

  await page.route("**/api/backend/api/v1/sect-actions", async (route) => {
    const headers = route.request().headers();
    actionBodies.push(route.request().postDataJSON() as Record<string, unknown>);
    idempotencyKeys.push(headers["idempotency-key"] || "");
    csrfHeaders.push(headers["x-csrf-token"] || "");
    actionAttempts += 1;

    if (actionAttempts === 1) {
      committedSpendCount += 1;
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
        action_id: actionId,
        sect_id: "sect-1",
        player_id: "player-1",
        action: "research",
        acting_agent_id: researchTiming.researcher_id,
        status: timingState === "completed" ? "resolved" : "committed",
        completed_at: timingState === "completed" ? "2026-09-07T03:52:50Z" : null,
        event_id: timingState === "completed" ? eventId : null,
        expected_return_at: "2026-09-07T03:52:48Z",
        ...(timingEffect ? { research_timing_effect: timingEffect } : {}),
        cost: 20,
        momentum_before: 80,
        momentum_after: 60,
        qi_current: 0,
        momentum_current: 70,
        occurred_at: "2026-09-07T00:00:00Z",
        ...(focusEnabled ? { research_focus: "archive_records" } : {}),
      }),
    });
  });
  await page.route(`**/api/backend/api/v1/sect-actions/${actionId}`, async (route) => {
    statusReads += 1;
    if (timingState === "status-retry" && statusReads === 1) {
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ error: { code: "API_503" } }),
      });
      return;
    }
    const isCompleted = completedState ||
      ((timingState === "scheduled" || timingState === "status-retry") && statusReads >= 2);
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: actionId,
        sect_id: "sect-1",
        action: "research",
        status: isCompleted ? "resolved" : "committed",
        timing_era: "developing_sect",
        submitted_at: "2026-09-07T00:00:00Z",
        expected_return_at: timingEffect
          ? new Date(Date.parse("2026-09-07T00:00:00Z") + timingEffect.effective_duration_seconds * 1000).toISOString()
          : "2026-09-07T04:00:00Z",
        completed_at: isCompleted ? "2026-09-07T03:52:50Z" : null,
        acting_agent_id: researchTiming.researcher_id,
        event_id: isCompleted ? eventId : null,
        ...(timingEffect ? { research_timing_effect: timingEffect } : {}),
      }),
    });
  });

  await page.goto("/decisions");
  await expect(page.getByRole("button", { name: "Support Archive Research" })).toBeVisible();
  await page.getByRole("button", { name: "Support Archive Research" }).click();
  await page.getByLabel("Research led by").selectOption(researchTiming.researcher_id);
  if (focusEnabled) {
    await page.getByLabel("Research focus (optional)").selectOption("archive_records");
  } else {
    await expect(page.getByLabel("Research focus (optional)")).toHaveCount(0);
  }
  await page.getByRole("button", { name: "Confirm decision" }).click();

  await expect(
    page.getByText(
      "The result is uncertain. Retry this same submission; do not make a new decision."
    )
  ).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
  await page.reload();
  await expect(page.getByLabel("Research led by")).toHaveValue(researchTiming.researcher_id);
  if (focusEnabled) {
    await expect(page.getByLabel("Research focus (optional)")).toHaveValue("archive_records");
  } else {
    await expect(page.getByLabel("Research focus (optional)")).toHaveCount(0);
  }
  await page.getByRole("button", { name: "Retry same submission" }).click();
  await expect(page.getByText(/^Decision (recorded|resolved)\.$/)).toBeVisible();

  expect(actionAttempts).toBe(2);
  expect(committedSpendCount).toBe(1);
  expect(idempotencyKeys[0]).not.toEqual("");
  if (timingState === "legacy") {
    await expect(page.getByText("Base duration", { exact: true })).toHaveCount(0);
  } else {
    await expect(page.getByText(timingState === "completed" ? "Research completed" : "Research scheduled", { exact: true })).toBeVisible();
    if (timingState === "disabled") {
      await expect(page.getByText("Wisdom timing effect is disabled for this schedule.")).toBeVisible();
      await expect(page.getByText("0s", { exact: true })).toBeVisible();
    } else if (timingState === "missing") {
      await expect(page.getByText("Not recorded", { exact: true })).toBeVisible();
      await expect(page.getByText("0s", { exact: true })).toBeVisible();
    } else {
      await expect(page.getByText("7m 12s", { exact: true })).toBeVisible();
      await expect(page.getByText("3h 52m 48s", { exact: true })).toBeVisible();
    }
  }
  if (timingState === "completed") {
    await expect(page.getByRole("link", { name: /View recorded consequence/ })).toHaveAttribute("href", new RegExp(eventId));
  } else if (timingState === "scheduled" || timingState === "status-retry") {
    await expect(page.getByText("Research scheduled", { exact: true })).toBeVisible();
    await expect(page.getByText("Research completed", { exact: true })).toHaveCount(0);
    await expect(page.getByText("Research completed", { exact: true })).toBeVisible({ timeout: 8_000 });
    await expect(page.getByRole("link", { name: /View recorded consequence/ })).toHaveAttribute("href", new RegExp(eventId));
  } else {
    await expect(page.getByText("Research completed", { exact: true })).toHaveCount(0);
  }
  expect(actionBodies[0].acting_agent_id).toEqual(researchTiming.researcher_id);
  expect(csrfHeaders[0]).toEqual("csrf-test-token");
  expect(idempotencyKeys[1]).toEqual(idempotencyKeys[0]);
  expect(actionBodies[1].acting_agent_id).toEqual(researchTiming.researcher_id);
  expect(csrfHeaders[1]).toEqual("csrf-test-token");
  if (focusEnabled) {
    expect(actionBodies[0].research_focus).toEqual("archive_records");
    expect(actionBodies[1].research_focus).toEqual("archive_records");
  } else {
    expect(actionBodies[0]).not.toHaveProperty("research_focus");
    expect(actionBodies[1]).not.toHaveProperty("research_focus");
  }
});
}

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
  await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ unread_count: 0 }),
    });
  });
  await page.route("**/api/backend/api/v1/notifications**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });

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

test("notifications page uses paging defaults and batch acknowledge mutation", async ({
  page,
  context,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await context.addCookies(
    localOrigins.flatMap((url) => [
      {
        name: "wuxia_access_token",
        value: "access-token",
        url,
      },
      {
        name: "wuxia_csrf_token",
        value: "csrf-notifications-token",
        url,
      },
    ])
  );

  const requestedPages: string[] = [];
  const batchBodies: string[] = [];
  const batchCsrfHeaders: string[] = [];
  const notificationPages = new Map<string, unknown[]>([
    [
      "1:false",
      Array.from({ length: 25 }, (_, index) => ({
        notification_id: `notification-${index + 1}`,
        event_id: `event-${index + 1}`,
        sect_name: "Iron Fist Sect",
        occurred_at: "2026-09-07T00:00:00Z",
        notification_kind: "discovery",
        headline: `Discovery ${index + 1}`,
        summary: `Summary ${index + 1}`,
        unread: index < 3,
      })),
    ],
    [
      "2:false",
      [
        {
          notification_id: "notification-26",
          event_id: "event-26",
          sect_name: "Iron Fist Sect",
          occurred_at: "2026-09-07T00:00:00Z",
          notification_kind: "discovery",
          headline: "Discovery 26",
          summary: "Summary 26",
          unread: false,
        },
      ],
    ],
    ["1:true", []],
  ]);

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

  await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ unread_count: 26 }),
    });
  });

  await page.route("**/api/backend/api/v1/notifications/acknowledge/batch", async (route) => {
    batchBodies.push(route.request().postData() || "");
    batchCsrfHeaders.push(route.request().headers()["x-csrf-token"] || "");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        requested_count: 25,
        updated_count: 25,
        missing_count: 0,
        updated: [],
        missing_event_ids: [],
      }),
    });
  });

  await page.route("**/api/backend/api/v1/notifications**", async (route) => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith("/summary") || url.pathname.endsWith("/acknowledge/batch")) {
      await route.fallback();
      return;
    }
    requestedPages.push(`${url.searchParams.get("page")}:${url.searchParams.get("page_size")}:${url.searchParams.get("include_dismissed")}`);
    const key = `${url.searchParams.get("page") || "1"}:${url.searchParams.get("include_dismissed") || "false"}`;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(notificationPages.get(key) || []),
    });
  });

  await page.goto("/notifications");

  await expect(page.getByText("26 unread")).toBeVisible();
  await expect(page.getByRole("button", { name: "Acknowledge page (3)" })).toBeVisible();
  const mobileNavigation = page.getByRole("navigation", { name: "Mobile Navigation" });
  const touchTargets = [
    page.getByRole("button", { name: /Switch to (Light|Dark) Mode|Toggle theme/ }),
    page.getByRole("link", { name: "Home" }),
    page.getByRole("link", { name: "Notifications" }),
    page.getByRole("button", { name: "Acknowledge page (3)" }),
    page.getByRole("button", { name: "Dismiss page" }),
    page.getByRole("button", { name: "Show dismissed" }),
    page.getByRole("button", { name: "Previous" }),
    page.getByRole("button", { name: "Next", exact: true }),
    page.getByRole("button", { name: "Acknowledge" }).first(),
    page.getByRole("button", { name: "Dismiss notification" }).first(),
    mobileNavigation.getByRole("link", { name: "Today" }),
    mobileNavigation.getByRole("link", { name: "People" }),
  ];
  for (const target of touchTargets) await expectMinimumTarget(target);

  await page.getByRole("button", { name: "Acknowledge page (3)" }).click();
  await expect.poll(() => batchBodies.length).toBe(1);

  const batchPayload = JSON.parse(batchBodies[0] || "{}");
  expect(batchPayload.event_ids).toHaveLength(25);
  expect(batchCsrfHeaders[0]).toBe("csrf-notifications-token");
  expect(requestedPages).toContain("1:25:false");

  await page.getByRole("button", { name: /^Next$/ }).click();
  await expect(page.getByText("Page 2")).toBeVisible();
  expect(requestedPages).toContain("2:25:false");

  await page.getByRole("button", { name: "Show dismissed" }).click();
  await expect(page.getByText("Page 1")).toBeVisible();
  expect(requestedPages).toContain("1:25:true");
});

test("dashboard notification entry opens the notifications inbox", async ({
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
            sect_age: 20,
            momentum_current: 80,
            momentum_cap: 100,
          },
        ],
      }),
    });
  });

  await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/events**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/agents**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/sects/**", async (route) => {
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
  await page.route("**/api/backend/api/v1/sects/*/story-issue", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        snapshot_id: "snapshot-empty",
        policy_version: "story-issue-v1",
        as_of_simulation_date: null,
        main_story: null,
        secondary_stories: [],
        character_updates: [],
      }),
    });
  });
  await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/sect-actions/active**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ unread_count: 1 }),
    });
  });
  await page.route("**/api/backend/api/v1/notifications**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          notification_id: "notification-1",
          event_id: "event-1",
          sect_name: "Iron Fist Sect",
          occurred_at: "2026-09-07T00:00:00Z",
          notification_kind: "discovery",
          headline: "An omen requires your attention",
          summary: "A quiet rivalry has sharpened in the archive.",
          unread: true,
        },
      ]),
    });
  });

  await page.goto("/");
  await expect(page.getByText("1 new")).toBeVisible();

  await page.getByRole("link", { name: /Open notifications/ }).click();
  await expect(page).toHaveURL(/\/notifications(\?event=.*)?$/);
  await expect(page.getByRole("heading", { name: "Notifications" })).toBeVisible();
});

test("session expiry redirects to session-expired with return path", async ({
  page,
  context,
}) => {
  await context.addCookies(
    localOrigins.flatMap((url) => [
      {
        name: "wuxia_access_token",
        value: "expired-access-token",
        url,
      },
      {
        name: "wuxia_csrf_token",
        value: "csrf-expired-token",
        url,
      },
    ])
  );

  await page.route("**/api/backend/api/v1/player", async (route) => {
    await route.fulfill({
      status: 401,
      contentType: "application/json",
      body: JSON.stringify({ detail: "token expired" }),
    });
  });

  await page.goto("/");
  await expect(page).toHaveURL(/\/session-expired\?next=%2F$/);
  await expect(page.getByText("Your session expired. Sign in again to return to your sect.")).toBeVisible();

  const loginLink = page.getByRole("link", { name: "Sign in" });
  await expect(loginLink).toHaveAttribute("href", /\/login\?next=%2F$/);
});

test("session expiry purges the user-scoped data cache", async ({ page, context }) => {
  await page.goto("/login");
  await page.evaluate(async () => {
    const cache = await caches.open("wuxia-data-cache-v2");
    await cache.put("/api/v1/player", new Response("{}"));
    const ownerCache = await caches.open("wuxia-data-cache-v3-11111111-1111-4111-8111-111111111111");
    await ownerCache.put("/api/v1/player", new Response("{}"));
  });

  await context.addCookies(
    localOrigins.flatMap((url) => [
      { name: "wuxia_access_token", value: "expired-access-token", url },
      { name: "wuxia_csrf_token", value: "csrf-expired-token", url },
    ])
  );
  await page.route("**/api/backend/api/v1/player", async (route) => {
    await route.fulfill({ status: 401, contentType: "application/json", body: JSON.stringify({ detail: "token expired" }) });
  });

  await page.goto("/");
  await expect(page).toHaveURL(/\/session-expired/);
  await expect
    .poll(() => page.evaluate(async () =>
      (await caches.keys()).filter((name) => name.startsWith("wuxia-data-cache-")),
    ))
    .toEqual([]);
});

test("a different signed-in player purges the previous account's data cache", async ({ page, context }) => {
  const nextPlayerId = "22222222-2222-4222-8222-222222222222";
  await page.goto("/login");
  await page.evaluate(async () => {
    localStorage.setItem("wuxia_cache_owner", "11111111-1111-4111-8111-111111111111");
    sessionStorage.setItem(
      "wuxia_pending_research_action",
      JSON.stringify({
        playerId: "11111111-1111-4111-8111-111111111111",
        sectId: "sect-1",
        actingAgentId: "agent-1",
        researchFocus: "archive_records",
        idempotencyKey: "pending-research-attempt-1",
      }),
    );
    const cache = await caches.open("wuxia-data-cache-v3-11111111-1111-4111-8111-111111111111");
    await cache.put("/api/v1/player", new Response("{}"));
  });

  await context.addCookies(
    localOrigins.flatMap((url) => [
      { name: "wuxia_access_token", value: "access-token", url },
      { name: "wuxia_csrf_token", value: "csrf-test-token", url },
    ])
  );
  await page.route("**/api/backend/**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/player", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ id: nextPlayerId, username: "keeper", email: "keeper@example.com", sects: [] }),
    });
  });

  await page.goto("/");
  await expect
    .poll(() => page.evaluate(async () =>
      (await caches.keys()).filter((name) => name.startsWith("wuxia-data-cache-")),
    ))
    .toEqual([]);
  await expect
    .poll(() => page.evaluate(() => localStorage.getItem("wuxia_cache_owner")))
    .toBe(nextPlayerId);
  await expect
    .poll(() => page.evaluate(() => sessionStorage.getItem("wuxia_pending_research_action")))
    .toBeNull();
});

test("sign out purges the user-scoped data cache", async ({ page, context }) => {
  const playerId = "33333333-3333-4333-8333-333333333333";
  await page.goto("/login");
  await page.evaluate(async () => {
    const cache = await caches.open("wuxia-data-cache-v3-33333333-3333-4333-8333-333333333333");
    await cache.put("/api/v1/player", new Response("{}"));
  });

  await context.addCookies(
    localOrigins.flatMap((url) => [
      { name: "wuxia_access_token", value: "access-token", url },
      { name: "wuxia_csrf_token", value: "csrf-test-token", url },
    ])
  );
  await page.route("**/api/backend/**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/player", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ id: playerId, username: "keeper", email: "keeper@example.com", sects: [] }),
    });
  });
  await page.route("**/api/auth/logout", async (route) => {
    await route.fulfill({ status: 204 });
  });

  await page.goto("/settings");
  await page.evaluate(async () => {
    const cache = await caches.open("wuxia-data-cache-v2");
    await cache.put("/api/v1/agents", new Response("{}"));
  });
  await page.getByRole("button", { name: /Sign out/ }).click();
  await expect(page).toHaveURL(/\/login/);
  await expect
    .poll(() => page.evaluate(async () =>
      (await caches.keys()).filter((name) => name.startsWith("wuxia-data-cache-")),
    ))
    .toEqual([]);
});

test("account owner change clears private query data in other tabs", async ({ page, context }) => {
  let activePlayerId = "44444444-4444-4444-8444-444444444444";
  await context.addCookies(
    localOrigins.map((url) => ({ name: "wuxia_access_token", value: "access-token", url })),
  );
  await page.route("**/api/backend/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/api/v1/player")) {
      const isNewPlayer = activePlayerId === "55555555-5555-4555-8555-555555555555";
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          id: activePlayerId,
          username: "keeper",
          email: "keeper@example.test",
          sects: [{
            id: isNewPlayer ? "sect-new" : "sect-old",
            name: isNewPlayer ? "New Sect" : "Old Sect",
            tier: "mortal",
            momentum_current: 70,
            momentum_cap: 100,
          }],
        }),
      });
      return;
    }
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });

  await page.goto("/");
  await expect(page.getByText("Old Sect").first()).toBeVisible();

  const secondTab = await context.newPage();
  await secondTab.goto("/login");
  activePlayerId = "55555555-5555-4555-8555-555555555555";
  await secondTab.evaluate(() => localStorage.setItem("wuxia_cache_owner", "55555555-5555-4555-8555-555555555555"));

  await expect(page.getByText("New Sect").first()).toBeVisible();
  await expect(page.getByText("Old Sect")).toHaveCount(0);
  await secondTab.close();
});

test("offline API cache only serves the matching verified player", async ({ page, context }) => {
  await page.goto("/login");
  await page.evaluate(async () => {
    await navigator.serviceWorker.register("/sw.js");
    await navigator.serviceWorker.ready;
  });
  await page.reload();
  await expect.poll(() => page.evaluate(() => Boolean(navigator.serviceWorker.controller))).toBe(true);

  const ownerA = "11111111-1111-4111-8111-111111111111";
  const ownerB = "22222222-2222-4222-8222-222222222222";
  await page.evaluate(async ({ ownerA }) => {
    const request = new Request(`${location.origin}/api/backend/api/v1/agents`, {
      headers: { "x-wuxia-cache-owner": ownerA },
    });
    const cache = await caches.open(`wuxia-data-cache-v3-${ownerA}`);
    await cache.put(request, new Response(JSON.stringify([{ id: "agent-a" }]), {
      headers: { "content-type": "application/json" },
    }));
    const developmentRequest = new Request(
      `${location.origin}/api/backend/api/v1/agents/agent-a/development`,
      { headers: { "x-wuxia-cache-owner": ownerA } },
    );
    await cache.put(developmentRequest, new Response(JSON.stringify({ wisdom: { value: 5 } }), {
      headers: { "content-type": "application/json" },
    }));
  }, { ownerA });

  await context.setOffline(true);
  const result = await page.evaluate(async ({ ownerA, ownerB }) => {
    async function read(path: string, ownerId?: string) {
      try {
        const response = await fetch(path, {
          headers: ownerId ? { "x-wuxia-cache-owner": ownerId } : undefined,
        });
        return { status: response.status, body: await response.text() };
      } catch {
        return { status: 0, body: "network failure" };
      }
    }
    return {
      ownerA: await read("/api/backend/api/v1/agents", ownerA),
      ownerB: await read("/api/backend/api/v1/agents", ownerB),
      ownerless: await read("/api/backend/api/v1/agents"),
      privateDevelopment: await read(
        "/api/backend/api/v1/agents/agent-a/development",
        ownerA,
      ),
      privateSites: await read("/api/backend/api/v1/sects/sect-a/historical-sites", ownerA),
    };
  }, { ownerA, ownerB });

  expect(result.ownerA.status).toBe(200);
  expect(result.ownerA.body).toContain("agent-a");
  expect(result.ownerB.status).toBe(503);
  expect(result.ownerB.body).not.toContain("agent-a");
  expect(result.ownerless.status).toBe(0);
  expect(result.privateDevelopment.status).toBe(0);
  expect(result.privateDevelopment.body).not.toContain('"value":5');
  expect(result.privateSites.status).toBe(0);
  await context.setOffline(false);
  await page.evaluate(async () => {
    const names = await caches.keys();
    await Promise.all(names.filter((name) => name.startsWith("wuxia-data-cache-v3-")).map((name) => caches.delete(name)));
    await (await navigator.serviceWorker.getRegistration())?.unregister();
  });
});

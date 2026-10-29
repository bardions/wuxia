import { expect, test } from "@playwright/test";

const origins = ["http://localhost:3000", "http://127.0.0.1:3000"];

test("malformed site payload renders an error instead of an empty site record", async ({ page, context }) => {
  await context.addCookies(origins.flatMap((url) => [
    { name: "wuxia_access_token", value: "access-token", url },
    { name: "wuxia_csrf_token", value: "csrf-test-token", url },
  ]));

  await page.route("**/api/backend/api/v1/**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/player", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: "player-1",
        username: "keeper",
        email: "keeper@example.test",
        sects: [{ id: "sect-1", name: "Frontier Sect", tier: "mortal", sect_age: 20, chronicle_day: 20, momentum_current: 72, momentum_cap: 100 }],
      }),
    });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{ id: "site-1", site_kind: "discovery_site" }]),
    });
  });

  await page.goto("/historical-sites");
  await expect(page.getByRole("alert").filter({ hasText: "Site records could not be loaded." })).toBeVisible();
  await expect(page.getByRole("heading", { name: "No sites recorded" })).toHaveCount(0);
});

test("malformed expedition payload renders an error instead of an empty history", async ({ page, context }) => {
  await context.addCookies(origins.flatMap((url) => [
    { name: "wuxia_access_token", value: "access-token", url },
    { name: "wuxia_csrf_token", value: "csrf-test-token", url },
  ]));

  await page.route("**/api/backend/api/v1/**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/player", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: "player-1",
        username: "keeper",
        email: "keeper@example.test",
        sects: [{ id: "sect-1", name: "Frontier Sect", tier: "mortal", sect_age: 20, chronicle_day: 20, momentum_current: 72, momentum_cap: 100 }],
      }),
    });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/expeditions", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{ id: "expedition-1", status: "submitted" }]),
    });
  });

  await page.goto("/historical-sites");
  await expect(page.getByRole("alert").filter({ hasText: "Expedition records could not be loaded." })).toBeVisible();
  await expect(page.getByText("No expedition submissions yet.")).toHaveCount(0);
});

test("player can submit an expedition from a recorded site", async ({ page, context }) => {
  await context.addCookies(origins.flatMap((url) => [
    { name: "wuxia_access_token", value: "access-token", url },
    { name: "wuxia_csrf_token", value: "csrf-test-token", url },
  ]));

  await page.route("**/api/backend/api/v1/**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/backend/api/v1/player", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: "player-1",
        username: "alpha-player",
        email: "alpha@example.test",
        sects: [{ id: "sect-1", name: "Frontier Sect", tier: "mortal", sect_age: 20, momentum_current: 72, momentum_cap: 100 }],
      }),
    });
  });
  await page.route("**/api/backend/api/v1/agents?**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        { id: "agent-1", name: "Elder Lin", cultivation_stage: "foundation", loyalty: 0.9, qi_affinity: 0.8 },
        { id: "agent-2", name: "Disciple Mei", cultivation_stage: "foundation", loyalty: 0.8, qi_affinity: 0.7 },
      ]),
    });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{
        id: "site-1",
        source_event_id: "source-1",
        site_kind: "discovery_site",
        source_subject_id: "subject-1",
        origin_family: "discovery",
        region_id: "region-1",
        origin_sect_id: "sect-1",
        visibility_scope: "private",
        lifecycle_state: "ruined",
        version: 1,
        last_transition_event_id: "transition-1",
        has_resolution_profile: true,
        created_at: "2026-10-22T00:00:00Z",
      }]),
    });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/expeditions", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites/site-1/expeditions", async (route) => {
    expect(route.request().method()).toBe("POST");
    const body = route.request().postDataJSON();
    expect(body.member_agent_ids).toContain(body.leader_agent_id);
    await route.fulfill({
      status: 202,
      contentType: "application/json",
      body: JSON.stringify({
        id: "submission-1",
        site_id: "site-1",
        sect_id: "sect-1",
        leader_agent_id: body.leader_agent_id,
        member_agent_ids: body.member_agent_ids,
        strategy: body.strategy,
        status: "submitted",
        resolution_status: "pending",
        submitted_at: "2026-10-22T00:00:00Z",
        outcome: null,
        resolution_event_id: null,
        discovery_event_ids: [],
        resolution_blockers: [],
        resolved_at: null,
      }),
    });
  });

  await page.goto("/historical-sites");
  await expect(page.getByRole("heading", { name: "Recorded Sites" })).toBeVisible();
  await expect(page.getByText("discovery site", { exact: false }).first()).toBeVisible();
  await page.getByRole("checkbox", { name: /Disciple Mei/ }).check();
  await page.getByRole("button", { name: "Submit expedition" }).click();
  await expect(page.getByRole("status")).toContainText("Expedition submitted");
});

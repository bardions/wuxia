import { expect, test } from "@playwright/test";

const origins = ["http://localhost:3000", "http://127.0.0.1:3000"];

test("offline site and expedition reads are reported as uncached", async ({ page, context }) => {
  await context.addCookies(origins.flatMap((url) => [
    { name: "wuxia_access_token", value: "access-token", url },
    { name: "wuxia_csrf_token", value: "csrf-test-token", url },
  ]));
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
  let readCount = 0;
  let signalReads = () => {};
  const readsRequested = new Promise<void>((resolve) => { signalReads = resolve; });
  let releaseReads = () => {};
  const readGate = new Promise<void>((resolve) => { releaseReads = resolve; });
  const failReadOffline = async (route: import("@playwright/test").Route) => {
    readCount += 1;
    if (readCount === 2) signalReads();
    await readGate;
    await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "offline" }) });
  };
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites", failReadOffline);
  await page.route("**/api/backend/api/v1/sects/sect-1/expeditions", failReadOffline);

  const navigation = page.goto("/historical-sites");
  await readsRequested;
  await context.setOffline(true);
  releaseReads();
  await navigation;
  await expect(page.getByText("Site records are not cached for offline use.")).toBeVisible();
  await expect(page.getByText("Expedition records are not cached for offline use.")).toBeVisible();
  await expect(page.getByText("Site records could not be loaded.")).toHaveCount(0);
  await expect(page.getByText("Expedition records could not be loaded.")).toHaveCount(0);
  await context.setOffline(false);
});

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
  let siteAttempts = 0;
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites", async (route) => {
    siteAttempts += 1;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: siteAttempts === 1 ? JSON.stringify([{ id: "site-1", site_kind: "discovery_site" }]) : "[]",
    });
  });

  await page.goto("/historical-sites");
  await expect(page.getByRole("alert").filter({ hasText: "Site records could not be loaded." })).toBeVisible();
  await expect(page.getByRole("heading", { name: "No sites recorded" })).toHaveCount(0);
  await page.getByRole("button", { name: "Retry site records" }).click();
  await expect(page.getByRole("heading", { name: "No sites recorded" })).toBeVisible();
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
  let submissionRequests = 0;
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites/site-1/expeditions", async (route) => {
    submissionRequests += 1;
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
  await context.setOffline(true);
  await expect(page.getByText("Offline. Previously cached records may be available; uncached records and changes require a connection.")).toBeVisible();
  await expect(page.getByText("Expeditions are online-only. Reconnect before submitting.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Submit expedition" })).toBeDisabled();
  expect(submissionRequests).toBe(0);
  await context.setOffline(false);
  await page.getByRole("button", { name: "Submit expedition" }).click();
  await expect(page.getByRole("status")).toContainText("Expedition submitted");
  expect(submissionRequests).toBe(1);
});

test("resolved expedition return names people and shows recorded consequences", async ({ page, context }) => {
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
        sects: [{ id: "sect-1", name: "Frontier Sect", tier: "mortal", sect_age: 20, chronicle_day: 20, momentum_current: 72, momentum_cap: 100 }],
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
        site_kind: "archive_ruin",
        source_subject_id: "archive-1",
        origin_family: "disaster",
        region_id: "region-1",
        origin_sect_id: "sect-1",
        visibility_scope: "private",
        lifecycle_state: "recovered",
        version: 2,
        last_transition_event_id: "transition-1",
        has_resolution_profile: true,
        created_at: "2026-10-22T00:00:00Z",
      }]),
    });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/expeditions", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([{
        id: "expedition-1",
        site_id: "site-1",
        sect_id: "sect-1",
        leader_agent_id: "agent-1",
        member_agent_ids: ["agent-1", "agent-2"],
        strategy: "grouped",
        status: "resolved",
        resolution_status: "resolved",
        submitted_at: "2026-10-22T00:00:00Z",
        outcome: {
          success: true,
          summary: "The pair recovered the Ashen Leaf from the archive.",
          artifacts_acquired: [{ artifact_id: "artifact-1", name: "Ashen Leaf" }],
          relationship_impact: {
            interaction_kind: "expedition_success_grouped",
            pairs: [{
              event_id: "relationship-event-1",
              source_agent_id: "agent-1",
              target_agent_id: "agent-2",
              source_delta: 8,
              target_delta: 8,
              source_type_before: "neutral",
              source_type_after: "neutral",
              target_type_before: "neutral",
              target_type_after: "friend",
            }],
          },
        },
        resolution_event_id: "expedition-event-1",
        discovery_event_ids: ["discovery-event-1"],
        resolution_blockers: [],
        resolved_at: "2026-10-22T00:00:00Z",
      }]),
    });
  });

  await page.goto("/historical-sites");
  const result = page.getByTestId("expedition-return-expedition-1");
  await expect(result).toContainText("Elder Lin, Disciple Mei");
  await expect(result).toContainText("The pair recovered the Ashen Leaf from the archive.");
  await expect(result).toContainText("Recovered: Ashen Leaf");
  await expect(result).toContainText("Elder Lin's recorded relationship score rose by 8; type remained neutral.");
  await expect(result).toContainText("Disciple Mei: neutral to friend.");
  await expect(result.getByRole("link", { name: "View relationship record" })).toHaveAttribute("href", "/story-chains/relationship-event-1");
  await expect(page.getByRole("link", { name: "View expedition consequence" })).toHaveAttribute("href", "/story-chains/expedition-event-1");
});

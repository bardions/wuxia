import { expect, test } from "@playwright/test";

const port = process.env.PLAYWRIGHT_PORT ?? "3000";
const origins = [`http://localhost:${port}`, `http://127.0.0.1:${port}`];

for (const { outcome, flagEnabled } of [
  { outcome: "success", flagEnabled: true },
  { outcome: "failure", flagEnabled: true },
  { outcome: "success", flagEnabled: false },
] as const) {
  test(
    flagEnabled
      ? `safe retreat records explicit responder and ${outcome} without client formula`
      : "accepted Safe Retreat remains actionable after the frontend flag is disabled",
    async ({ page, context }) => {
    test.skip(
      (process.env.NEXT_PUBLIC_SURVIVAL_RETREAT_ENABLED === "true") !== flagEnabled,
      flagEnabled ? "SafeRetreat defaults off." : "This case requires the feature flag to be off.",
    );
    await page.setViewportSize({ width: 390, height: 844 });
    await context.addCookies(origins.flatMap((url) => [
      { name: "wuxia_access_token", value: "access-token", url },
      { name: "wuxia_csrf_token", value: "csrf-test-token", url },
    ]));
    await page.route("**/api/backend/api/v1/**", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: "[]" }));
    await page.route("**/api/backend/api/v1/player", (route) => route.fulfill({
      status: 200, contentType: "application/json", body: JSON.stringify({
        id: "player-1", username: "keeper", email: "keeper@example.test",
        sects: [{ id: "sect-1", name: "Frontier Sect", tier: "mortal", sect_age: 20, momentum_current: 72, momentum_cap: 100 }],
      }),
    }));
    await page.route("**/api/backend/api/v1/agents?**", (route) => route.fulfill({
      status: 200, contentType: "application/json", body: JSON.stringify([
        { id: "agent-1", sect_id: "sect-1", name: "Passage detector", cultivation_stage: "mortal", qi_affinity: 0.5, loyalty: 0.8, traits: [], goals: [], created_at: "2026-12-29T00:00:00Z" },
        { id: "agent-2", sect_id: "sect-1", name: "Chosen responder", cultivation_stage: "mortal", qi_affinity: 0.5, loyalty: 0.8, traits: [], goals: [], created_at: "2026-12-29T00:00:00Z" },
        { id: "agent-3", sect_id: "sect-1", name: "Not on expedition", cultivation_stage: "mortal", qi_affinity: 0.5, loyalty: 0.8, traits: [], goals: [], created_at: "2026-12-29T00:00:00Z" },
      ]),
    }));
    const exposure = {
      id: "exposure-1", state: "active", hazard_source_event_id: "hazard-1",
      retreat_difficulty: 50, roster: ["agent-1", "agent-2"], preparation: 0,
      preparation_provenance: "missing_producer", response: null as unknown,
    };
    const expedition = {
      id: "expedition-1", sect_id: "sect-1", site_id: "site-1",
      leader_agent_id: "agent-1", member_agent_ids: ["agent-1", "agent-2"],
      strategy: "grouped", status: "submitted", resolution_status: "pending",
      submitted_at: "2026-12-29T00:00:00Z", outcome: null,
      resolution_event_id: null, discovery_event_ids: [], resolution_blockers: ["hazard_response_required"],
      resolved_at: null, route_id: "route-1", traversal_status: "awaiting_response",
      traversal_result: {
        status: "awaiting_response", route_id: "route-1", route_version: 1,
        site_id: "site-1", site_source_event_id: "origin-1", actual_traverser_ids: [],
        novel_traverser_ids: [], known_traverser_ids: [], exploration_growth: [],
        scheduled_duration_seconds: 900, saved_duration_seconds: 0,
        blockers: ["hazard_response_required"], survival_exposure: exposure,
      },
    };
    await page.route("**/api/backend/api/v1/sects/sect-1/expeditions", (route) => route.fulfill({
      status: 200, contentType: "application/json", body: JSON.stringify([expedition]),
    }));
    let finishResponse = () => {};
    const responseGate = new Promise<void>((resolve) => { finishResponse = resolve; });
    let requestBody: unknown;
    await page.route("**/safe-retreat", async (route) => {
      requestBody = route.request().postDataJSON();
      await responseGate;
      const result = {
        exposure_id: "exposure-1", submission_id: "expedition-1", response: "safe_retreat", outcome,
        exposure_state: outcome === "success" ? "withdrawn" : "active",
        passage_status: outcome === "success" ? "withdrawn" : "awaiting_response",
        responder_agent_id: "agent-2", survival_snapshot: outcome === "success" ? 50 : 49,
        survival_state: "recorded", preparation: 0, preparation_provenance: "missing_producer",
        retreat_difficulty: 50, hazard_source_event_id: "hazard-1", event_id: "response-1",
        survival_growth: outcome === "success" ? { agent_id: "agent-2", previous_value: 50, gained_value: 1, new_value: 51 } : null,
        ruleset_version: "survival_safe_retreat_v1", responded_at: "2026-12-29T00:01:00Z",
      };
      exposure.response = result;
      exposure.state = result.exposure_state;
      expedition.traversal_status = result.passage_status;
      expedition.traversal_result.status = result.passage_status;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(result) });
    });
    await page.goto("/historical-sites");
    await expect(page.getByText("Passage awaiting response", { exact: true })).toBeVisible();
    const selector = page.getByLabel("Safe retreat responder");
    await expect(selector).toHaveValue("");
    await expect(selector.locator("option")).toHaveCount(3);
    await selector.selectOption("agent-2");
    await page.getByRole("button", { name: "Attempt safe retreat" }).click();
    await expect(page.getByText("Response pending. No outcome or growth is committed yet.")).toBeVisible();
    await expect(selector).toBeDisabled();
    expect(requestBody).toEqual({ responder_agent_id: "agent-2" });
    finishResponse();
    await expect(page.getByRole("status").filter({ hasText: `Chosen responder: safe retreat ${outcome}` })).toBeVisible();
    await expect(page.getByText(
      outcome === "success" ? "Passage withdrawn" : "Passage unresolved",
      { exact: true },
    )).toBeVisible();
    await expect(page.getByRole("link", { name: "View canonical retreat response" })).toBeVisible();
    if (outcome === "success") {
      await expect(page.getByText(/Survival increased from 50 to 51/)).toBeVisible();
      await expect(page.getByText(/this expedition cannot progress/)).toBeVisible();
    } else {
      await expect(page.getByText(/No Survival increase was earned/)).toBeVisible();
      await expect(page.getByText(/passage remains unresolved/)).toBeVisible();
      await expect(page.getByRole("button", { name: "Attempt safe retreat" })).toHaveCount(0);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    await context.setOffline(true);
    await expect(page.getByText("Expedition records are not cached for offline use.")).toBeVisible();
    await expect(page.getByRole("link", { name: "View canonical hazard source" })).toHaveCount(0);
    await context.setOffline(false);
  });
}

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
  await page.setViewportSize({ width: 390, height: 844 });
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
        { id: "agent-1", name: "Elder Lin of the Northern Mountain and the Long River Fellowship", cultivation_stage: "foundation", loyalty: 0.9, qi_affinity: 0.8 },
        { id: "agent-2", name: "Disciple Mei of the Reed Hall and the Distant Mountain Courtyard", cultivation_stage: "foundation", loyalty: 0.8, qi_affinity: 0.7 },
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
  const attempts: { key: string | undefined; body: string | null }[] = [];
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites/site-1/expeditions", async (route) => {
    submissionRequests += 1;
    attempts.push({ key: route.request().headers()["idempotency-key"], body: route.request().postData() });
    expect(route.request().method()).toBe("POST");
    const body = route.request().postDataJSON();
    expect(body.member_agent_ids).toContain(body.leader_agent_id);
    expect(body.recovery_agent_id).toBe("agent-2");
    expect(body.strategy).toBe("split");
    if (submissionRequests === 1) {
      await route.abort("failed");
      return;
    }
    await route.fulfill({
      status: 202,
      contentType: "application/json",
      body: JSON.stringify({
        id: "submission-1",
        site_id: "site-1",
        sect_id: "sect-1",
        leader_agent_id: body.leader_agent_id,
        recovery_agent_id: body.recovery_agent_id,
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
  if (process.env.NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED !== "true") {
    await expect(page.getByRole("heading", { name: "Known approach" })).toHaveCount(0);
  }
  await expect(page.getByText("discovery site", { exact: false }).first()).toBeVisible();
  await expect(page.getByText(/a profile alone does not guarantee readiness or success/)).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
  ).toBe(true);
  await page.getByRole("checkbox", { name: /Disciple Mei/ }).check();
  await expect(page.getByLabel("Evidence investigator (optional)")).not.toBeVisible();
  await page.getByText("Optional evidence investigator", { exact: true }).click();
  await page.getByLabel("Evidence investigator (optional)").selectOption("agent-2");
  await page.getByRole("radio", { name: "split", exact: true }).check();
  await page.getByText("Optional evidence investigator", { exact: true }).click();
  await page.getByText("Optional evidence investigator", { exact: true }).click();
  await expect(page.getByLabel("Evidence investigator (optional)")).toHaveValue("agent-2");
  await expect(page.getByRole("radio", { name: "split", exact: true })).toBeChecked();
  await page.getByText("Optional evidence investigator", { exact: true }).click();
  await context.setOffline(true);
  await expect(page.getByText("Offline. Previously cached records may be available; uncached records and changes require a connection.")).toBeVisible();
  await expect(page.getByText("Expeditions are online-only. Reconnect before submitting.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Submit expedition" })).toBeDisabled();
  expect(submissionRequests).toBe(0);
  await context.setOffline(false);
  await page.getByRole("button", { name: "Submit expedition" }).click();
  await expect(page.getByRole("alert").filter({ hasText: /fetch|network/i })).toBeVisible();
  await page.getByText("Optional evidence investigator", { exact: true }).click();
  await expect(page.getByLabel("Evidence investigator (optional)")).toHaveValue("agent-2");
  await page.getByText("Optional evidence investigator", { exact: true }).click();
  await page.getByRole("button", { name: "Submit expedition" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Expedition submitted" })).toBeVisible();
  expect(submissionRequests).toBe(2);
  expect(attempts[0].key).toBeTruthy();
  expect(attempts[1]).toEqual(attempts[0]);
  await page.setViewportSize({ width: 320, height: 700 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.setViewportSize({ width: 1280, height: 900 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
  ).toBe(true);
});

test("player records a route and sees traversal and shared-site feedback", async ({ page, context }) => {
  test.skip(
    process.env.NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED !== "true",
    "The route traversal browser slice requires its opt-in frontend flag.",
  );
  const perceptionDetectionEnabled =
    process.env.NEXT_PUBLIC_PERCEPTION_DETECTION_ENABLED === "true";
  await page.setViewportSize({ width: 390, height: 844 });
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
      ]),
    });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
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
        },
        {
          id: "site-2",
          source_event_id: "foreign-source-1",
          site_kind: "archive_ruin",
          source_subject_id: "subject-2",
          origin_family: "discovery",
          region_id: "region-2",
          origin_sect_id: "sect-2",
          visibility_scope: "regional",
          lifecycle_state: "ruined",
          version: 1,
          last_transition_event_id: "transition-2",
          has_resolution_profile: true,
          created_at: "2026-10-22T00:00:00Z",
        },
      ]),
    });
  });
  let submittedExpedition: Record<string, unknown> | null = null;
  let expeditionReadCount = 0;
  await page.route("**/api/backend/api/v1/sects/sect-1/expeditions", async (route) => {
    expeditionReadCount += 1;
    if (submittedExpedition && expeditionReadCount >= 3) {
      submittedExpedition = {
        ...submittedExpedition,
        traversal_status: "completed",
        traversal_completed_at: "2026-10-22T00:15:00Z",
        traversal_resolved_at: "2026-10-22T00:15:00Z",
        traversal_event_id: "traversal-event-1",
        traversal_result: {
          status: "completed",
          route_id: "route-1",
          route_version: 1,
          site_id: "site-1",
          site_source_event_id: "source-1",
          actual_traverser_ids: ["agent-1"],
          novel_traverser_ids: ["agent-1"],
          known_traverser_ids: [],
          exploration_growth: [{
            agent_id: "agent-1",
            previous_value: 0,
            gained_value: 1,
            new_value: 1,
          }],
          ...(perceptionDetectionEnabled ? { detection: {
            status: "detected",
            detector_agent_id: "agent-1",
            perception_state: "recorded",
            perception_snapshot: 50,
            detection_fact_id: "hazard-fact-1",
            detection_kind: "hazard",
            detection_threshold: 50,
            detection_fact: {
              schema_version: 1,
              fact_type: "active_site_hazard",
              source_event_id: "hazard-source-1",
              subject_id: "subject-1",
              site_id: "site-1",
              source_facts: { hazard_type: "unstable_passage", active: true, perception_difficulty: 50 },
            },
          }} : {}),
          scheduled_duration_seconds: 900,
          saved_duration_seconds: 0,
          blockers: [],
        },
      };
    }
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(submittedExpedition ? [submittedExpedition] : []),
    });
  });
  let routeRecorded = false;
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites/site-1/routes", async (route) => {
    if (route.request().method() === "POST") {
      if (perceptionDetectionEnabled) {
        expect(route.request().postDataJSON()).toEqual({ detection_kind: "hazard" });
      }
      routeRecorded = true;
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          id: "route-1",
          site_id: "site-1",
          route_version: 1,
          base_duration_seconds: 900,
          traversable: true,
          has_detection_fact: perceptionDetectionEnabled,
          created_at: "2026-10-22T00:00:00Z",
        }),
      });
      return;
    }
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(routeRecorded ? [{
        id: "route-1",
        site_id: "site-1",
        route_version: 1,
        base_duration_seconds: 900,
        traversable: true,
        has_detection_fact: perceptionDetectionEnabled,
        created_at: "2026-10-22T00:00:00Z",
      }] : []),
    });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites/site-2/routes", async (route) => {
    await route.fulfill({
      status: 409,
      contentType: "application/json",
      body: JSON.stringify({
        error: {
          code: "CROSS_SECT_ROUTE_PROVENANCE_UNSUPPORTED",
          message: "Routes require a canonical site source in this sect.",
          status: 409,
          request_id: "test-request",
          details: {},
          timestamp: "2026-10-22T00:00:00Z",
        },
      }),
    });
  });
  await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites/site-1/expeditions", async (route) => {
    const body = route.request().postDataJSON();
    expect(body.route_id).toBe("route-1");
    if (perceptionDetectionEnabled) {
      expect(body.detector_agent_id).toBe("agent-1");
    }
    submittedExpedition = {
      id: "expedition-1",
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
      route_id: "route-1",
      route_version: 1,
      detector_agent_id: perceptionDetectionEnabled ? "agent-1" : null,
      route_snapshot: {
        ruleset_version: "exploration_route_traversal_v1",
        route_id: "route-1",
        route_version: 1,
        base_duration_seconds: 900,
        group_policy: "slowest_traverser",
        scheduled_duration_seconds: 900,
        saved_duration_seconds: 0,
        scheduled_at: "2026-10-22T00:00:00Z",
        participants: [{
          agent_id: "agent-1",
          exploration_state: "missing",
          exploration_snapshot: null,
          effective_duration_seconds: 900,
          familiar_before: false,
        }],
      },
      traversal_status: "pending",
      traversal_expected_return_at: "2026-10-22T00:15:00Z",
      traversal_resolved_at: null,
      traversal_result: null,
      traversal_blockers: [],
      traversal_event_id: null,
      traversal_completed_at: null,
    };
    await route.fulfill({ status: 202, contentType: "application/json", body: JSON.stringify(submittedExpedition) });
  });

  await page.goto("/historical-sites");
  await page.getByText("Optional approach and detection", { exact: true }).click();
  await expect(page.getByRole("heading", { name: "Known approach" })).toBeVisible();
  if (perceptionDetectionEnabled) {
    await expect(page.getByText(/The server must validate an explicit canonical source/)).toBeVisible();
    await expect(page.getByLabel("Minimum pre-award Perception (0–100)")).toHaveCount(0);
    await page.getByLabel("Optional detection source").selectOption("hazard");
  }
  await page.getByRole("button", { name: "Record approach" }).click();
  await expect(page.getByLabel("Route for this expedition")).toBeVisible();
  await expect(page.getByText(/Confirmed site-origin record:/)).toHaveCount(0);
  await context.setOffline(true);
  await expect(page.getByLabel("Route for this expedition")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Submit expedition" })).toBeDisabled();
  await context.setOffline(false);
  await page.getByLabel("Route for this expedition").selectOption("route-1");
  if (perceptionDetectionEnabled) {
    await page.getByLabel("Perception investigator").selectOption("agent-1");
  }
  await page.getByText("Optional approach and detection", { exact: true }).click();
  await page.getByText("Optional approach and detection", { exact: true }).click();
  await expect(page.getByLabel("Route for this expedition")).toHaveValue("route-1");
  if (perceptionDetectionEnabled) {
    await expect(page.getByLabel("Perception investigator")).toHaveValue("agent-1");
  }
  await page.getByRole("button", { name: "Submit expedition" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Expedition submitted" })).toBeVisible();
  await expect(page.getByText(/Route traversal pending/)).toBeVisible();
  await expect(page.getByText("Recorded route traversal completed. Actual traversers: Elder Lin.")).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText("First-time on this route: Elder Lin. Previously familiar: none recorded.")).toBeVisible();
  await expect(page.getByText(/gained 1 Exploration \(0 to 1\)/)).toBeVisible();
  await expect(page.getByText(/detected the authored clue/)).toHaveCount(0);
  if (perceptionDetectionEnabled) {
    await expect(page.getByText(/Confirmed active passage hazard/)).toBeVisible();
    await expect(page.getByRole("link", { name: "View canonical detection source" }))
      .toHaveAttribute("href", "/story-chains/hazard-source-1");
  }
  await expect(page.getByRole("link", { name: "View traversal event" })).toHaveAttribute("href", "/story-chains/traversal-event-1");
  await context.setOffline(true);
  await expect(page.getByText("Recorded route traversal completed. Actual traversers: Elder Lin.")).toHaveCount(0);
  await expect(page.getByRole("link", { name: "View canonical detection source" })).toHaveCount(0);
  await expect(page.getByText(/Confirmed site-origin record:/)).toHaveCount(0);
  await context.setOffline(false);
  await page.setViewportSize({ width: 1280, height: 900 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
  ).toBe(true);
  await page.getByRole("button", { name: /archive ruin/i }).click();
  await expect(page.getByText(
    "This site is visible to your sect, but route traversal requires a canonical source in your sect.",
  )).toBeVisible();
  await expect(page.getByRole("button", { name: "Retry routes" })).toHaveCount(0);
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
        recovery_agent_id: "agent-2",
        member_agent_ids: ["agent-1", "agent-2"],
        strategy: "grouped",
        status: "resolved",
        resolution_status: "resolved",
        submitted_at: "2026-10-22T00:00:00Z",
        outcome: {
          success: true,
          summary: "The pair recovered the Ashen Leaf from the archive.",
          recovery_agent_id: "agent-2",
          recovery_investigation: {
            agent_id: "agent-2",
            status: "completed",
            evidence_artifact_ids: ["artifact-1"],
          },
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
  await expect(result).toContainText("Evidence investigator: Disciple Mei");
  await expect(result).toContainText("Elder Lin's recorded relationship score rose by 8; type remained neutral.");
  await expect(result).toContainText("Disciple Mei: neutral to friend.");
  await expect(result.getByRole("link", { name: "View relationship record" })).toHaveAttribute("href", "/story-chains/relationship-event-1");
  await expect(page.getByRole("link", { name: "View expedition consequence" })).toHaveAttribute("href", "/story-chains/expedition-event-1");
});

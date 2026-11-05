import { expect, test } from "@playwright/test";
import type { StoryIssue } from "../../lib/types";

const origins = ["http://127.0.0.1:3100", "http://localhost:3100"];
const sectId = "11111111-1111-4111-8111-111111111111";
const playerId = "22222222-2222-4222-8222-222222222222";
const eventId = "33333333-3333-4333-8333-333333333333";
const agentIds = [
  "44444444-4444-4444-8444-444444444444",
  "55555555-5555-4555-8555-555555555555",
  "66666666-6666-4666-8666-666666666666",
  "77777777-7777-4777-8777-777777777777",
  "88888888-8888-4888-8888-888888888888",
];

const agents = [
  { id: agentIds[0], sect_id: sectId, name: "Elder Ren", cultivation_stage: "foundation", loyalty: 0.9, qi_affinity: 0.8, traits: [{ role: "founding_elder", founding_order: 1 }], goals: [] },
  { id: agentIds[1], sect_id: sectId, name: "Mei of the Reed Hall", cultivation_stage: "breath_gathering", loyalty: 0.8, qi_affinity: 0.7, traits: [{ role: "disciple", founding_order: 2 }], goals: [] },
  { id: agentIds[2], sect_id: sectId, name: "Li Shen", cultivation_stage: "breath_gathering", loyalty: 0.7, qi_affinity: 0.6, traits: [{ role: "disciple", founding_order: 3 }], goals: [] },
  { id: agentIds[3], sect_id: sectId, name: "Lin Yue", cultivation_stage: "breath_gathering", loyalty: 0.75, qi_affinity: 0.65, traits: [{ role: "disciple", founding_order: 4 }], goals: [] },
  { id: agentIds[4], sect_id: sectId, name: "Bao Lin", cultivation_stage: "breath_gathering", loyalty: 0.72, qi_affinity: 0.62, traits: [{ role: "disciple", founding_order: 5 }], goals: [] },
];

const event = {
  id: eventId,
  sect_id: sectId,
  event_type: "sect_founded",
  severity: 0.45,
  occurred_at: "2026-10-27T09:00:00Z",
  participants: [
    { agent_id: agentIds[0], role: "witness" },
    { agent_id: agentIds[1], role: "target" },
  ],
  context: {
    system: "founding_era",
    chapter: 1,
    resolution_mode: "immediate",
    scene: "Elder Ren asks Mei to demonstrate the first form while the circle watches.",
    tension: "Mei wants room to try the movement her own way.",
    consequence: "The first lesson was entered into the founding record.",
    what_changed: "Mei began the first form with the elder watching.",
    why_it_matters: "The circle recorded its first shared lesson.",
    future_hook: "Will the elder answer Mei's question about the next form?",
    next_question: "What will Mei ask when the lesson ends?",
    response_options: [
      { kind: "stay_with_them", label: "Stay with Mei", description: "Give her room to try." },
      { kind: "ask_what_they_saw", label: "Ask what she noticed", description: "Hear her account." },
    ],
  },
};

const foundingRecapEvents = [
  event,
  ...Array.from({ length: 5 }, (_, index) => ({
    id: `99999999-9999-4999-8999-${String(index + 1).padStart(12, "0")}`,
    sect_id: sectId,
    event_type: "teaching_exchange",
    severity: 0.3,
    occurred_at: `2026-10-${String(index + 22).padStart(2, "0")}T09:00:00Z`,
    participants: [
      { agent_id: agentIds[(index + 1) % agentIds.length], role: "target" },
      { agent_id: agentIds[0], role: "witness" },
    ],
    context: {
      system: "founding_era",
      chapter: index + 2,
      resolution_mode: "immediate",
      future_hook: index === 4 ? "Will the circle carry its first lesson outward?" : undefined,
    },
  })),
];

const relationship = {
  id: "relationship-1",
  sect_id: sectId,
  source_agent_id: agentIds[0],
  target_agent_id: agentIds[1],
  relationship_event_id: eventId,
  interaction_kind: "shared_training",
  score_before: 20,
  score_after: 24,
  delta: 4,
  old_type: "neutral",
  new_type: "friendly",
  story_hook: "Their first lesson was recorded together.",
  occurred_at: event.occurred_at,
};

const chronicle = {
  id: "chronicle-1",
  event_id: eventId,
  sect_id: sectId,
  narrative: "Mei began the first form as Elder Ren watched. Their first exchange entered the founding record.",
  generation_mode: "deterministic_fallback",
  used_fallback: true,
  generated_at: "2026-10-27T09:10:00Z",
  event: { id: eventId, event_type: event.event_type, severity: event.severity, occurred_at: event.occurred_at },
};

const storyIssue: StoryIssue = {
  snapshot_id: "visual-story-issue-1",
  policy_version: "story-issue-v1",
  as_of_simulation_date: "2026-10-27",
  main_story: {
    thread_id: "visual-thread-1",
    status: "active",
    root_event_id: eventId,
    source_event_ids: [eventId],
    participant_ids: [agentIds[1], agentIds[2]],
    unresolved_question: "How will Mei and Li Shen respond to the recorded disagreement?",
    unresolved_consequence_event_id: eventId,
    latest_event_id: eventId,
    latest_event_type: "conflict",
    occurred_at: event.occurred_at,
  },
  secondary_stories: [],
  character_updates: [],
};

function makeVisualAgents(count: number) {
  return Array.from({ length: count }, (_, index) => agents[index] ?? {
    id: `visual-agent-${index}`,
    sect_id: sectId,
    name: `Visual Member ${index + 1}`,
    cultivation_stage: "breath_gathering",
    loyalty: 0.5,
    qi_affinity: 0.5,
    traits: [],
    goals: [],
  });
}

function makeStoryIssueForRoster(count: number) {
  const memberIds = makeVisualAgents(count).map((agent) => agent.id);
  const baseThread = storyIssue.main_story;
  if (!baseThread) throw new Error("Visual Story Issue fixture requires a main thread.");
  const representedIds = new Set([
    ...memberIds.slice(0, 2),
    ...Array.from({ length: 5 }, (_, index) => memberIds[(index + 2) % memberIds.length]),
  ]);
  const updateIds = memberIds.filter((agentId) => !representedIds.has(agentId)).slice(0, 8);
  return {
    ...storyIssue,
    main_story: {
      ...baseThread,
      root_event_id: "visual-root-main",
      source_event_ids: ["visual-root-main", "visual-latest-main"],
      participant_ids: memberIds.slice(0, 2),
      latest_event_id: "visual-latest-main",
    },
    secondary_stories: Array.from({ length: 5 }, (_, index) => ({
      ...baseThread,
      thread_id: `visual-thread-${index}`,
      root_event_id: `visual-root-${index}`,
      source_event_ids: [`visual-root-${index}`, `visual-latest-${index}`],
      participant_ids: [memberIds[(index + 2) % memberIds.length]],
      latest_event_id: `visual-latest-${index}`,
    })),
    character_updates: updateIds.map((agentId, index) => ({
      agent_id: agentId,
      source_event_id: `visual-update-event-${index}`,
      occurred_at: `2026-10-${String(20 + index).padStart(2, "0")}T09:00:00Z`,
    })),
  };
}

const memoryInterpretation = {
  concept_key: "sect_memory",
  status: "none",
  selected_key: null,
  candidates: [],
  evaluated_at: "2026-10-27T09:00:00Z",
  schema_version: 1,
};

const evolution = {
  sect_id: sectId,
  mastery_states: [],
  identity_summary: {
    dominant_masteries: [],
    composite_identity: null,
    stage: "emerging",
    identity_name: null,
    tradition_score: 0,
    support_masteries: [],
    tradition_scores: {},
    mastery_focus_tier: "individual",
    memory_interpretation: memoryInterpretation,
  },
  identity_trend: {
    direction: "stable",
    headline: "No sustained identity pattern is recorded yet.",
    source: "canonical_events",
    stage: "emerging",
    latest_event_at: event.occurred_at,
  },
  recent_discoveries: [],
  recent_identity_events: [],
};

const snapshots = [{
  id: "snapshot-spring-1",
  year: 1,
  season: "spring",
  sect_records: [{
    sect_id: sectId,
    sect_name: "Cloud Peak Sect",
    tier: "mortal",
    accumulated_prestige: 0,
    dominant_masteries: [],
    active_traditions: [],
    landmarks_controlled: 0,
    tournaments_won: 0,
    ruins_conquered: 0,
    treaties_fulfilled: 0,
    feuds_won: 0,
    historical_title: "A Young Record",
    seasonal_legacy_summary: "The first season entered the archive.",
  }],
  landmark_influence_maps: [],
  major_milestone_headlines: ["The founding lesson was recorded"],
  realm_chronicle: "A young sect began its first season.",
  created_at: "2026-10-27T09:10:00Z",
}];

const site = {
  id: "site-1",
  source_event_id: eventId,
  site_kind: "archive_ruin",
  source_subject_id: "subject-1",
  origin_family: "discovery",
  region_id: "region-1",
  origin_sect_id: sectId,
  visibility_scope: "private",
  lifecycle_state: "ruined",
  version: 1,
  last_transition_event_id: null,
  has_resolution_profile: true,
  created_at: event.occurred_at,
};

const screens = [
  { id: "arrival", path: "/", arrival: true, heading: "Your sect has a roof, a gate, and five names." },
  { id: "today-founding", path: "/", arrival: false, heading: "What happened today?" },
  { id: "today-returning", path: "/", arrival: false, heading: "What Moved the Sect in the Living Mountains" },
  { id: "today-founding-recap", path: "/", arrival: false, heading: "What these people carried forward" },
  { id: "chronicle", path: "/chronicles", arrival: false, heading: "What the Day Gathered" },
  { id: "people", path: "/agents", arrival: false, heading: "People of the Sect" },
  { id: "profile", path: `/agents/${agentIds[1]}`, arrival: false, heading: "Mei of the Reed Hall" },
  { id: "relationships", path: "/relationships", arrival: false, heading: "Sect Relationships" },
  { id: "identity", path: "/sect/evolution", arrival: false, heading: "How the Sect Becomes Itself" },
  { id: "archive", path: "/archive", arrival: false, heading: "The Living Timeline" },
  { id: "decisions", path: "/decisions", arrival: false, heading: "Daily Decisions" },
  { id: "diplomacy", path: "/diplomacy", arrival: false, heading: "Treaties" },
  { id: "settings", path: "/settings", arrival: false, heading: "Keeper's Settings" },
  { id: "notifications", path: "/notifications", arrival: false, heading: "Notifications" },
  { id: "historical-sites", path: "/historical-sites", arrival: false, heading: "Recorded Sites" },
] as const;

const viewports = [
  { name: "390x844", width: 390, height: 844 },
  { name: "768x1024", width: 768, height: 1024 },
  { name: "1280x900", width: 1280, height: 900 },
] as const;

function response(body: unknown, status = 200) {
  return { status, contentType: "application/json", body: JSON.stringify(body) };
}

async function installStableSession(
  page: import("@playwright/test").Page,
  arrival: boolean,
  foundingRecap = false,
  founding = false,
  rosterSize = agents.length,
  storyIssueFixture = storyIssue,
) {
  await page.context().addCookies(origins.flatMap((url) => [
    { name: "wuxia_access_token", value: "visual-test-token", url },
    { name: "wuxia_csrf_token", value: "visual-test-csrf", url },
  ]));
  await page.addInitScript(() => {
    localStorage.setItem("wuxia_theme", "light");
    localStorage.setItem("wuxia_guide_dismissed", "true");
  });
  await page.clock.install({ time: new Date("2026-10-28T12:00:00Z") });
  await page.emulateMedia({ colorScheme: "light", reducedMotion: "reduce" });

  await page.route("**/api/backend/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/api/v1/player")) {
      await route.fulfill(response({
        id: playerId,
        username: "keeper",
        email: "keeper@example.test",
        arrival_letter_completed_at: arrival ? null : "2026-10-27T08:00:00Z",
        sects: [{
          id: sectId,
          name: "Cloud Peak Sect",
          tier: "mortal",
          sect_age: arrival || founding ? 1 : 20,
          chronicle_day: arrival || founding ? 1 : 20,
          momentum_current: 72,
          momentum_cap: 100,
          identity_summary: { identity_name: null, stage: "emerging" },
          identity_trend: { direction: "stable", headline: "No sustained identity pattern is recorded yet.", stage: "emerging" },
        }],
      }));
    } else if (path.endsWith("/api/v1/notifications/summary")) {
      await route.fulfill(response({ unread_count: 1 }));
    } else if (path.endsWith("/api/v1/notifications")) {
      await route.fulfill(response([{
        notification_id: "notice-1",
        event_id: eventId,
        sect_name: "Cloud Peak Sect",
        occurred_at: event.occurred_at,
        notification_kind: "relationship_change",
        headline: "Mei's first lesson was recorded",
        summary: "The event record names Mei and Elder Ren.",
        acknowledged_at: null,
        dismissed_at: null,
        unread: true,
      }]));
    } else if (path.endsWith("/api/v1/agents")) {
      await route.fulfill(response(makeVisualAgents(rosterSize)));
    } else if (path.includes("/api/v1/agents/") && path.endsWith("/memories")) {
      await route.fulfill(response([{
        id: "memory-1",
        agent_id: agentIds[1],
        summary: "I practiced the first form with Elder Ren.",
        memory_type: "training",
        importance: 0.6,
        emotional_weight: 0.4,
        event_id: eventId,
        source_event_id: eventId,
        created_at: event.occurred_at,
      }]));
    } else if (path.endsWith("/api/v1/events")) {
      await route.fulfill(response(foundingRecap ? foundingRecapEvents : [event]));
    } else if (path.endsWith("/api/v1/chronicle")) {
      await route.fulfill(response([chronicle]));
    } else if (path.endsWith("/api/v1/daily-chronicles")) {
      await route.fulfill(response([]));
    } else if (path.endsWith("/api/v1/relationships/history")) {
      await route.fulfill(response([relationship]));
    } else if (path.endsWith("/api/v1/sect-actions/active")) {
      await route.fulfill(response([]));
    } else if (path.endsWith("/api/v1/sects/culture")) {
      await route.fulfill(response(null));
    } else if (path.endsWith(`/api/v1/sects/${sectId}/terms`)) {
      await route.fulfill(response({ sect_id: sectId, pack_key: null, pack_version: null, terms: {} }));
    } else if (path.endsWith(`/api/v1/sects/${sectId}/evolution`)) {
      await route.fulfill(response(evolution));
    } else if (path.endsWith(`/api/v1/sects/${sectId}/story-issue`)) {
      await route.fulfill(response(storyIssueFixture));
    } else if (path.endsWith(`/api/v1/sects/${sectId}/historical-sites`)) {
      await route.fulfill(response([site]));
    } else if (path.endsWith(`/api/v1/sects/${sectId}/expeditions`)) {
      await route.fulfill(response([]));
    } else if (path.endsWith("/api/v1/archive/snapshots")) {
      await route.fulfill(response(snapshots));
    } else if (path.endsWith("/api/v1/archive/epoch-summary")) {
      await route.fulfill(response({
        start_year: 1,
        end_year: 1,
        total_snapshots: 1,
        dominant_realm_sects: ["Cloud Peak Sect"],
        total_tournaments_held: 0,
        total_ruins_conquered: 0,
        epoch_narrative: "The first season entered the realm record.",
      }));
    } else if (path.endsWith(`/api/v1/sects/${sectId}/public-dossier`)) {
      await route.fulfill(response({
        sect_id: sectId,
        sect_name: "Cloud Peak Sect",
        tradition_stage: "emerging",
        historical_title: "A Young Record",
        world_reputation_summary: "No public reputation summary is recorded yet.",
      }));
    } else if (path.endsWith("/api/v1/diplomacy/treaties")) {
      await route.fulfill(response([]));
    } else if (path.endsWith("/api/v1/diplomacy/landmarks")) {
      await route.fulfill(response([]));
    } else if (path.endsWith("/api/v1/diplomacy/rivals")) {
      await route.fulfill(response([]));
    } else if (path.endsWith("/api/v1/realm/world-feed")) {
      await route.fulfill(response([]));
    } else {
      await route.fulfill(response([]));
    }
  });
}

test("Story Issue DOM remains bounded at 5, 50, and 500 members", async ({ page, context }) => {
  for (const rosterSize of [5, 50, 500]) {
    const scenario = await context.newPage();
    await scenario.setViewportSize({ width: 390, height: 844 });
    await installStableSession(
      scenario,
      false,
      false,
      false,
      rosterSize,
      makeStoryIssueForRoster(rosterSize),
    );
    await scenario.goto("/");
    await expect(scenario.locator("[data-testid='story-issue-secondary'] > li")).toHaveCount(5);
    await expect(scenario.getByTestId("story-issue-updates").getByRole("listitem")).toHaveCount(rosterSize === 5 ? 0 : 8);
    const updateAgentLinks = await scenario
      .locator("[data-testid='story-issue-updates'] a[href^='/agents/']")
      .evaluateAll((links) => links.map((link) => (link as HTMLAnchorElement).href));
    expect(new Set(updateAgentLinks).size).toBe(updateAgentLinks.length);
    await expect(scenario.locator("[data-testid='story-issue-main']")).toHaveCount(1);
    expect(await scenario.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await scenario.close();
  }
});

for (const screen of screens) {
  for (const viewport of viewports) {
    test(`${screen.id} renders consistently at ${viewport.name}`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await installStableSession(page, screen.arrival, screen.id === "today-founding-recap", screen.id === "today-founding");
      await page.goto(screen.path);
      await expect(page.getByRole("main")).toHaveCount(1);
      const readiness = screen.id === "diplomacy"
        ? page.getByRole("button", { name: /Treaties/ })
        : page.getByRole("heading", { name: screen.heading }).first();
      await expect(readiness).toBeVisible();
      expect(await page.evaluate(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches)).toBe(true);
      if (screen.id === "archive") {
        await expect(page.getByText("A Young Record", { exact: true })).toBeVisible();
      }
      await page.evaluate(async () => { await document.fonts.ready; });
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(viewport.width);
      await expect(page).toHaveScreenshot(`${screen.id}-${viewport.name}.png`, { fullPage: false });
      const panelCaptureStyle = screen.id === "today-founding" || screen.id === "today-founding-recap"
        ? await page.addStyleTag({ content: 'header.sticky, nav[aria-label="Mobile Navigation"] { visibility: hidden !important; }' })
        : null;
      if (screen.id === "today-founding-recap") {
        await expect(page.getByRole("region", { name: "Founding record summary" }))
          .toHaveScreenshot(`today-founding-recap-panel-${viewport.name}.png`);
      }
      if (screen.id === "today-founding") {
        await expect(page.locator("#today-response"))
          .toHaveScreenshot(`today-founding-response-panel-${viewport.name}.png`);
      }
      await panelCaptureStyle?.evaluate((element) => element.parentNode?.removeChild(element));
    });
  }
}

for (const theme of ["light", "dark"]) {
  for (const route of ["arrival", "decisions", "notifications"]) {
    test(`${route} ink text meets AA contrast in ${theme} theme`, async ({ page }) => {
      await page.setViewportSize({ width: 390, height: 844 });
      await installStableSession(page, route === "arrival");
      await page.goto(route === "arrival" ? "/" : `/${route}`);
      await expect(page.locator(".ink-surface").first()).toBeVisible();
      const results = await page.evaluate((selectedTheme) => {
        document.documentElement.dataset.theme = selectedTheme;
        type Color = [number, number, number, number];
        const parseColor = (value: string): Color => {
          const channels = value.match(/[\d.]+/g)?.map(Number) || [];
          return [channels[0] || 0, channels[1] || 0, channels[2] || 0, channels[3] ?? 1];
        };
        const over = (foreground: Color, background: Color): Color => [
          foreground[0] * foreground[3] + background[0] * (1 - foreground[3]),
          foreground[1] * foreground[3] + background[1] * (1 - foreground[3]),
          foreground[2] * foreground[3] + background[2] * (1 - foreground[3]),
          1,
        ];
        const luminance = (color: Color) => {
          const linear = color.slice(0, 3).map((channel) => {
            const normalized = channel / 255;
            return normalized <= 0.04045 ? normalized / 12.92 : ((normalized + 0.055) / 1.055) ** 2.4;
          });
          return linear[0] * 0.2126 + linear[1] * 0.7152 + linear[2] * 0.0722;
        };
        return [...document.querySelectorAll<HTMLElement>(".ink-surface h1, .ink-surface h2, .ink-surface h3, .ink-surface p, .ink-surface a, .ink-surface button")]
          .filter((element) => element.getClientRects().length && element.textContent?.trim() && !element.matches(":disabled"))
          .map((element) => {
            const ancestors: HTMLElement[] = [];
            for (let ancestor: HTMLElement | null = element; ancestor; ancestor = ancestor.parentElement) ancestors.unshift(ancestor);
            let backgrounds: Color[] = [[255, 255, 255, 1]];
            for (const ancestor of ancestors) {
              const style = getComputedStyle(ancestor);
              backgrounds = backgrounds.map((background) => over(parseColor(style.backgroundColor), background));
              const stops = [...style.backgroundImage.matchAll(/rgba?\([^)]+\)/g)].map((match) => parseColor(match[0]));
              if (stops.length) backgrounds = backgrounds.flatMap((background) => stops.map((stop) => over(stop, background)));
            }
            const style = getComputedStyle(element);
            const ratios = backgrounds.map((background) => {
              const foregroundLuminance = luminance(over(parseColor(style.color), background));
              const backgroundLuminance = luminance(background);
              return (Math.max(foregroundLuminance, backgroundLuminance) + 0.05) / (Math.min(foregroundLuminance, backgroundLuminance) + 0.05);
            });
            const large = parseFloat(style.fontSize) >= 24 || (parseFloat(style.fontSize) >= 18.66 && Number(style.fontWeight) >= 700);
            return { label: element.textContent?.trim().slice(0, 80), ratio: Math.min(...ratios), minimum: large ? 3 : 4.5 };
          });
      }, theme);
      expect(results.length).toBeGreaterThan(0);
      for (const result of results) expect(result.ratio, result.label).toBeGreaterThanOrEqual(result.minimum);
    });
  }
}

test("reduced motion suppresses continuous animation and transitions", async ({ page }) => {
  await installStableSession(page, false);
  await page.goto("/notifications");
  const pulse = page.locator(".animate-ping").first();
  const transition = page.locator(".transition-colors").first();
  await expect(pulse).toHaveCount(1);
  await expect(transition).toHaveCount(1);

  const motionStyles = await page.evaluate(() => {
    const pulseElement = document.querySelector(".animate-ping");
    const transitionElement = document.querySelector(".transition-colors");
    if (!pulseElement || !transitionElement) return null;
    const pulseStyle = window.getComputedStyle(pulseElement);
    const transitionStyle = window.getComputedStyle(transitionElement);
    return {
      reduceRequested: window.matchMedia("(prefers-reduced-motion: reduce)").matches,
      animationDuration: pulseStyle.animationDuration,
      animationIterationCount: pulseStyle.animationIterationCount,
      transitionDuration: transitionStyle.transitionDuration,
      scrollBehavior: window.getComputedStyle(document.documentElement).scrollBehavior,
    };
  });
  expect(motionStyles).not.toBeNull();
  if (!motionStyles) return;
  const seconds = (value: string) => {
    const duration = Number.parseFloat(value);
    return value.endsWith("ms") ? duration / 1000 : duration;
  };
  expect(motionStyles.reduceRequested).toBe(true);
  expect(seconds(motionStyles.animationDuration)).toBeLessThanOrEqual(0.00001);
  expect(motionStyles.animationIterationCount).toBe("1");
  expect(seconds(motionStyles.transitionDuration)).toBeLessThanOrEqual(0.00001);
  expect(motionStyles.scrollBehavior).toBe("auto");
});

test("keyboard activates Archive tabs and opens the treaty proposal dialog", async ({ page }) => {
  await installStableSession(page, false);
  await page.goto("/archive");
  const dossierTab = page.getByRole("button", { name: /Public Sect Dossier & Legacy/ });
  await dossierTab.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Long-Term Sect Milestones" })).toBeVisible();

  await page.goto("/diplomacy");
  const proposeButton = page.getByRole("button", { name: "Propose Diplomatic Treaty" });
  await proposeButton.focus();
  await page.keyboard.press("Enter");
  const proposalDialog = page.getByRole("dialog", { name: "Draft Diplomatic Treaty" });
  await expect(proposalDialog).toBeVisible();
  const closeDialogButton = proposalDialog.getByRole("button", { name: "Close treaty proposal" });
  const targetSectSelect = proposalDialog.getByRole("combobox").first();
  const dispatchButton = proposalDialog.getByRole("button", { name: "Seal & Dispatch Treaty" });
  await expect(closeDialogButton).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(targetSectSelect).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(closeDialogButton).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(dispatchButton).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(proposalDialog).toHaveCount(0);
  await expect(proposeButton).toBeFocused();
});

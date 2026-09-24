import { expect, test } from "@playwright/test";
import type { BrowserContext, Page } from "@playwright/test";

const localOrigins = [
  "http://127.0.0.1:3000",
  "http://localhost:3000",
  "http://127.0.0.1:13000",
  "http://localhost:13000",
];

async function seedSession(page: Page, context: BrowserContext, sectAge = 1) {
  await context.addCookies(
    localOrigins.flatMap((url) => [
      { name: "wuxia_access_token", value: "access-token", url },
      { name: "wuxia_csrf_token", value: "csrf-test-token", url },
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
        arrival_letter_completed_at: "2026-09-01T00:00:00Z",
        sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "sky", sect_age: sectAge, momentum_current: 72, momentum_cap: 100 }],
      }),
    });
  });
  await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: 0 }) });
  });
  await page.route("**/api/backend/api/v1/notifications", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
  });
}

test.describe("Alpha route smoke", () => {
  test("Today exposes the chronicle entry point", async ({ page, context }) => {
    await context.addCookies(
      localOrigins.flatMap((url) => [
        { name: "wuxia_access_token", value: "access-token", url },
        { name: "wuxia_csrf_token", value: "csrf-test-token", url },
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
          sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "sky", sect_age: 1, momentum_current: 72, momentum_cap: 100 }],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: 0 }) });
    });
    await page.route("**/api/backend/api/v1/notifications", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "event-founding-1",
            sect_id: "sect-1",
            event_type: "sect_founded",
            context: {
              scene: "The founding members met by the mountain gate.",
              tension: "The disciples are uncertain what path the sect will take.",
              story_hook: "Who will step forward first?",
              consequence: "The first step was taken together.",
              response_options: [
                { kind: "stay_with_them", label: "Stay with them", description: "Quietly observe." },
                { kind: "ask_what_they_saw", label: "Ask what they saw", description: "Inquire gently." },
                { kind: "invite_them_to_speak", label: "Invite them to speak", description: "Open the floor." },
              ],
            },
            participants: [{ agent_id: "agent-2", role: "disciple" }],
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([
        { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ role: "founding_elder" }], goals: [{ description: "Guide the disciples." }] },
        { id: "agent-2", sect_id: "sect-1", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [], goals: [{ description: "Learn the forms." }] },
      ]) });
    });
    await page.route("**/api/backend/api/v1/player/onboarding/arrival-letter", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ completed_at: "2026-09-01T00:00:00Z" }) });
    });

    await page.goto("/");
    await expect(page.getByText("Arrival Letter")).toBeVisible();
    await expect(page.getByRole("button", { name: "Enter Today" })).toBeVisible();
    await page.getByRole("button", { name: "Enter Today" }).click();

    await expect(page.getByRole("heading", { name: "What happened today?" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Choose Disciple to Train" })).toBeVisible();
    await expect(page.getByText(/How will you guide the training|How will you meet them/)).toBeVisible();
    await expect(page.getByRole("button", { name: /Stay with them/ })).toBeVisible();
    await expect(page.getByRole("button", { name: /Ask what they saw/ })).toBeVisible();
    await expect(page.getByRole("button", { name: /Invite them to speak/ })).toBeVisible();
    await expect(page.getByText(/People in today.s account|Founding Circle/)).toBeVisible();
    await expect(page.getByText("Founding Chapter 1/6").first()).toBeVisible();
    await expect(page.getByText("Momentum", { exact: true })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "People" }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: /Diplomacy/i })).toHaveCount(0);
    await expect(page.getByRole("link", { name: /Operations/i })).toHaveCount(0);
    await expect(page.getByRole("link", { name: /Story Threads/i })).toHaveCount(0);
    await expect(page.getByText("Emerging Sect DNA")).toHaveCount(0);
    await expect(page.getByText("Daily Decisions")).toHaveCount(0);
  });

  test("Day 1 deep links remain brief until their chapter arrives", async ({ page, context }) => {
    await seedSession(page, context, 1);

    await page.goto("/decisions");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toBeVisible();
    await expect(page.getByText("Required Milestone")).toBeVisible();
    await expect(page.getByText("Completion of Founding Chapter 6")).toBeVisible();
    await expect(page.getByText("Fund Sword Hall")).toHaveCount(0);

    await page.goto("/sect/evolution");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toBeVisible();
    await expect(page.getByText("Required Milestone")).toBeVisible();

    await page.goto("/diplomacy");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toBeVisible();
    await expect(page.getByText("Required Milestone")).toBeVisible();
  });

  test("navigation milestone gating covers Chapter 3 and completed-founding player", async ({ page, context }) => {
    // 1. Chapter 3 player
    await seedSession(page, context, 1);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "ev-1", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { system: "founding_era", resolution_mode: "immediate", what_changed: "Ch 1 done" }, occurred_at: "2026-09-01T00:00:00Z" },
          { id: "ev-2", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { system: "founding_era", resolution_mode: "immediate", what_changed: "Ch 2 done" }, occurred_at: "2026-09-01T00:01:00Z" },
        ]),
      });
    });
    await page.goto("/");
    await expect(page.getByText("Founding Progress")).toBeVisible();
    await expect(page.getByText("Ch. 3/6")).toBeVisible();

    // 2. Completed founding player
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "ev-1", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { system: "founding_era", resolution_mode: "immediate" }, occurred_at: "2026-09-01T00:00:00Z" },
          { id: "ev-2", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { system: "founding_era", resolution_mode: "immediate" }, occurred_at: "2026-09-01T00:01:00Z" },
          { id: "ev-3", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { system: "founding_era", resolution_mode: "immediate" }, occurred_at: "2026-09-01T00:02:00Z" },
          { id: "ev-4", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { system: "founding_era", resolution_mode: "immediate" }, occurred_at: "2026-09-01T00:03:00Z" },
          { id: "ev-5", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { system: "founding_era", resolution_mode: "immediate" }, occurred_at: "2026-09-01T00:04:00Z" },
          { id: "ev-6", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { system: "founding_era", resolution_mode: "immediate" }, occurred_at: "2026-09-01T00:05:00Z" },
        ]),
      });
    });
    await page.goto("/");
    await expect(page.getByRole("link", { name: "Decisions" }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: "Story Threads" }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: "Sect & Traditions" }).first()).toBeVisible();
  });

  test("Day 3 shows People bonds and hides the social destination", async ({ page, context }) => {
    await seedSession(page, context, 3);

    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ role: "founding_elder" }], goals: [{ description: "Keep the old teaching available." }] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [], goals: [{ description: "Learn the old teaching." }] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "rel-1", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-1", interaction_kind: "teaching_exchange", score_before: 24, score_after: 42, delta: 18, old_type: "distant", new_type: "respectful", story_hook: "The lesson created a moment neither could forget.", occurred_at: "2026-09-06T08:00:00Z" },
        ]),
      });
    });

    await page.goto("/agents");
    await expect(page.getByRole("heading", { name: "People of the Sect" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Lineage Tree" })).toBeVisible();
    await expect(page.getByText(/Founders & Elders/)).toBeVisible();
    await expect(page.getByRole("link", { name: /Elder Ren/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /Social & Gossip/i })).toHaveCount(0);
  });

  test("agent profile surfaces milestone summaries and notifications fan-out", async ({ page, context }) => {
    await context.addCookies(
      localOrigins.flatMap((url) => [
        { name: "wuxia_access_token", value: "access-token", url },
        { name: "wuxia_csrf_token", value: "csrf-test-token", url },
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
          sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "sky", sect_age: 3, momentum_current: 72, momentum_cap: 100 }],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: 1 }) });
    });
    await page.route("**/api/backend/api/v1/notifications**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            event_id: "notify-1",
            sect_name: "Cloud Peak Sect",
            occurred_at: "2026-09-06T08:00:00Z",
            notification_kind: "relationship_consequence",
            headline: "A promise between disciples begins to alter the sect.",
            summary: "When Elder Ren spoke to Mei, the sect felt the first social consequence of a private vow.",
            unread: true,
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ role: "founding_elder" }], goals: [{ description: "Guide the disciples." }] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [], goals: [{ description: "Learn the forms." }] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "event-1",
            sect_id: "sect-1",
            event_type: "teaching_exchange",
            occurred_at: "2026-09-06T08:00:00Z",
            context: {
              scene: "Elder Ren stayed after the lesson and offered a personal promise.",
              consequence: "The vow became a private promise with visible social consequences for the sect.",
              next_question: "What will Mei do with that promise now?",
              summary: "A promise between disciples changed the tone of the hall.",
            },
            participants: [{ agent_id: "agent-1", role: "mentor" }, { agent_id: "agent-2", role: "disciple" }],
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "rel-1", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-1", interaction_kind: "teaching_exchange", score_before: 24, score_after: 42, delta: 18, old_type: "distant", new_type: "respectful", story_hook: "The lesson created a moment neither could forget.", occurred_at: "2026-09-06T08:00:00Z" },
        ]),
      });
    });

    await page.goto("/agents/agent-1");
    await expect(page.getByText("Milestone Summary")).toBeVisible();
    await expect(page.getByText("A promise between disciples changed the tone of the hall.")).toBeVisible();

    await page.goto("/notifications");
    await expect(page.getByText("Consequence loop")).toBeVisible();
    await expect(page.getByRole("heading", { name: "A promise between disciples begins to alter the sect." }).first()).toBeVisible();
  });

  test("Day 10 exposes Annals as a living archive and keeps sect history hidden", async ({ page, context }) => {
    await seedSession(page, context, 10);

    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "snapshot-1",
          year: 1,
          season: "spring",
          sect_records: [{ sect_id: "sect-1", sect_name: "Cloud Peak Sect", tier: "sky", accumulated_prestige: 120.0, dominant_masteries: ["scholar"], active_traditions: ["The Listening Tradition"], landmarks_controlled: 1, tournaments_won: 1, ruins_conquered: 1, treaties_fulfilled: 1, feuds_won: 0, historical_title: "The Listening Tradition", seasonal_legacy_summary: "The sect remembered its first difficult teaching and carried it into the next season.", }],
          landmark_influence_maps: [],
          major_milestone_headlines: ["The first archive passage was read aloud to the entire hall."],
          realm_chronicle: "The first spring did not end in a ledger. It ended in memory, witness, and the names people carried forward.",
          created_at: "2026-09-14T00:00:00Z",
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          start_year: 1,
          end_year: 1,
          total_snapshots: 1,
          dominant_realm_sects: ["Cloud Peak Sect"],
          total_tournaments_held: 1,
          total_ruins_conquered: 1,
          epoch_narrative: "The first years were remembered as a period of listening, testimony, and repeated teaching.",
        }),
      });
    });

    await page.goto("/archive");
    await expect(page.getByRole("heading", { name: "Annals of the Living Realm" })).toBeVisible();
    await expect(page.getByText("Major Historical Turning Points")).toBeVisible();
    await expect(page.getByText("What the sects became")).toBeVisible();
    await expect(page.getByRole("link", { name: "Annals" }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: /Sect & Traditions/i })).toHaveCount(0);
  });

  test("Day 20 exposes Sect history as a narrative interpretation surface", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/sects/**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          mastery_states: [{ kind: "scholar", score: 60, stage: "tradition", evolution_tier: "tradition" }],
          identity_summary: { dominant_masteries: ["scholar"], composite_identity: null, stage: "tradition", identity_name: "The Listening Tradition", tradition_score: 60, support_masteries: [], tradition_scores: { scholar: 60 }, mastery_focus_tier: "tradition" },
          identity_trend: { direction: "rising", headline: "The sect remembers every difficult lesson as a source of its custom.", source: "identity_event", stage: "tradition", latest_event_at: "2026-09-06T08:00:00Z" },
          recent_discoveries: [],
          recent_identity_events: [],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          sect_name: "Cloud Peak Sect",
          tier: "sky",
          specialization: "balanced",
          historical_title: "Emerging Local Sect",
          identity_name: "The Listening Tradition",
          tradition_stage: "tradition",
          accumulated_prestige: 120,
          dominant_masteries: ["scholar"],
          active_traditions: ["The Listening Tradition"],
          active_treaties_count: 0,
          landmarks_controlled_count: 0,
          ruins_conquered_count: 0,
          tournaments_won_count: 0,
          feuds_won_count: 0,
          legacy_milestones: ["The Listening Tradition first entered the record."],
          alliance_rivalry_summary: "The sect is beginning to be recognized by neighboring halls.",
          world_reputation_summary: "A young sect with a tradition still taking shape.",
          long_horizon_recall_references: [],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([]),
      });
    });

    await page.goto("/sect");
    await expect(page.getByRole("heading", { name: "Cloud Peak Sect" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "The Sect's Present Attention" })).toBeVisible();
    await expect(page.getByText("Emergent Identity")).toBeVisible();
    await expect(page.getByRole("heading", { name: "The Listening Tradition" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Mastery Ladder", exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: /Sect & Traditions/i }).first()).toBeVisible();
  });

  test("Sect evolution surfaces identity trajectory, lineage progression, and progression signage", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/sects/**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          mastery_states: [
            { kind: "sword", score: 85, stage: "school", evolution_tier: "school" },
            { kind: "scholar", score: 45, stage: "hall", evolution_tier: "hall" },
          ],
          identity_summary: {
            dominant_masteries: ["sword"],
            composite_identity: null,
            stage: "school",
            identity_name: "The Iron Gale School",
            tradition_score: 85,
            support_masteries: ["scholar"],
            tradition_scores: { sword: 85, scholar: 45 },
            mastery_focus_tier: "school",
          },
          identity_trend: {
            direction: "rising",
            headline: "The sword halls echo with martial discipline, forging a focused lineage.",
            source: "identity_event",
            stage: "school",
            latest_event_at: "2026-09-06T08:00:00Z",
          },
          recent_discoveries: [
            {
              event_id: "disc-1",
              occurred_at: "2026-09-06T08:00:00Z",
              stage: "school",
              prior_stage: "hall",
              discovery_type: "school_ascension",
              is_drift: false,
              mastery: "sword",
              identity_name: "The Iron Gale School",
              tradition_score: 85,
              mastery_tier: "school",
              summary: "The sect manifested the Iron Gale School through martial focus.",
            },
          ],
          recent_identity_events: [],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ role: "founding_elder" }], goals: [{ description: "Guide the disciples." }] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [], goals: [{ description: "Master the sword forms." }] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([]),
      });
    });

    await page.goto("/sect/evolution");
    await expect(page.getByRole("heading", { name: "How the Sect Becomes Itself" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "The Iron Gale School" }).first()).toBeVisible();
    await expect(page.getByRole("heading", { name: "Sect Trajectory & Historical Momentum" })).toBeVisible();
    await expect(page.getByText("Dominant Dao Paths")).toBeVisible();
    await expect(page.getByText("Sword", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Lineage & School Progression" })).toBeVisible();
    await expect(page.getByText("Sword Tradition", { exact: true })).toBeVisible();
    await expect(page.getByText("Identity Signage")).toBeVisible();
    await expect(page.getByText("Sect Tone & Atmosphere")).toBeVisible();
  });

  test("Founding response becomes the day's consequence", async ({ page, context }) => {
    await seedSession(page, context, 1);
    let actionResolved = false;

    await page.route("**/api/backend/api/v1/events**", async (route) => {
      const events = actionResolved
        ? [{
            id: "event-founding-2",
            sect_id: "sect-1",
            event_type: "founding_scene",
            context: {
              chapter: 2,
              system: "founding_era",
              resolution_mode: "founding_scene",
              scene: "The disciple and elder waited at the gate.",
              next_question: "What will the sect say next?",
            },
            participants: [
              { agent_id: "agent-1", role: "witness" },
              { agent_id: "agent-2", role: "target" },
            ],
          }]
        : [{
            id: "event-founding-1",
            sect_id: "sect-1",
            event_type: "sect_founded",
            context: {
              scene: "The founding members met by the mountain gate.",
              tension: "The disciples are uncertain what path the sect will take.",
              story_hook: "Who will step forward first?",
              consequence: "The first step was taken together.",
              response_options: [
                { kind: "stay_with_them", label: "Stay with them", description: "Quietly observe." },
                { kind: "ask_what_they_saw", label: "Ask what they saw", description: "Inquire gently." },
                { kind: "invite_them_to_speak", label: "Invite them to speak", description: "Open the floor." },
              ],
            },
            participants: [{ agent_id: "agent-2", role: "disciple" }],
          }];
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(events),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ role: "founding_elder" }], goals: [{ description: "Guide the disciples." }] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [], goals: [{ description: "Learn the forms." }] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/sect-actions**", async (route) => {
      actionResolved = true;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          action: "train_disciple",
          applied: true,
          consequence: "The chosen disciple stayed after the others left.",
          relationship_consequence: "The disciple and elder now carry this moment between them.",
        }),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/");
    if (await page.getByRole("button", { name: "Enter Today" }).isVisible()) {
      await page.getByRole("button", { name: "Enter Today" }).click();
    }
    await page.getByRole("button", { name: /Select this disciple|Choose this person/ }).first().click();
    await page.getByRole("button", { name: /Ask what they saw/ }).click();
    await expect(page.getByRole("button", { name: /Train Mei|Ask/ }).last()).toBeVisible();
    await page.getByRole("button", { name: /Train Mei|Ask/ }).last().click();
    await expect(page.getByRole("article").getByText("The chosen disciple stayed after the others left.").first()).toBeVisible();
    await expect(page.getByText("The disciple and elder now carry this moment between them.").first()).toBeVisible();
    await expect(page.getByText("Freshly entered into the founding record")).toBeVisible();
    await expect(page.getByText("What changed today")).toBeVisible();
    await expect(page.getByText("What happens next")).toBeVisible();
    await expect(page.getByText("Founding Chapter 2/6").first()).toBeVisible();
    await expect(page.getByRole("heading", { name: /Chapter Consequence/ }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: /Proceed to Chapter|Enter the Living Realm/ })).toBeVisible();
  });

  test("People dossier links timeline and current thread directly to story chains", async ({ page, context }) => {
    await seedSession(page, context, 3);

    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ role: "founding_elder" }], goals: [{ description: "Guide disciples." }] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [], goals: [{ description: "Learn forms." }] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "event-chain-101",
            sect_id: "sect-1",
            event_type: "teaching_breakthrough",
            severity: 0.7,
            occurred_at: "2026-09-06T08:00:00Z",
            context: {
              scene: "Elder Ren demonstrated the third breath movement.",
              consequence: "Mei grasped the opening stance.",
              next_question: "Will the elder offer the next scroll?",
            },
            participants: [
              { agent_id: "agent-1", role: "mentor" },
              { agent_id: "agent-2", role: "student" },
            ],
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "rel-1",
            sect_id: "sect-1",
            source_agent_id: "agent-1",
            target_agent_id: "agent-2",
            relationship_event_id: "event-chain-101",
            interaction_kind: "teaching_exchange",
            score_before: 24,
            score_after: 42,
            delta: 18,
            old_type: "distant",
            new_type: "respectful",
            story_hook: "The lesson created a moment neither could forget.",
            occurred_at: "2026-09-06T08:00:00Z",
          },
        ]),
      });
    });

    await page.goto("/agents/agent-1");
    await expect(page.getByRole("heading", { name: "Elder Ren" })).toBeVisible();
    await expect(page.getByRole("link", { name: /Read story chain/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /Follow this story thread/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /View cause/i })).toBeVisible();
  });

  test("Sect Evolution requires server-declared discovery event before unlocking hall charter", async ({ page, context }) => {
    await seedSession(page, context, 20);

    // Initial state: mastery tier tradition, but NO server-declared discovery event yet -> no sanctuary charter
    await page.route("**/api/backend/api/v1/sects/**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          mastery_states: [{ kind: "scholar", score: 60, stage: "tradition", evolution_tier: "tradition" }],
          identity_summary: { dominant_masteries: ["scholar"], composite_identity: null, stage: "tradition", identity_name: "The Listening Tradition", tradition_score: 60, support_masteries: [], tradition_scores: { scholar: 60 }, mastery_focus_tier: "tradition" },
          identity_trend: { direction: "rising", headline: "The sect remembers lessons.", source: "identity_event", stage: "tradition" },
          recent_discoveries: [],
          recent_identity_events: [],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/sect/evolution");
    await expect(page.getByRole("heading", { name: "How the Sect Becomes Itself" })).toBeVisible();
    await expect(page.getByText("No Sanctuaries Emerged Yet")).toBeVisible();
    await expect(page.getByRole("button", { name: /Establish Scholar Hall/i })).toHaveCount(0);

    // Now declare a canonical server discovery event -> sanctuary charter becomes ready
    await page.route("**/api/backend/api/v1/sects/**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          mastery_states: [{ kind: "scholar", score: 60, stage: "tradition", evolution_tier: "tradition" }],
          identity_summary: { dominant_masteries: ["scholar"], composite_identity: null, stage: "tradition", identity_name: "The Listening Tradition", tradition_score: 60, support_masteries: [], tradition_scores: { scholar: 60 }, mastery_focus_tier: "tradition" },
          identity_trend: { direction: "rising", headline: "The sect remembers lessons.", source: "identity_event", stage: "tradition" },
          recent_discoveries: [{
            event_id: "disc-1",
            occurred_at: "2026-09-06T08:00:00Z",
            stage: "tradition",
            discovery_type: "mastery_manifestation",
            is_drift: false,
            mastery: "scholar",
            tradition_score: 60,
            mastery_tier: "tradition",
            summary: "The disciples gathered to preserve the old scripts.",
          }],
          recent_identity_events: [],
        }),
      });
    });

    await page.reload();
    await expect(page.getByText("The Scholar Sanctuary")).toBeVisible();
    await expect(page.getByRole("button", { name: /Establish Scholar Hall/i })).toBeVisible();
  });

  test("Chronicle shell preserves editorial layout at 390px and 768px", async ({ page, context }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await seedSession(page, context, 1);

    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "event-founding-1",
            sect_id: "sect-1",
            event_type: "sect_founded",
            context: {
              scene: "The founding members met by the mountain gate.",
              consequence: "The first step was taken together.",
              response_options: [
                { kind: "stay_with_them", label: "Stay with them", description: "Quietly observe." },
                { kind: "ask_what_they_saw", label: "Ask what they saw", description: "Inquire gently." },
              ],
            },
            participants: [{ agent_id: "agent-2", role: "disciple" }],
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ role: "founding_elder" }], goals: [{ description: "Guide." }] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [], goals: [{ description: "Learn." }] },
        ]),
      });
    });

    await page.goto("/");
    await expect(page.getByRole("heading", { name: "What happened today?" })).toBeVisible();
    const actionButton = page.getByRole("button", { name: /Stay with/i }).first();
    await expect(actionButton).toBeVisible();
    const box = await actionButton.boundingBox();
    expect(box).not.toBeNull();
    if (box) {
      expect(box.height).toBeGreaterThanOrEqual(44);
    }

    for (const width of [390, 768]) {
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/chronicles");
      await expect(page.getByRole("heading", { name: /What the Day Gathered|A Question Worth Carrying/ })).toBeVisible();
      await page.getByRole("button", { name: /Newspaper/i }).click();
      await expect(page.getByRole("heading", { name: /What the day gathered|Waiting upon the chronicler's ink/i })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }
  });

  test("Story Chain Detail Screen renders causal narrative, disciple memories, and chronicle excerpt snapshot", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "event-chain-999",
            sect_id: "sect-1",
            event_type: "expedition_ruins_discovery",
            severity: 0.85,
            occurred_at: "2026-09-08T00:00:00Z",
            context: {
              scene: "The expedition cohort entered the sunken hall of the ancient stone pagoda.",
              tension: "The guardian array hummed with forgotten lightning.",
              consequence: "Elder Ren deciphered the talisman before the seal shattered.",
              next_question: "What remains buried in the deeper crypts?",
              memories: [
                {
                  agent_id: "agent-1",
                  agent_name: "Elder Ren",
                  memory_type: "Triumph",
                  description: "Held the talisman steady under lightning pressure.",
                  importance: 0.9,
                },
              ],
            },
            participants: [{ agent_id: "agent-1", role: "mentor" }],
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.95, qi_affinity: 0.88, traits: [], goals: [] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicles**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "chron-999",
            event_id: "event-chain-999",
            sect_id: "sect-1",
            narrative: "The expedition party returned at dusk carrying stone rubbings from the pagoda.\n\nElder Ren gathered the disciples to demonstrate the ancient talisman form.",
            generated_at: "2026-09-08T06:00:00Z",
          },
        ]),
      });
    });

    await page.goto("/story-chains/event-chain-999");
    await expect(page.getByRole("heading", { name: "Expedition Ruins Discovery" })).toBeVisible();
    await expect(page.getByText("The expedition cohort entered the sunken hall")).toBeVisible();
    await expect(page.getByText("Chronicle Excerpt Snapshot")).toBeVisible();
    await expect(page.getByText("Disciple Memories & Impressions")).toBeVisible();
    await expect(page.getByText("Held the talisman steady under lightning pressure.")).toBeVisible();
  });

  test("Memorial Hall ancestor plaque wires to filtered seasonal annals in Archive", async ({ page, context }) => {
    await seedSession(page, context, 10);

    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "snapshot-year-1-spring",
            year: 1,
            season: "spring",
            sect_records: [{ sect_id: "sect-1", sect_name: "Cloud Peak Sect", tier: "sky", accumulated_prestige: 100, dominant_masteries: ["sword"], active_traditions: ["Grand Gale"], landmarks_controlled: 1, tournaments_won: 0, ruins_conquered: 0, treaties_fulfilled: 0, feuds_won: 0, historical_title: "The Grand Gale", seasonal_legacy_summary: "Patriarch Shen Feng cleared the mountain bamboo passes." }],
            landmark_influence_maps: [],
            major_milestone_headlines: ["Founding Epoch sealed in spring."],
            realm_chronicle: "The founding spring began under the solitary blade of Shen Feng.",
            created_at: "2026-09-01T00:00:00Z",
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          start_year: 1,
          end_year: 1,
          total_snapshots: 1,
          dominant_realm_sects: ["Cloud Peak Sect"],
          total_tournaments_held: 0,
          total_ruins_conquered: 0,
          epoch_narrative: "The founding era of the living realm.",
        }),
      });
    });

    await page.goto("/archive");
    await page.getByRole("button", { name: /Memorial Hall of Ancestors/i }).click();
    await expect(page.getByText("Sanctum of Ancestral Remembrance")).toBeVisible();
    await expect(page.getByText("Patriarch Shen Feng")).toBeVisible();

    const readAnnalsButton = page.getByRole("button", { name: /Read Year 1 spring Annals/i });
    await expect(readAnnalsButton).toBeVisible();
    await readAnnalsButton.click();

    // Switches back to Chronicles tab and displays Year 1 Spring Record
    await expect(page.getByRole("heading", { name: "Annals of the Living Realm" })).toBeVisible();
    await expect(page.getByText("The founding spring began under the solitary blade")).toBeVisible();
  });

  test("Gossip & Whispers page renders grounded rumors linked to real relationship discord and events", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.9, qi_affinity: 0.85, traits: [], goals: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.7, qi_affinity: 0.7, traits: [], goals: [] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "rel-tension-1",
            sect_id: "sect-1",
            source_agent_id: "agent-1",
            target_agent_id: "agent-2",
            relationship_event_id: "event-discord-1",
            interaction_kind: "feud_sparring",
            score_before: 50,
            score_after: 25,
            delta: -25,
            old_type: "friendly",
            new_type: "rival",
            story_hook: "A disagreement over the inner scripture forms left a cold silence between them.",
            occurred_at: "2026-09-09T00:00:00Z",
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
            id: "event-discord-1",
            sect_id: "sect-1",
            event_type: "feud_sparring",
            severity: 0.8,
            occurred_at: "2026-09-09T00:00:00Z",
            context: {
              tension: "The disciples are whispering about who truly holds authority over the sparring grounds.",
              scene: "The practice swords clashed with unnecessary force.",
            },
            participants: [
              { agent_id: "agent-1", role: "elder" },
              { agent_id: "agent-2", role: "disciple" },
            ],
          },
        ]),
      });
    });

    await page.goto("/gossip");
    await expect(page.getByRole("heading", { name: "Gossip & Whispers" })).toBeVisible();
    await expect(page.getByText("Elder Ren and Mei of the Reed Hall hold unspoken discord")).toBeVisible();
    await expect(page.getByText("A disagreement over the inner scripture forms")).toBeVisible();
    await expect(page.getByRole("link", { name: /Story chain/i }).first()).toBeVisible();
  });

  test("Diplomacy surface renders Breach Chronicles and Impending Expiration notices", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "treaty-breached-1",
            kind: "non_aggression_pact",
            initiator_sect_id: "sect-1",
            initiator_sect_name: "Cloud Peak Sect",
            target_sect_id: "rival-1",
            target_sect_name: "Iron Talon Pavilion",
            status: "breached",
            proposed_at: "2026-08-01T00:00:00Z",
            expires_at: "2026-09-01T00:00:00Z",
            duration_days: 30,
            days_remaining: 0,
            trade_yield_bonus: 0,
            breach_penalty_score: 50,
            notes: "Mutual peace pact along the eastern ridge.",
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/diplomacy/landmarks", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "event-treaty-breach-1",
            sect_id: "sect-1",
            event_type: "treaty_breached",
            severity: 0.9,
            occurred_at: "2026-09-02T00:00:00Z",
            context: {
              treaty_id: "treaty-breached-1",
              target_sect_name: "Iron Talon Pavilion",
              narrative: "Iron Talon disciples raided the eastern medicinal valley, breaking the non-aggression pact.",
            },
          },
        ]),
      });
    });

    await page.goto("/diplomacy");
    await expect(page.getByRole("banner").getByText("Diplomacy & Treaties")).toBeVisible();
    await expect(page.getByText("Breach Chronicle")).toBeVisible();
    await expect(page.getByText("Iron Talon disciples raided the eastern medicinal valley")).toBeVisible();
  });

  test("Annals surface dynamic reading time estimation and tournament annals", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "snapshot-year-1-spring",
            year: 1,
            season: "spring",
            sect_records: [{ sect_id: "sect-1", sect_name: "Cloud Peak Sect", tier: "sky", accumulated_prestige: 100, dominant_masteries: ["sword"], active_traditions: ["Grand Gale"], landmarks_controlled: 1, tournaments_won: 1, ruins_conquered: 0, treaties_fulfilled: 0, feuds_won: 0, historical_title: "The Grand Gale", seasonal_legacy_summary: "Patriarch Shen Feng cleared the mountain bamboo passes." }],
            landmark_influence_maps: [],
            major_milestone_headlines: ["Spring Circuit concluded"],
            realm_chronicle: "The founding spring began under the solitary blade of Shen Feng, lasting through several difficult seasons of discipline.",
            created_at: "2026-09-01T00:00:00Z",
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          start_year: 1,
          end_year: 1,
          total_snapshots: 1,
          dominant_realm_sects: ["Cloud Peak Sect"],
          total_tournaments_held: 1,
          total_ruins_conquered: 0,
          epoch_narrative: "The founding era of the living realm was remembered for its martial tournaments and quiet discipline.",
        }),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "event-tourney-1",
            sect_id: "sect-1",
            event_type: "tournament_bout",
            severity: 0.8,
            occurred_at: "2026-09-05T00:00:00Z",
            context: {
              winner_name: "Elder Ren",
              runner_up_name: "Disciple Xiao Ran",
              scene: "The final duel on the summit plateau concluded after ninety exchanges.",
              consequence: "Elder Ren claimed the spring circuit laurel for Cloud Peak Sect.",
            },
          },
        ]),
      });
    });

    await page.goto("/archive");
    await expect(page.getByRole("heading", { name: "Annals of the Living Realm" })).toBeVisible();
    await expect(page.getByText("min read").first()).toBeVisible();
    await expect(page.getByText("Martial Circuits & Tournament Annals")).toBeVisible();
    await expect(page.getByText("Elder Ren vs Disciple Xiao Ran")).toBeVisible();
    await expect(page.getByText("Victor: Elder Ren")).toBeVisible();
    await expect(page.getByRole("link", { name: /Duel thread/i })).toBeVisible();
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
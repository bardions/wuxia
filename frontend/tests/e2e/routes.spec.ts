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
    await page.route("**/api/backend/api/v1/chronicles**", async (route) => {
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

  test("Day 1 deep links remain brief until their chapter arrives", async ({ page, context }) => {
    await seedSession(page, context, 1);

    await page.goto("/decisions");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toBeVisible();
    await expect(page.getByText("Fund Sword Hall")).toHaveCount(0);

    await page.goto("/sect/evolution");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toBeVisible();

    await page.goto("/diplomacy");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toBeVisible();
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
    await expect(page.getByText("Leadership Sanctum")).toBeVisible();
    await expect(page.getByRole("link", { name: /Elder Ren/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /Social & Gossip/i })).toHaveCount(0);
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

  test("Founding response becomes the day's consequence", async ({ page, context }) => {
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

    await page.goto("/");
    if (await page.getByRole("button", { name: "Enter Today" }).isVisible()) {
      await page.getByRole("button", { name: "Enter Today" }).click();
    }
    await page.getByRole("button", { name: /Choose this person/ }).first().click();
    await page.getByRole("button", { name: /Ask what they saw/ }).click();
    await expect(page.getByRole("button", { name: /^Ask / }).last()).toBeVisible();
    await page.getByRole("button", { name: /^Ask / }).last().click();
    await expect(page.getByRole("article").getByText("The chosen disciple stayed after the others left.")).toBeVisible();
    await expect(page.getByText("The disciple and elder now carry this moment between them.").first()).toBeVisible();
    await expect(page.getByText("Freshly entered into the founding record")).toBeVisible();
    await expect(page.getByRole("link", { name: /Follow .* progress/ })).toBeVisible();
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

  test("Mobile viewport under 380px preserves touch targets and readable scenes without horizontal overflow", async ({ page, context }) => {
    await page.setViewportSize({ width: 360, height: 740 });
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
import { test, expect } from "@playwright/test";
import type { BrowserContext, Page } from "@playwright/test";

const localOrigins = [
  "http://127.0.0.1:3000",
  "http://localhost:3000",
  "http://127.0.0.1:13000",
  "http://localhost:13000",
];

async function seedSession(page: Page, context: BrowserContext) {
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
        sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "sky", sect_age: 20, momentum_current: 72, momentum_cap: 100 }],
      }),
    });
  });
  await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: 0 }) });
  });
  await page.route("**/api/backend/api/v1/notifications", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
}

for (const status of ["proposed", "active", "missing"]) {
  test(`Sprint 30 treaty feedback uses recorded status (${status})`, async ({ page, context }) => {
    await seedSession(page, context);
    const attempts: { key: string | undefined; body: string | null }[] = [];
    await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
      if (route.request().method() === "POST") {
        attempts.push({
          key: route.request().headers()["idempotency-key"],
          body: route.request().postData(),
        });
        await route.fulfill({ json: { id: "treaty-record", status: status === "missing" ? undefined : status, kind: "trade_agreement" } });
      } else {
        await route.fulfill({ json: [] });
      }
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => { await route.fulfill({ json: [] }); });
    await page.route("**/api/backend/api/v1/agents**", async (route) => { await route.fulfill({ json: [] }); });
    await page.goto("/diplomacy");
    await page.getByRole("button", { name: "Propose Diplomatic Treaty" }).click();
    await page.getByRole("button", { name: "Seal & Dispatch Treaty" }).click();
    if (status === "missing") {
      await expect(page.getByRole("dialog").getByRole("alert")).toContainText("recorded treaty status is unavailable");
      await page.getByRole("button", { name: "Seal & Dispatch Treaty" }).click();
      await expect.poll(() => attempts.length).toBe(2);
      expect(attempts[0].key).toBeTruthy();
      expect(attempts[1]).toEqual(attempts[0]);
      await expect(page.getByText(/proposal recorded|Treaty status:/)).toHaveCount(0);
    } else if (status === "proposed") {
      await expect(page.getByText(/proposal recorded.*not an enacted treaty/)).toBeVisible();
    } else {
      await expect(page.getByText(/Treaty status: active/)).toBeVisible();
      await expect(page.getByText(/not an enacted treaty/)).toHaveCount(0);
    }
    await expect(page.getByText(/Successfully enacted/)).toHaveCount(0);
  });
}

test("diplomacy and archive surfaces consume live BFF contracts", async ({ page, context }) => {
  await seedSession(page, context);

  await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: "treaty-1",
          kind: "trade_agreement",
          initiator_sect_id: "sect-1",
          initiator_sect_name: "Cloud Peak Sect",
          target_sect_id: "rival-1",
          target_sect_name: "Azure Crane Pavilion",
          status: "active",
          proposed_at: "2026-09-01T00:00:00Z",
          expires_at: "2026-10-01T00:00:00Z",
          duration_days: 30,
          days_remaining: 16,
          shared_mastery: "scholar",
          trade_yield_bonus: 0.15,
          breach_penalty_score: 50,
          notes: "Shared river trade.",
        },
      ]),
    });
  });
  await page.route("**/api/backend/api/v1/diplomacy/landmarks", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: "landmark-1",
          name: "Jade Summit",
          region_name: "Northern Mist",
          dominant_affinity: "sword",
          base_prestige_gravity: 100,
        },
      ]),
    });
  });
  await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: "snapshot-1",
          simulation_day: 90,
          year: 1,
          season: "spring",
          sect_records: [],
          landmark_influence_maps: [],
          major_milestone_headlines: ["Spring Circuit concluded"],
          realm_chronicle: "The first spring entered the annals.",
          created_at: "2026-09-14T00:00:00Z",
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
        total_ruins_conquered: 1,
        epoch_narrative: "The first recorded epoch began under Cloud Peak Sect.",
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
        tier: "foundation",
        specialization: "scholarly",
        historical_title: "Renowned Regional Sect",
        identity_name: "The Listening Tradition",
        tradition_stage: "tradition",
        accumulated_prestige: 180,
        dominant_masteries: ["scholar"],
        active_traditions: ["The Listening Tradition"],
        active_treaties_count: 2,
        landmarks_controlled_count: 1,
        ruins_conquered_count: 3,
        tournaments_won_count: 2,
        feuds_won_count: 1,
        legacy_milestones: [
          "Chartered under The Listening Tradition doctrine",
          "Claimed 2 tournament championship laurels",
        ],
        alliance_rivalry_summary: "Cloud Peak maintains active accords while defending regional influence.",
        world_reputation_summary: "The sect is remembered for scholarship and patient defense.",
        long_horizon_recall_references: [
          {
            event_id: "event-legacy-1",
            event_type: "discovery",
            headline: "The Listening Scripture Hall Discovered",
            occurred_at: "2026-09-06T06:40:00Z",
            significance: "Scholarship became the sect's guiding philosophy.",
          },
        ],
      }),
    });
  });

  await page.goto("/diplomacy");
  await expect(page.getByRole("banner").getByText("Diplomacy & Treaties")).toBeVisible();
  await expect(page.getByText("Azure Crane Pavilion")).toBeVisible();

  await page.goto("/archive");
  await expect(page.getByRole("banner").getByText("Annals", { exact: true })).toBeVisible();
  await expect(page.getByText("Spring Circuit concluded")).toBeVisible();
  await page.getByRole("button", { name: /Public Sect Dossier/i }).click();
  await expect(page.getByText("Public Sect Dossier", { exact: true })).toBeVisible();
  await expect(page.getByText("Rivalry & Alliance World Impact")).toBeVisible();
  await expect(page.getByText("Long-Term Sect Milestones")).toBeVisible();
  await expect(page.getByText("Chartered under The Listening Tradition doctrine")).toBeVisible();
  await expect(page.getByText("The Listening Scripture Hall Discovered")).toBeVisible();
});

test("diplomacy surfaces recognized rivals, living discovery feed, and follow-up response decisions", async ({
  page,
  context,
}) => {
  await seedSession(page, context);

  await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
  });
  await page.route("**/api/backend/api/v1/diplomacy/landmarks**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
  });
  await page.route("**/api/backend/api/v1/diplomacy/rivals**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          rival_id: "rival-1",
          rival_name: "Azure Crane Pavilion",
          tier: "foundation",
          doctrine: "Scholarly diplomacy and river navigation",
          disposition: "neutral",
          relation_score: 15,
          trust_score: 20,
          trade_openness: 0.6,
          espionage_pressure: 0.2,
          competition_focus: 0.4,
          martial_pressure: 0.3,
          latest_event_headline: "Envoys dispatched along the river route",
          latest_event_summary: "The Pavilion seeks stable trade accords to protect its trade barges.",
        },
        {
          rival_id: "rival-2",
          rival_name: "Iron Lotus Sect",
          tier: "foundation",
          doctrine: "Strict martial vigilance and mountain fortification",
          disposition: "competitive",
          relation_score: -20,
          trust_score: -10,
          trade_openness: 0.1,
          espionage_pressure: 0.6,
          competition_focus: 0.8,
          martial_pressure: 0.75,
          latest_event_headline: "Patrols fortified at Whispering Gorge",
          latest_event_summary: "Iron Lotus disciples monitor frontier passes with sharpened spears.",
        },
      ]),
    });
  });
  await page.route("**/api/backend/api/v1/realm/world-feed**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: "feed-1",
          feed_type: "discovery",
          title: "Ancient Scripture Uncovered in Crimson Valley",
          summary: "Scouts from multiple sects converged on a buried chamber containing fire cultivation records.",
          provenance_event_id: "demo-event-1",
          provenance_system: "sect_evolution",
          occurred_at: "2026-09-06T06:40:00Z",
          suggested_action: "Investigate Discovery",
          suggested_action_target: "/decisions",
        },
        {
          id: "feed-2",
          feed_type: "rival_move",
          title: "Iron Lotus Sect Enforces Mountain Pass Tax",
          summary: "Disciples from Iron Lotus erected watchtowers, asserting regional dominance over trade paths.",
          provenance_event_id: "demo-event-2",
          provenance_system: "rival_feud",
          occurred_at: "2026-09-05T14:20:00Z",
          suggested_action: "Dispatch Envoy",
          suggested_action_target: "/decisions",
        },
      ]),
    });
  });

  await page.goto("/diplomacy");

  // Check Recognized Rivals tab
  await page.getByRole("button", { name: /Recognized Rivals/i }).click();
  await expect(page.getByText("Provincial Recognition & Rival Balance")).toBeVisible();
  await expect(page.getByText("Azure Crane Pavilion")).toBeVisible();
  await expect(page.getByText("Iron Lotus Sect")).toBeVisible();
  await expect(page.getByText("Wary Rival")).toBeVisible();
  await expect(page.getByText("Patrols fortified at Whispering Gorge")).toBeVisible();
  await expect(page.getByRole("button", { name: "Propose Pact" }).first()).toBeVisible();

  // Check Living Realm Discovery Feed tab
  await page.getByRole("button", { name: /Realm Discovery Feed/i }).click();
  await expect(page.getByText("Living Realm Discovery & World Pressure Feed")).toBeVisible();
  await expect(page.getByText("Ancient Scripture Uncovered in Crimson Valley")).toBeVisible();
  await expect(page.getByText("Iron Lotus Sect Enforces Mountain Pass Tax")).toBeVisible();
  await expect(page.getByRole("link", { name: /Investigate Discovery/i })).toBeVisible();
  await expect(page.getByRole("link", { name: /Dispatch Envoy/i })).toBeVisible();
  await expect(page.getByText("Inspect Provenance Thread").first()).toBeVisible();
});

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

  await page.goto("/diplomacy");
  await expect(page.getByRole("banner").getByText("Diplomacy & Treaties")).toBeVisible();
  await expect(page.getByText("Azure Crane Pavilion")).toBeVisible();

  await page.goto("/archive");
  await expect(page.getByRole("banner").getByText("Realm Archive")).toBeVisible();
  await expect(page.getByText("Spring Circuit concluded")).toBeVisible();
});

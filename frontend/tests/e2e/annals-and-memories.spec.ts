import { expect, test } from "@playwright/test";
import type { BrowserContext, Page } from "@playwright/test";

const origins = ["http://127.0.0.1:3000", "http://localhost:3000", "http://127.0.0.1:13000", "http://localhost:13000"];
const json = (body: unknown, status = 200) => ({ status, contentType: "application/json", body: JSON.stringify(body) });
const API = "**/api/backend/api/v1";

const player = {
  id: "p1",
  username: "keeper",
  email: "k@example.com",
  arrival_letter_completed_at: "2026-09-01T00:00:00Z",
  sects: [{ id: "sect-1", name: "Stonefjord", tier: "sky", sect_age: 1, momentum_current: 72, momentum_cap: 100 }],
};
const agent = { id: "agent-1", sect_id: "sect-1", name: "Lin Mei", cultivation_stage: "Foundation", loyalty: 0.9, qi_affinity: 0.8, traits: [{ role: "disciple" }], goals: [] };

async function base(page: Page, context: BrowserContext) {
  await context.addCookies(
    origins.flatMap((url) => [
      { name: "wuxia_access_token", value: "access-token", url },
      { name: "wuxia_csrf_token", value: "csrf-test-token", url },
    ]),
  );
  await page.route(`${API}/player`, (route) => route.fulfill(json(player)));
  await page.route(`${API}/notifications/summary`, (route) => route.fulfill(json({ unread_count: 0 })));
  await page.route(`${API}/notifications`, (route) => route.fulfill(json([])));
  await page.route(`${API}/events**`, (route) => route.fulfill(json([])));
  await page.route(`${API}/chronicle**`, (route) => route.fulfill(json([])));
  await page.route(`${API}/relationships/history**`, (route) => route.fulfill(json([])));
  await page.route(`${API}/agents?**`, (route) => route.fulfill(json([agent])));
  await page.route(`${API}/agents/*/development`, (route) =>
    route.fulfill(json({
      wisdom: {
        status: "not_started",
        value: null,
        max_value: 100,
        recent_changes: [],
        history_truncated: false,
      },
    })),
  );
  await page.route(`${API}/sects/sect-1/terms`, (route) => route.fulfill(json({}, 503)));
}

const day = (id: string, date: string, narrative: string, extra: Record<string, unknown> = {}) => ({
  id,
  sect_id: "sect-1",
  simulation_date: date,
  narrative,
  generation_mode: "llm",
  used_fallback: false,
  generated_at: `${date}T12:00:00Z`,
  journals: [],
  ...extra,
});

test("the chronicles page shows the daily annals with what people wrote down", async ({ page, context }) => {
  await base(page, context);
  await page.route(`${API}/daily-chronicles**`, (route) =>
    route.fulfill(
      json([
        day("d2", "2026-09-02", "Lin Mei was heard privately before the circle decided.", {
          used_fallback: true,
          generation_mode: "deterministic_ungrounded",
          journals: [{ agent_id: "agent-1", agent_name: "Lin Mei", text: "I was heard, and the elder listened." }],
        }),
        day("d1", "2026-09-01", "A quiet day at the gate."),
      ]),
    ),
  );
  await page.goto("/chronicles");
  const annals = page.getByTestId("daily-annal");
  await expect(annals).toHaveCount(2);
  await expect(annals.first()).toContainText("September 2, 2026");
  await expect(annals.first()).toContainText("Lin Mei was heard privately before the circle decided.");
  await expect(annals.first()).toContainText("Set down from the record alone.");
  await expect(annals.last()).not.toContainText("Set down from the record alone.");
  await annals.first().getByText("What people wrote down (1)").click();
  await expect(annals.first()).toContainText("I was heard, and the elder listened.");
});

test("an empty or failing annals read is stated plainly", async ({ page, context }) => {
  await base(page, context);
  await page.route(`${API}/daily-chronicles**`, (route) => route.fulfill(json([])));
  await page.goto("/chronicles");
  await expect(page.getByText("No day has been written into the annals yet.")).toBeVisible();

  await page.route(`${API}/daily-chronicles**`, (route) => route.fulfill(json({ detail: "down" }, 503)));
  await page.reload();
  await expect(page.getByRole("alert").filter({ hasText: "The annals could not be read." })).toBeVisible();
  await expect(page.getByText("No day has been written into the annals yet.")).toHaveCount(0);
});

test("a person's profile lists what they remember", async ({ page, context }) => {
  await base(page, context);
  let requestedLimit: string | null = null;
  const olderMemory = { id: "m51", agent_id: "agent-1", summary: "An older recollection remains in the archive.", memory_type: "friendship", importance: 0.4, emotional_weight: 0.3, event_id: "e51", created_at: "2026-08-02T09:00:00Z" };
  await page.route(`${API}/agents/agent-1/memories**`, (route) => {
    const url = new URL(route.request().url());
    requestedLimit = url.searchParams.get("limit");
    const offset = Number(url.searchParams.get("offset"));
    const page = offset === 0
      ? Array.from({ length: 50 }, (_, index) => ({
          id: `m${index + 1}`, agent_id: "agent-1",
          summary: index === 0 ? "Lin Mei was heard privately before the circle decided." : `Memory ${index + 1} was recorded.`,
          memory_type: "friendship", importance: 0.7, emotional_weight: 0.6,
          event_id: `e${index + 1}`, created_at: "2026-09-02T09:00:00Z",
        }))
      : [olderMemory];
    return route.fulfill(json(page));
  });
  await page.goto("/agents/agent-1");
  await expect(page.getByRole("heading", { name: "Remembered" })).toBeVisible();
  await expect(page.getByTestId("agent-memory").first()).toContainText("Lin Mei was heard privately before the circle decided.");
  await expect(page.getByTestId("agent-memory").first().getByRole("link", { name: "Source event" })).toHaveAttribute("href", "/story-chains/e1");
  expect(requestedLimit).toBe("50");
  await page.getByRole("button", { name: "Older memories" }).click();
  await expect(page.getByTestId("agent-memory")).toContainText(olderMemory.summary);
  await expect(page.getByRole("button", { name: "Newer memories" })).toBeVisible();
});

test("a person with no memories and a failed memory read are told apart", async ({ page, context }) => {
  await base(page, context);
  await page.route(`${API}/agents/agent-1/memories**`, (route) => route.fulfill(json([])));
  await page.goto("/agents/agent-1");
  await expect(page.getByText("Nothing has settled into memory yet.")).toBeVisible();

  await page.route(`${API}/agents/agent-1/memories**`, (route) => route.fulfill(json({ detail: "down" }, 500)));
  await page.reload();
  await expect(page.getByRole("alert").filter({ hasText: "Memories could not be read." })).toBeVisible();
  await expect(page.getByText("Nothing has settled into memory yet.")).toHaveCount(0);
});

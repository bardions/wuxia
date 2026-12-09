import { expect, test } from "@playwright/test";
import type { Page, BrowserContext } from "@playwright/test";

const API = "**/api/backend/api/v1";
const json = (body: unknown, status = 200) => ({ status, contentType: "application/json", body: JSON.stringify(body) });
const event = { id: "older-event", sect_id: "sect-1", event_type: "training", severity: 0.2, occurred_at: "2026-10-19T12:00:00Z", participants: [{ agent_id: "lin", role: "witness" }, { agent_id: "elder", role: "initiator" }], context: { action: "train_disciple" } };
const agents = [
  { id: "lin", name: "Lin Mei", cultivation_stage: "foundation", traits: [], goals: [], loyalty: 0.8, qi_affinity: 1 },
  { id: "elder", name: "Elder Shen", cultivation_stage: "foundation", traits: [], goals: [], loyalty: 0.8, qi_affinity: 1 },
];
const record = {
  event, linked_events: [], truncated: false,
  relationships: [{ id: "r1", sect_id: "sect-1", source_agent_id: "lin", target_agent_id: "elder", relationship_event_id: event.id, interaction_kind: "shared_training", score_before: 12, score_after: 20, delta: 8, old_type: "neutral", new_type: "friend", story_hook: "Mutual growth.", occurred_at: event.occurred_at }],
  memories: [{ id: "m1", agent_id: "lin", summary: "I trained alongside Elder Shen.", memory_type: "training", importance: 0.6, emotional_weight: 0.4, source_event_id: event.id, event_id: "different-legacy-id", created_at: event.occurred_at }],
  chronicles: [],
  daily_chronicles: [{ chronicle: { id: "daily-1", sect_id: "sect-1", simulation_date: "2026-10-19", narrative: "The sect trained together.", generation_mode: "deterministic", used_fallback: true, generated_at: event.occurred_at, journals: [] }, source_event_ids: [event.id] }],
  journals: [{ agent_id: "lin", agent_name: "Lin Mei", linked_event_id: event.id, text: "We practised together." }],
};

async function setup(page: Page, context: BrowserContext) {
  await context.addCookies(["http://localhost:3000", "http://127.0.0.1:3000"].flatMap((url) => [
    { name: "wuxia_access_token", value: "test-token", url },
    { name: "wuxia_csrf_token", value: "test-csrf-token", url },
  ]));
  await page.route(`${API}/**`, (route) => route.fulfill(json([])));
  await page.route(`${API}/player`, (route) => route.fulfill(json({ id: "p1", username: "keeper", email: "k@example.test", arrival_letter_completed_at: event.occurred_at, sects: [{ id: "sect-1", name: "Stonefjord", tier: "mortal", momentum_current: 0, momentum_cap: 100 }] })));
  await page.route(`${API}/agents?**`, (route) => route.fulfill(json(agents)));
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
  await page.route(`${API}/notifications/summary`, (route) => route.fulfill(json({ unread_count: 0 })));
  await page.route(`${API}/sects/sect-1/terms`, (route) => route.fulfill(json({}, 503)));
  await page.route(`${API}/events/older-event/consequences`, (route) => route.fulfill(json(record)));
}

for (const width of [390, 1280]) {
  test(`timeline exposes persisted causes outside recent lists at ${width}px`, async ({ page, context }, testInfo) => {
    await page.setViewportSize({ width, height: 844 });
    await setup(page, context);
    await page.goto("/story-chains/older-event");
    const timeline = page.getByRole("region", { name: "Cause and Effect Timeline" });
    await expect(timeline).toBeVisible();
    await expect(timeline).toContainText("Reason: shared training");
    await expect(timeline.getByLabel("Recorded participant roles")).toContainText("Lin Mei · witness");
    await expect(timeline.getByLabel("Recorded participant roles")).toContainText("Elder Shen · initiator");
    await expect(timeline).toContainText("20 (+8)");
    await expect(timeline).toContainText("I trained alongside Elder Shen.");
    await expect(timeline).toContainText("We practised together.");
    await expect(timeline).toContainText("The sect trained together.");
    await expect(timeline.getByRole("link", { name: "Included event" })).toHaveAttribute("href", "/story-chains/older-event");
    await expect(timeline.getByRole("link", { name: "Source event" }).last()).toHaveAttribute("href", "/story-chains/older-event");
    await expect(timeline.getByText("No persisted memory is linked to these source events yet.")).toHaveCount(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    await page.screenshot({ path: testInfo.outputPath(`consequence-timeline-${width}.png`), fullPage: true });
  });
}

test("unavailable consequence data is not reported as no consequences", async ({ page, context }) => {
  await setup(page, context);
  await page.route(`${API}/events/older-event/consequences`, (route) => route.fulfill(json({ detail: "down" }, 503)));
  await page.goto("/story-chains/older-event");
  await expect(page.getByRole("heading", { name: "Event record unavailable" })).toBeVisible();
  await expect(page.getByText("No persisted memory is linked to these source events yet.")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Retry", exact: true })).toBeVisible();
});

test("a memory profile links its canonical source without inferring an account", async ({ page, context }) => {
  await setup(page, context);
  await page.route(`${API}/agents/lin/memories?*`, (route) => route.fulfill(json(record.memories)));
  await page.goto("/agents/lin");
  const memory = page.getByTestId("agent-memory");
  await expect(memory).toContainText(record.memories[0].summary);
  await expect(memory.getByRole("link", { name: "Source event" })).toHaveAttribute("href", "/story-chains/older-event");
  await memory.getByRole("link", { name: "Source event" }).click();
  await expect(page.getByRole("heading", { name: "Cause and Effect Timeline" })).toBeVisible();
});
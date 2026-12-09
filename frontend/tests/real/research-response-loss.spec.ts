import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";
import { z } from "zod";
import {
  AgentDevelopmentSchema,
  PlayerSchema,
  SectActionResultSchema,
} from "../../lib/api-schemas";

const snapshotSchema = z.object({
  action_id: z.string().uuid(),
  action_count: z.number().int(),
  status: z.string(),
  momentum: z.number(),
  cost: z.number(),
  event_id: z.string().uuid().nullable(),
  event_count: z.number().int(),
  initiator_count: z.number().int(),
  growth_count: z.number().int(),
  growth_event_ids: z.array(z.string().uuid()),
  wisdom_value: z.number().nullable(),
  event_focus: z.string().nullable(),
});
const focusEnabled = process.env.NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED === "true";

for (const viewport of [{ width: 390, height: 844 }, { width: 1440, height: 900 }]) {
  test(`committed research response loss retries once at ${viewport.width}px`, async ({
    page,
    context,
    request,
  }) => {
    page.on("pageerror", (error) => console.log("Real-browser page error:", error.message));
    page.on("console", (message) => {
      if (message.type() === "error") console.log("Real-browser console error:", message.text());
    });
    await page.setViewportSize(viewport);
    const name = `s18_${randomUUID().replaceAll("-", "").slice(0, 12)}`;
    await page.goto("/register?next=/decisions");
    await page.getByLabel("Keeper name").fill(name);
    await page.getByLabel("Email", { exact: true }).fill(`${name}@example.com`);
    await page.getByLabel(/^Password/).fill("TestPassword!123");
    await page.getByRole("checkbox").check();
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL((url) => url.pathname === "/decisions");

    const sessionResponse = await context.request.get("/api/auth/session");
    expect(sessionResponse.status()).toBe(200);
    const session = z.object({ authenticated: z.literal(true), player: PlayerSchema })
      .parse(await sessionResponse.json());
    const sect = session.player.sects[0];
    expect(sect).toBeDefined();
    const prepareUrl = new URL("/__sprint18_test/prepare", process.env.SPRINT18_REAL_BACKEND_URL);
    prepareUrl.search = new URLSearchParams({
      player_id: session.player.id, sect_id: sect.id,
    }).toString();
    const prepared = await request.post(prepareUrl.toString(), {
      headers: { "X-Sprint18-Test-Token": process.env.SPRINT18_REAL_CONTROL_TOKEN! },
    });
    expect(prepared.status()).toBe(200);
    await page.reload();
    await page.getByRole("button", { name: "Support Archive Research" }).click();
    const actorSelect = page.getByLabel("Research led by");
    const actorOption = actorSelect.locator('option[value]:not([value=""])').first();
    await expect(actorOption).toBeAttached();
    const agentId = z.string().uuid().parse(await actorOption.getAttribute("value"));
    await actorSelect.selectOption(agentId);
    if (focusEnabled) {
      await page.getByLabel("Research focus (optional)").selectOption("archive_records");
    } else {
      await expect(page.getByLabel("Research focus (optional)")).toHaveCount(0);
    }

    let attempts = 0;
    let originalKey = "";
    let originalBody: unknown;
    let committedReceipt: z.infer<typeof SectActionResultSchema> | undefined;
    let committedActionId = "";
    const controlHeaders = {
      "X-Sprint18-Test-Token": process.env.SPRINT18_REAL_CONTROL_TOKEN!,
    };
    const controlUrl = (operation: string) => {
      const url = new URL(`/__sprint18_test/${operation}`, process.env.SPRINT18_REAL_BACKEND_URL);
      url.search = new URLSearchParams({
        player_id: session.player.id,
        sect_id: sect.id,
        agent_id: agentId,
        key: originalKey,
      }).toString();
      return url.toString();
    };

    await page.route("**/api/backend/api/v1/sect-actions", async (route) => {
      attempts += 1;
      const body: unknown = route.request().postDataJSON();
      const key = route.request().headers()["idempotency-key"];
      expect(key).toBeTruthy();
      if (attempts === 1) {
        originalKey = key;
        originalBody = body;
        const response = await route.fetch({ maxRetries: 0 });
        expect(response.status()).toBe(201);
        committedReceipt = SectActionResultSchema.parse(await response.json());
        expect(committedReceipt.acting_agent_id).toBe(agentId);
        expect(committedReceipt.research_focus ?? null).toBe(
          focusEnabled ? "archive_records" : null,
        );
        await expect.poll(async () => {
          const pending = await request.get(controlUrl("snapshot"), { headers: controlHeaders });
          return pending.status();
        }, { timeout: 10_000 }).toBe(200);
        const evidence = await request.get(controlUrl("snapshot"), { headers: controlHeaders });
        expect(evidence.status()).toBe(200);
        const snapshot = snapshotSchema.parse(await evidence.json());
        expect(snapshot.action_count).toBe(1);
        expect(snapshot.status).toBe("committed");
        expect(snapshot.momentum).toBe(sect.momentum_current - committedReceipt.cost);
        expect(snapshot.event_count).toBe(0);
        expect(snapshot.growth_count).toBe(0);
        committedActionId = snapshot.action_id;
        // The real API has committed; only delivery to this browser is aborted.
        await route.abort("failed");
      } else {
        expect(attempts).toBe(2);
        expect(key).toBe(originalKey);
        expect(body).toEqual(originalBody);
        const response = await route.fetch({ maxRetries: 0 });
        expect(response.status()).toBe(201);
        expect(SectActionResultSchema.parse(await response.json())).toEqual(committedReceipt);
        await route.fulfill({ response });
      }
    });

    await page.getByRole("button", { name: "Confirm decision" }).click();
    await expect(page.getByText(
      "The result is uncertain. Retry this same submission; do not make a new decision.",
    )).toBeVisible();
    await page.getByRole("button", { name: "Cancel", exact: true }).click();
    await page.reload();
    await expect(page.getByLabel("Research led by")).toHaveValue(agentId);
    if (focusEnabled) {
      await expect(page.getByLabel("Research focus (optional)")).toHaveValue("archive_records");
    }
    await page.getByRole("button", { name: "Retry same submission" }).click();
    await expect(page.getByText(/^Decision (recorded|resolved)\.$/)).toBeVisible();
    expect(attempts).toBe(2);

    const resolution = await request.post(controlUrl("resolve"), { headers: controlHeaders });
    expect(resolution.status()).toBe(200);
    const resolved = snapshotSchema.extend({
      worker_processed: z.literal(1),
      worker_replay_processed: z.literal(0),
    }).parse(await resolution.json());
    expect(resolved.action_id).toBe(committedActionId);
    expect(resolved.action_count).toBe(1);
    expect(resolved.status).toBe("resolved");
    expect(resolved.momentum).toBe(sect.momentum_current - resolved.cost);
    expect(resolved.event_count).toBe(1);
    expect(resolved.initiator_count).toBe(1);
    expect(resolved.growth_count).toBe(1);
    expect(resolved.growth_event_ids).toEqual([resolved.event_id]);
    expect(resolved.wisdom_value).toBe(5);
    expect(resolved.event_focus).toBe(focusEnabled ? "archive_records" : null);

    const developmentPath = `/api/backend/api/v1/agents/${agentId}/development`;
    const developmentResponse = page.waitForResponse(
      (response) => response.url().endsWith(developmentPath) && response.status() === 200,
    );
    await page.goto(`/agents/${agentId}`);
    const networkResponse = await developmentResponse;
    expect(networkResponse.headers()["cache-control"]).toContain("private");
    expect(networkResponse.headers()["cache-control"]).toContain("no-store");
    const wisdom = AgentDevelopmentSchema.parse(await networkResponse.json()).wisdom;
    expect(wisdom.value).toBe(5);
    expect(wisdom.recent_changes).toHaveLength(1);
    expect(wisdom.recent_changes[0].source_event_id).toBe(resolved.event_id);
    expect(wisdom.recent_changes[0].research_focus ?? null).toBe(resolved.event_focus);
    const panel = page.getByRole("region", { name: "Wisdom", exact: true });
    await expect(panel.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "5");
    await expect(panel.getByRole("link", { name: "Open source event" })).toHaveAttribute(
      "href", `/story-chains/${resolved.event_id}`,
    );
  });
}

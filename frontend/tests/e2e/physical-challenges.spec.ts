import { expect, test } from "@playwright/test";

for (const { outcome, responseLoss, recordsOnly, growthStatus, blocked } of [
  { outcome: "success", responseLoss: false, recordsOnly: false, growthStatus: "earned", blocked: false },
  { outcome: "failure", responseLoss: false, recordsOnly: false, growthStatus: "challenge_failed", blocked: false },
  { outcome: "success", responseLoss: false, recordsOnly: false, growthStatus: "daily_limit_reached", blocked: false },
  { outcome: "success", responseLoss: false, recordsOnly: false, growthStatus: "attribute_cap", blocked: false },
  { outcome: "success", responseLoss: true, recordsOnly: false, growthStatus: "earned", blocked: false },
  { outcome: "success", responseLoss: false, recordsOnly: true, growthStatus: "earned", blocked: false },
  { outcome: "success", responseLoss: false, recordsOnly: false, growthStatus: "earned", blocked: true },
] as const) {
  test(blocked
    ? "physical challenge blocks another paid action after a same-date success without charge"
    : `physical challenge commits ${outcome} and truthful growth${growthStatus === "daily_limit_reached" ? " from v2 history" : ""}${growthStatus === "attribute_cap" ? " at the attribute cap" : ""}${responseLoss ? " after response loss and reload" : ""}${recordsOnly ? " with flag disabled" : ""}`, async ({ page, context }) => {
    test.skip((process.env.NEXT_PUBLIC_PHYSICAL_CHALLENGES_ENABLED === "true") === recordsOnly);
    await page.setViewportSize(responseLoss ? { width: 1440, height: 900 } : { width: 390, height: 844 });
    const port = process.env.PLAYWRIGHT_PORT ?? "3000";
    await context.addCookies(["localhost", "127.0.0.1"].flatMap((host) => [
      { name: "wuxia_access_token", value: "test-access", url: `http://${host}:${port}` },
      { name: "wuxia_csrf_token", value: "test-csrf", url: `http://${host}:${port}` },
    ]));
    await page.route("**/api/backend/api/v1/**", (route) => route.fulfill({
      status: 200, contentType: "application/json", body: "[]",
    }));
    await page.route("**/api/backend/api/v1/player", (route) => route.fulfill({
      status: 200, contentType: "application/json", body: JSON.stringify({
        id: "player-1", username: "keeper", email: "keeper@example.test",
        sects: [{ id: "sect-1", name: "Frontier Sect", tier: "mortal", sect_age: 100, chronicle_day: 100, momentum_current: 100, momentum_cap: 100 }],
      }),
    }));
    await page.route("**/api/backend/api/v1/agents?**", (route) => route.fulfill({
      status: 200, contentType: "application/json", body: JSON.stringify([
        { id: "agent-1", sect_id: "sect-1", name: "Chosen performer", cultivation_stage: "mortal", qi_affinity: 0.5, loyalty: 0.8, traits: [], goals: [], created_at: "2026-12-29T00:00:00Z" },
      ]),
    }));
    const strength = growthStatus === "attribute_cap" ? 100 : outcome === "success" ? 20 : 19;
    const result = {
      id: "run-1", challenge_id: "weighted_form_advanced", challenge_name: "Weighted form: advanced",
      performer_agent_id: "agent-1",
      ruleset_version: recordsOnly ? "physical_weighted_form_v1"
        : growthStatus === "daily_limit_reached" ? "physical_weighted_form_v2" : "physical_weighted_form_v3",
      strength_snapshot: strength, strength_state: "recorded",
      base_force: 50, required_force: 60, achieved_force: 50 + Math.floor(strength / 2),
      strength_effect: Math.floor(strength / 2), outcome,
      event_id: "event-1", completed_at: "2026-12-29T00:00:00Z",
      momentum_cost: 30, momentum_before: 100, momentum_after: 70,
      simulation_date: "2026-12-29",
      ...(!recordsOnly ? {
        growth_status: growthStatus,
        growth_qualified: growthStatus !== "daily_limit_reached",
        prior_growth_event_id: growthStatus === "daily_limit_reached" ? "prior-growth-event" : null,
      } : {}),
      growth: growthStatus === "earned" ? { agent_id: "agent-1", previous_value: 20, gained_value: 1, new_value: 21 } : null,
    };
    let release = () => {};
    const gate = new Promise<void>((resolve) => { release = resolve; });
    let committed = recordsOnly;
    let body: unknown;
    const keys: string[] = [];
    await page.route("**/api/backend/api/v1/sects/sect-1/physical-challenges", async (route) => {
      if (route.request().method() === "POST") {
        body = route.request().postDataJSON();
        keys.push(route.request().headers()["idempotency-key"]);
        expect(keys[keys.length - 1]).toBeTruthy();
        if (blocked) {
          await route.fulfill({
            status: 409,
            contentType: "application/json",
            body: JSON.stringify({
              code: "PHYSICAL_CHALLENGE_GROWTH_ALREADY_EARNED",
              message: "This performer already earned Strength growth for the current simulation date. No Momentum was charged.",
            }),
          });
          return;
        }
        await gate;
        committed = true;
        if (responseLoss && keys.length === 1) {
          await route.fulfill({ status: 500, contentType: "application/json", body: '{"message":"Response unavailable"}' });
          return;
        }
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(result) });
      } else {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
          enabled: !recordsOnly, history_truncated: false, recent_results: committed ? [result] : [],
          challenges: recordsOnly ? [] : [{ id: "weighted_form_advanced", name: "Weighted form: advanced", base_force: 50,
            required_force: 60, momentum_cost: 30, ruleset_version: "physical_weighted_form_v2" }],
        }) });
      }
    });
    await page.goto("/decisions");
    if (recordsOnly) {
      await expect(page.getByText("Strength increased from 20 to 21 (+1).")).toBeVisible();
      await expect(page.getByRole("link", { name: "View canonical physical challenge" })).toBeVisible();
      await expect(page.getByRole("button", { name: "Attempt physical challenge" })).toHaveCount(0);
      return;
    }
    await page.getByRole("combobox", { name: "Physical challenge", exact: true }).selectOption("weighted_form_advanced");
    await page.getByLabel("Challenge performer").selectOption("agent-1");
    await page.getByRole("button", { name: "Attempt physical challenge" }).click();
    if (blocked) {
      await expect(page.getByText(/No Momentum was charged\./)).toBeVisible();
      await expect(page.getByRole("link", { name: "View canonical physical challenge" })).toHaveCount(0);
      expect(keys).toHaveLength(1);
      expect(body).toEqual({ performer_agent_id: "agent-1", challenge_id: "weighted_form_advanced" });
      return;
    }
    await expect(page.getByText("Challenge pending. No result or growth is committed yet.")).toBeVisible();
    await expect(page.getByLabel("Challenge performer")).toBeDisabled();
    expect(body).toEqual({ performer_agent_id: "agent-1", challenge_id: "weighted_form_advanced" });
    release();
    if (responseLoss) {
      await expect(page.getByRole("button", { name: "Retry same challenge attempt" })).toBeVisible();
      await page.reload();
      await expect(page.getByLabel("Challenge performer")).toHaveValue("agent-1");
      await page.getByRole("button", { name: "Retry same challenge attempt" }).click();
      await expect(page.getByRole("button", { name: "Start another paid attempt" })).toBeVisible();
      expect(keys).toEqual([keys[0], keys[0]]);
    }
    await expect(page.getByRole("status").filter({ hasText: `Chosen performer: Weighted form: advanced — ${outcome}` })).toBeVisible();
    await expect(page.getByText("Recorded simulation date: 2026-12-29.")).toBeVisible();
    const growthMessage = growthStatus === "earned"
      ? "Strength increased from 20 to 21 (+1)."
      : growthStatus === "daily_limit_reached"
        ? "No Strength growth: this performer already earned an increase for this simulation date."
        : growthStatus === "attribute_cap"
          ? "No Strength growth: Strength is already at its cap."
          : "No Strength growth: this challenge failed.";
    await expect(page.getByText(growthMessage)).toBeVisible();
    await expect(page.getByRole("link", { name: "View canonical physical challenge" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    await context.setOffline(true);
    await expect(page.getByText(/Physical training results are not cached offline/)).toBeVisible();
    await expect(page.getByRole("link", { name: "View canonical physical challenge" })).toHaveCount(0);
  });
}

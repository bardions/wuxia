import { expect, test } from "@playwright/test";
import type { BrowserContext, Page } from "@playwright/test";
import { guestAccessibleRouteMatrix, routeGuardMatrix } from "../../lib/route-access";
import { getSafeReturnPath } from "../../lib/auth/return-path";
import { AgentDevelopmentSchema } from "../../lib/api-schemas";
import AxeBuilder from "@axe-core/playwright";

test("development contract rejects unsupported attributes and inconsistent growth", () => {
  const growth = {
    previous_value: 0,
    gained_value: 5,
    new_value: 5,
    source_event_id: "event-wisdom",
    source_occurred_at: "2026-12-03T12:00:00Z",
    ruleset_version: "wisdom_assigned_research_v1",
  };
  const wisdom = {
    status: "available",
    value: 5,
    max_value: 100,
    recent_changes: [growth],
    history_truncated: false,
  };
  expect(AgentDevelopmentSchema.safeParse({ wisdom }).success).toBe(true);
  const discovery = {
    ...wisdom,
    status: "available",
    value: 1,
    recent_changes: [{
      ...growth,
      gained_value: 1,
      new_value: 1,
      ruleset_version: "discovery_artifact_recovery_v1",
    }],
  };
  expect(AgentDevelopmentSchema.safeParse({ wisdom, discovery }).success).toBe(true);
  const exploration = {
    ...wisdom,
    recent_changes: [{
      ...growth,
      gained_value: 5,
      new_value: 5,
      ruleset_version: "exploration_route_traversal_v1",
    }],
  };
  expect(AgentDevelopmentSchema.safeParse({ wisdom, discovery, exploration }).success).toBe(true);

  expect(AgentDevelopmentSchema.safeParse({ wisdom, perception: wisdom, strength: wisdom }).success).toBe(true);
  for (const payload of [
    { wisdom, endurance: wisdom },
    { wisdom, strength: { status: "available", value: 5 } },
    { wisdom: { ...wisdom, strength: 5 } },
    { wisdom: { ...wisdom, recent_changes: [{ ...growth, attribute_key: "strength" }] } },
    { wisdom: { ...wisdom, recent_changes: [{ ...growth, new_value: 6 }] } },
    { wisdom: { ...wisdom, recent_changes: [{ ...growth, previous_value: 100 }] } },
  ]) {
    expect(AgentDevelopmentSchema.safeParse(payload).success, JSON.stringify(payload)).toBe(false);
  }
});

const localOrigins = [
  "http://127.0.0.1:3000",
  "http://localhost:3000",
  "http://127.0.0.1:13000",
  "http://localhost:13000",
];

async function seedSession(page: Page, context: BrowserContext, sectAge = 1) {
  await page.route("**/api/auth/operator-eligibility", (route) => route.fulfill({ json: { eligible: false } }));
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
  // Defaults for reads that every test does not care about; a test's own route overrides these.
  await page.route("**/api/backend/api/v1/daily-chronicles**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
  });
  await page.route("**/api/backend/api/v1/agents/*/memories**", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
  });
}

test.describe("Alpha route smoke", () => {
  test("Sprint 33 Story Threads and Annals keep route names consistent and recovery honest", async ({ page, context }) => {
    await page.route("**/api/backend/**", (route) => route.fulfill({ json: [] }));
    await seedSession(page, context, 20);
    await page.goto("/story-chains");
    await expect(page.getByRole("heading", { level: 1, name: "Story Threads", exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "Story Threads", exact: true }).filter({ visible: true }))
      .toHaveAttribute("aria-current", "page");
    await expect(page.getByRole("link", { name: "Annals", exact: true }).filter({ visible: true }))
      .toHaveAttribute("href", "/archive");
    await expect(page.getByText(/Future steps appear only after their events are recorded/)).toBeVisible();
    await page.goto("/forgot-password");
    await expect(page.getByRole("heading", { name: "Password recovery unavailable" })).toBeVisible();
    await expect(page.getByText(/No recovery email has been sent/)).toBeVisible();
    await page.getByRole("link", { name: "Return to sign in" }).click();
    await expect(page).toHaveURL(/\/login$/);
  });

  for (const theme of ["light", "dark"]) {
    for (const width of [390, 1440]) {
      test(`Sprint 33 Settings and operator navigation at ${width}px in ${theme}`, async ({ page, context }, testInfo) => {
        await page.route("**/api/backend/**", (route) => route.fulfill({ json: [] }));
        await seedSession(page, context, 20);
        await page.addInitScript((value) => localStorage.setItem("wuxia_theme", value), theme);
        await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
        await page.goto("/settings");
        await expect(page.getByRole("heading", { name: "Keeper's Settings" })).toBeVisible();
        await expect(page.getByText(/Parchment light and ink dark themes/)).toBeVisible();
        await expect(page.getByText(/Dark mode first/)).toHaveCount(0);
        await expect(page.getByRole("link", { name: "Operations Gate" })).toHaveCount(0);
        await page.route("**/api/auth/operator-eligibility", (route) => route.fulfill({ json: { eligible: true } }));
        await page.reload();
        if (width === 390) {
          await page.getByRole("navigation", { name: "Mobile Navigation" }).locator("summary").click();
        }
        await expect(page.getByRole("link", { name: "Operations Gate" }).filter({ visible: true })).toBeVisible();
        const signOut = page.getByRole("button", { name: "Sign out", exact: true });
        await signOut.focus();
        await expect(signOut).toBeFocused();
        expect((await signOut.boundingBox())!.height).toBeGreaterThanOrEqual(44);
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
        const accessibility = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
        expect(accessibility.violations).toEqual([]);
        if (width === 390) {
          await page.getByRole("navigation", { name: "Mobile Navigation" }).locator("summary").click();
        }
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.screenshot({ path: testInfo.outputPath(`sprint33-settings-${width}-${theme}.png`), fullPage: true });
        await page.evaluate(() => window.dispatchEvent(new Event("wuxia:session-data-reset")));
        await expect(page.getByRole("link", { name: "Operations Gate" })).toHaveCount(0);
        await page.route("**/api/auth/operator-eligibility", (route) => route.fulfill({ status: 503, json: { error: "Unavailable" } }));
        await page.reload();
        await expect(page.getByRole("link", { name: "Operations Gate" })).toHaveCount(0);
      });
    }
  }

  for (const failure of ["network", "403", "503"]) {
    test(`Sprint 33 logout ${failure} clears private local data without claiming sign-out and retries`, async ({ page, context }) => {
      await page.route("**/api/backend/**", (route) => route.fulfill({ json: [] }));
      await seedSession(page, context, 20);
      let attempts = 0;
      await page.route("**/api/auth/logout", (route) => {
        attempts += 1;
        if (attempts > 1) return route.fulfill({ status: 204 });
        return failure === "network" ? route.abort("failed") : route.fulfill({ status: Number(failure) });
      });
      await page.goto("/settings");
      await page.evaluate(async () => {
        const cache = await caches.open("wuxia-data-cache-v2");
        await cache.put("/private-sprint33", new Response("private"));
      });
      await page.getByRole("button", { name: "Sign out", exact: true }).click();
      await expect(page.getByRole("alert").filter({ hasText: "server sign-out was not confirmed" })).toBeVisible();
      await expect(page).toHaveURL(/\/settings$/);
      expect(await page.evaluate(() => caches.has("wuxia-data-cache-v2"))).toBe(false);
      await page.getByRole("button", { name: "Sign out", exact: true }).click();
      await expect(page).toHaveURL(/\/login$/);
      expect(attempts).toBe(2);
    });
  }

  test("Sprint 33 missing-refresh logout explains local-only sign-out and directs to login", async ({ page, context }) => {
    await page.route("**/api/backend/**", (route) => route.fulfill({ json: [] }));
    await seedSession(page, context, 20);
    await page.route("**/api/auth/logout", (route) => route.fulfill({
      status: 409,
      json: { error: { code: "AUTH_REFRESH_TOKEN_MISSING", message: "Could not revoke server session." } },
    }));
    await page.goto("/settings");
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
    await expect(page.getByRole("alert").filter({ hasText: "server session revocation could not be confirmed" })).toBeVisible();
    await expect(page.getByRole("alert").filter({ hasText: "server session may remain active" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Return to sign in" })).toHaveAttribute("href", "/login");
    await expect(page.getByRole("button", { name: "Signed out on this device" })).toBeDisabled();
    await expect(page).toHaveURL(/\/settings$/);
  });

  for (const [theme, width] of [["light", 390], ["light", 1440], ["dark", 390], ["dark", 1440]] as const) {
    const clipboard = theme === "light" ? "missing" : "rejected";
    test(`Sprint 33 Annals ${clipboard} clipboard and Threads at ${width}px in ${theme}`, async ({ page, context }, testInfo) => {
      await page.route("**/api/backend/**", (route) => route.fulfill({ json: [] }));
      await seedSession(page, context, 20);
      await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
      await page.addInitScript((value) => localStorage.setItem("wuxia_theme", value), theme);
      await page.route("**/api/backend/api/v1/archive/epoch-summary", (route) => route.fulfill({ json: {
        start_year: 1, end_year: 1, total_snapshots: 1, dominant_realm_sects: ["Cloud Peak Sect"],
        total_tournaments_held: 0, total_ruins_conquered: 0, epoch_narrative: "A recorded spring.",
      } }));
      await page.route("**/api/backend/api/v1/archive/snapshots", (route) => route.fulfill({ json: [{
        id: "snapshot-s33", year: 1, season: "spring", sect_records: [], landmark_influence_maps: [],
        major_milestone_headlines: ["Recorded turning point"], realm_chronicle: "A recorded spring.",
        created_at: "2026-09-01T00:00:00Z",
      }] }));
      await page.addInitScript((mode) => {
        Object.defineProperty(navigator, "clipboard", { configurable: true, value: mode === "missing" ? undefined : {
          writeText: async () => { throw new DOMException("Permission denied", "NotAllowedError"); },
        } });
      }, clipboard);
      await page.goto("/archive");
      await expect(page.getByRole("heading", { level: 1, name: "Annals", exact: true })).toBeVisible();
      await page.getByRole("button", { name: "Export Epoch Annal" }).click();
      await expect(page.getByRole("alert").filter({ hasText: "Text could not be copied" })).toBeVisible();
      await expect(page.getByRole("textbox", { name: "Recorded export text" })).toHaveValue(/A recorded spring/);
      await expect(page.getByRole("button", { name: "Copied Annal!" })).toHaveCount(0);
      await page.getByRole("button", { name: "Share Chronicle" }).click();
      await expect(page.getByRole("textbox", { name: "Recorded export text" })).toHaveValue(/Recorded turning point/);
      await expect(page.getByRole("button", { name: "Copied!", exact: true })).toHaveCount(0);
      await page.getByRole("textbox", { name: "Recorded export text" }).focus();
      await expect(page.getByRole("textbox", { name: "Recorded export text" })).toBeFocused();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      await page.screenshot({ path: testInfo.outputPath(`sprint33-annals-${width}-${theme}.png`), fullPage: true });
      await page.evaluate(() => {
        Object.defineProperty(navigator, "clipboard", { configurable: true, value: {
          writeText: async (text: string) => localStorage.setItem("sprint33-copied-text", text),
        } });
      });
      await page.getByRole("button", { name: "Export Epoch Annal" }).click();
      await expect(page.getByRole("button", { name: "Copied Annal!" })).toBeVisible();
      expect(await page.evaluate(() => localStorage.getItem("sprint33-copied-text"))).toContain("A recorded spring");
      await expect(page.getByRole("textbox", { name: "Recorded export text" })).toHaveCount(0);
      await page.getByRole("button", { name: "Share Chronicle" }).click();
      await expect(page.getByRole("status").filter({ hasText: "Chronicle text copied." })).toBeVisible();
      expect(await page.evaluate(() => localStorage.getItem("sprint33-copied-text"))).toContain("Recorded turning point");
      for (const name of ["Copied!", "Download .txt"]) {
        expect((await page.getByRole("button", { name, exact: true }).boundingBox())!.height).toBeGreaterThanOrEqual(44);
      }
      const downloadPromise = page.waitForEvent("download");
      await page.getByRole("button", { name: /Download/i }).click();
      const download = await downloadPromise;
      expect(download.suggestedFilename()).toBe("realm-chronicle-year-1-spring.txt");
      await page.evaluate(() => {
        Object.defineProperty(URL, "createObjectURL", { configurable: true, value: () => { throw new Error("Download unavailable"); } });
      });
      await page.getByRole("button", { name: /Download/i }).click();
      await expect(page.getByRole("alert").filter({ hasText: "Download could not be started" })).toBeVisible();
      await expect(page.getByRole("textbox", { name: "Recorded export text" })).toHaveValue(/Recorded turning point/);
      await page.goto("/story-chains");
      await expect(page.getByRole("heading", { level: 1, name: "Story Threads", exact: true })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      await page.screenshot({ path: testInfo.outputPath(`sprint33-threads-${width}-${theme}.png`), fullPage: true });
    });
  }

  test("Sprint 31 mobile Decisions is primary, compact and More is keyboard recoverable", async ({ page, context }, testInfo) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/player", async (route) => {
      await route.fulfill({ json: {
        id: "player-1", username: "keeper", email: "keeper@example.com",
        sects: [{ id: "sect-1", name: "Cloud Peak Fellowship of the Long Mountain Gate and the Northern River",
          tier: "mortal", sect_age: 3, founding_responses_completed: 6, momentum_current: 72, momentum_cap: 100 }],
      } });
    });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/decisions");
    const navigation = page.getByRole("navigation", { name: "Mobile Navigation" });
    const decisionsLink = navigation.getByRole("link", { name: "Decisions", exact: true });
    await expect(decisionsLink).toHaveAttribute("aria-current", "page");
    const firstAction = page.getByRole("button", { name: /Train a Disciple/ });
    await expect(firstAction).toBeVisible();
    const actionBox = await firstAction.boundingBox();
    expect(actionBox!.y).toBeLessThanOrEqual(440);
    expect(actionBox!.y + actionBox!.height).toBeLessThan((await navigation.boundingBox())!.y);
    for (const control of await navigation.locator("a:visible, summary:visible").all()) {
      const box = await control.boundingBox();
      expect(box!.height).toBeGreaterThanOrEqual(44);
      expect(box!.width).toBeGreaterThanOrEqual(44);
    }
    await page.screenshot({ path: testInfo.outputPath("sprint31-decisions-mobile.png"), fullPage: true });
    await page.getByRole("region", { name: "Available decisions" }).getByRole("button").last().focus();
    await expect.poll(async () => {
      const focused = await page.locator(":focus").boundingBox();
      return focused!.y + focused!.height;
    }).toBeLessThanOrEqual((await navigation.boundingBox())!.y);
    const more = navigation.locator("summary").filter({ hasText: "More" });
    await expect(navigation.getByRole("link", { name: "Settings", exact: true })).not.toBeVisible();
    await more.focus();
    await page.keyboard.press("Enter");
    await expect(navigation.getByRole("link", { name: "Settings", exact: true })).toBeVisible();
    await page.keyboard.press("Tab");
    await page.keyboard.press("Escape");
    await expect(more).toBeFocused();
    await expect(navigation.getByRole("link", { name: "Settings", exact: true })).not.toBeVisible();
    await more.click();
    await navigation.getByRole("link", { name: "Settings", exact: true }).click();
    await expect(page).toHaveURL(/\/settings$/);
    await expect(page.getByRole("navigation", { name: "Mobile Navigation" }).locator("summary")).toHaveAttribute("aria-current", "page");
    await page.setViewportSize({ width: 320, height: 700 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    await page.setViewportSize({ width: 768, height: 900 });
    expect(await page.getByRole("main").evaluate((main) =>
      Number.parseFloat(getComputedStyle(main).paddingBottom))).toBeGreaterThanOrEqual(112);
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto("/decisions");
    await expect(page.getByRole("navigation", { name: "Mobile Navigation" })).not.toBeVisible();
    await expect(page.locator("aside").getByRole("link", { name: "Decisions", exact: true })).toHaveAttribute("aria-current", "page");
    await page.screenshot({ path: testInfo.outputPath("sprint31-decisions-desktop.png"), fullPage: true });
  });

  for (const age of [1, 20]) {
    test(`Sprint 31 orientation follows founding eligibility (day ${age})`, async ({ page, context }) => {
      await seedSession(page, context, age);
      await page.setViewportSize({ width: 390, height: 844 });
      await page.goto("/");
      const navigation = page.getByRole("navigation", { name: "Mobile Navigation" });
      if (age === 1) {
        await expect(navigation.getByRole("link", { name: "Decisions", exact: true })).toHaveCount(0);
        await page.getByRole("button", { name: /Respond and follow the consequence/ }).click();
        await expect(page.getByRole("heading", { name: /Step 3: Respond/ })).toBeVisible();
        await expect(page.getByRole("link", { name: "Return to Today", exact: true }).first()).toHaveAttribute("href", "/#today-response");
      } else {
        await page.getByRole("button", { name: /Review a daily decision/ }).click();
        await expect(page.getByRole("link", { name: "Open Decisions", exact: true })).toHaveAttribute("href", "/decisions");
        await expect(page.getByRole("link", { name: "Return to Today", exact: true })).toHaveCount(0);
      }
    });
  }

  test.beforeEach(async ({ page }) => {
    await page.route("**/api/backend/api/v1/sects/culture**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "null" });
    });
    await page.route("**/api/backend/api/v1/sect-actions/active**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/sects/*/story-issue", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          snapshot_id: "snapshot-empty",
          policy_version: "story-issue-v1",
          as_of_simulation_date: null,
          main_story: null,
          secondary_stories: [],
          character_updates: [],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/sects/*/evolution", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "{}" });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/agents/*/development", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          wisdom: {
            status: "not_started",
            value: null,
            max_value: 100,
            recent_changes: [],
            history_truncated: false,
          },
        }),
      });
    });
  });

  for (const theme of ["light", "dark"]) {
    for (const width of [390, 1440]) {
      test(`Sprint 29 reading contrast and reflow (${theme}, ${width})`, async ({ page, context }, testInfo) => {
        await page.setViewportSize({ width, height: 844 });
        await page.addInitScript((value) => localStorage.setItem("wuxia_theme", value), theme);
        await seedSession(page, context, 20);
        await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
          await route.fulfill({ json: [{
            id: "chronicle-s29", event_id: "event-s29", sect_id: "sect-1",
            narrative: "The record keeps a quiet account of the day's practice.",
            generation_mode: "deterministic_low_value", used_fallback: true,
            generated_at: "2026-09-01T08:00:00Z",
          }] });
        });
        await page.goto("/");
        await page.evaluate((value) => document.documentElement.setAttribute("data-theme", value), theme);
        const hero = page.getByTestId("today-chronicle");
        await expect(hero).toBeVisible();
        await expect(hero.getByText("The record keeps a quiet account of the day's practice.")).toBeVisible();
        await expect(hero.getByRole("heading", { level: 1 })).toHaveCount(1);
        const measure = async () => hero.evaluate((element) => {
          const rgb = (value: string) => value.match(/[\d.]+/g)!.slice(0, 3).map(Number);
          const luminance = (value: number[]) => value.map((channel) => {
            const c = channel / 255;
            return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
          }).reduce((sum, channel, index) => sum + channel * [0.2126, 0.7152, 0.0722][index], 0);
          const background = luminance(rgb(getComputedStyle(element).backgroundColor));
          return ["--text-primary", "--text-secondary", "--text-muted", "--gold"].map((token) => {
            const probe = document.createElement("span");
            probe.style.color = `var(${token})`;
            element.append(probe);
            const foreground = luminance(rgb(getComputedStyle(probe).color));
            probe.remove();
            return { token, ratio: (Math.max(background, foreground) + 0.05) / (Math.min(background, foreground) + 0.05) };
          });
        });
        const contrast = await measure();
        for (const result of contrast) expect(result.ratio, result.token).toBeGreaterThanOrEqual(4.5);
        console.log(`Sprint 29 ${theme} ${width} contrast: ${JSON.stringify(contrast)}`);
        await testInfo.attach("measured-contrast", { body: JSON.stringify(contrast), contentType: "application/json" });
        await page.screenshot({ path: testInfo.outputPath("theme-after.png"), fullPage: true });
        await hero.evaluate((element) => { element.style.backgroundColor = "rgba(248,241,223,0.68)"; });
        await page.screenshot({ path: testInfo.outputPath("original-hero-surface-reconstruction.png"), fullPage: true });
        await hero.evaluate((element) => { element.style.removeProperty("background-color"); });
        const readingRoom = hero.getByRole("link", { name: "Open Reading Room" });
        await readingRoom.focus();
        await expect(readingRoom).toBeFocused();
        expect(await readingRoom.evaluate((element) => getComputedStyle(element).outlineStyle)).not.toBe("none");
        const scan = await new AxeBuilder({ page }).include('[data-testid="today-chronicle"]').include('nav').withRules(["color-contrast"]).analyze();
        expect(scan.violations, JSON.stringify(scan.violations)).toEqual([]);
        if (width === 390) {
          for (const link of await page.getByRole("navigation", { name: "Mobile Navigation" }).getByRole("link").all()) {
            const box = await link.boundingBox();
            expect(box?.height).toBeGreaterThanOrEqual(44);
            expect(box?.width).toBeGreaterThanOrEqual(44);
          }
        }
        for (const name of ["Toggle guide view", "Dismiss guide"]) {
          const box = await page.getByRole("button", { name }).boundingBox();
          expect(box?.width).toBeGreaterThanOrEqual(44);
          expect(box?.height).toBeGreaterThanOrEqual(44);
        }
        await page.setViewportSize({ width: 320, height: 844 });
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
      });
    }
  }

  for (const theme of ["light", "dark"]) {
    test(`Sprint 29 Sect link and Archive seasons (${theme})`, async ({ page, context }) => {
      await page.addInitScript((value) => localStorage.setItem("wuxia_theme", value), theme);
      await seedSession(page, context, 20);
      await page.goto("/sect");
      const mastery = page.getByRole("link", { name: "Mastery Ladder" }).first();
      await expect(mastery).toBeVisible();
      const box = await mastery.boundingBox();
      expect(box?.height).toBeGreaterThanOrEqual(44);
      await mastery.hover();
      await mastery.focus();
      const linkScan = await new AxeBuilder({ page }).include('a[href="/sect/evolution"]').withRules(["color-contrast"]).analyze();
      expect(linkScan.violations, JSON.stringify(linkScan.violations)).toEqual([]);
      await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
        await route.fulfill({ json: ["spring", "summer", "autumn", "winter"].map((season, index) => ({
          id: `snapshot-${index}`, year: 1, season, sect_records: [], landmark_influence_maps: [],
          major_milestone_headlines: [], realm_chronicle: "A recorded season.", created_at: "2026-09-01T00:00:00Z",
        })) });
      });
      await page.goto("/archive");
      await expect(page.getByRole("heading", { level: 1, name: "Annals" })).toBeVisible();
      await expect(page.getByTestId("archive-season")).toHaveCount(5);
      const scan = await new AxeBuilder({ page }).include('[data-testid="archive-season"]').withRules(["color-contrast"]).analyze();
      expect(scan.violations, JSON.stringify(scan.violations)).toEqual([]);
    });
  }

  test("Sprint 29 registration errors identify their fields", async ({ page }) => {
    await page.goto("/register");
    await page.getByRole("button", { name: "Create account" }).click();
    for (const name of ["username", "email", "password", "terms"]) {
      const field = page.locator(`[name="${name}"]`);
      await expect(field).toHaveAttribute("aria-invalid", "true");
      const description = await field.getAttribute("aria-describedby");
      expect(description?.split(" ")).toContain(`${name}-error`);
      await expect(page.locator(`#${name}-error`)).toBeVisible();
    }
    const scan = await new AxeBuilder({ page }).analyze();
    expect(scan.violations.filter((item) => item.impact === "critical" || item.impact === "serious"), JSON.stringify(scan.violations)).toEqual([]);
  });

  test("Sprint 29 decision dialog contains focus and restores it on Escape", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.emulateMedia({ reducedMotion: "reduce", forcedColors: "active" });
    await page.goto("/decisions");
    const trigger = page.getByRole("button", { name: /Support Archive Research/ });
    await trigger.click();
    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    expect(await dialog.evaluate((element) => element.contains(document.activeElement))).toBe(true);
    for (let index = 0; index < 12; index++) {
      await page.keyboard.press(index % 2 ? "Shift+Tab" : "Tab");
      expect(await dialog.evaluate((element) => element.contains(document.activeElement))).toBe(true);
    }
    await page.keyboard.press("Escape");
    await expect(dialog).toHaveCount(0);
    await expect(trigger).toBeFocused();
  });

  test("guest route-guard matrix redirects all authenticated route examples", async ({ page }) => {
    test.setTimeout(90_000);
    for (const group of routeGuardMatrix) {
      for (const routePath of group.paths) {
        await page.goto(routePath);
        const redirectedUrl = new URL(page.url());
        expect(redirectedUrl.pathname, routePath).toBe("/login");
        expect(redirectedUrl.searchParams.get("next"), routePath).toBe(routePath);
      }
    }
  });

  for (const prestige of [undefined, 0, 120]) {
    test(`Sprint 30 standing uses only recorded prestige (${prestige ?? "missing"})`, async ({ page, context }) => {
      await seedSession(page, context, 20);
      await page.route("**/api/backend/api/v1/player", async (route) => {
        await route.fulfill({ json: {
          id: "player-1", username: "keeper", email: "keeper@example.com",
          arrival_letter_completed_at: "2026-09-01T00:00:00Z",
          sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "immortal", sect_age: 20,
            momentum_current: 72, momentum_cap: 100, momentum_lifetime_total: 1000, prestige }],
        } });
      });
      await page.goto("/");
      const label = prestige == null ? "Standing unavailable" : prestige === 0 ? "Unknown Grotto" : "Established Provincial Power";
      await expect(page.getByText(label, { exact: true }).first()).toBeVisible();
      await expect(page.getByText("Legendary Immortal Sanctuary", { exact: true })).toHaveCount(0);
    });
  }

  test("Sprint 30 durable completed founding survives failed recent reads and enables evolution early", async ({ page, context }) => {
    await seedSession(page, context, 3);
    await page.route("**/api/backend/api/v1/player", async (route) => {
      await route.fulfill({ json: {
        id: "player-1", username: "keeper", email: "keeper@example.com",
        arrival_letter_completed_at: "2026-09-01T00:00:00Z",
        sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "mortal", sect_age: 3,
          founding_responses_completed: 6, momentum_current: 72, momentum_cap: 100 }],
      } });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => { await route.fulfill({ status: 503, json: { message: "Unavailable" } }); });
    let evolutionCalls = 0;
    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
      evolutionCalls++;
      await route.fulfill({ json: {} });
    });
    await page.goto("/");
    await expect(page.getByTestId("today-chronicle")).toBeVisible();
    await expect.poll(() => evolutionCalls).toBeGreaterThan(0);
    await expect(page.getByRole("link", { name: "Decisions", exact: true })).toBeVisible();
    await page.goto("/sect/evolution");
    await expect(page.getByRole("heading", { name: "That chapter has not arrived." })).toHaveCount(0);
  });

  test("Sprint 30 directional unchanged relationships and negative deltas do not invent factions", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ json: ["Ren", "Mei"].map((name, index) => ({
        id: `agent-${index}`, sect_id: "sect-1", name, cultivation_stage: "foundation", loyalty: 0.8, qi_affinity: 0.5,
      })) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ json: [0, -30].map((delta, index) => ({
        id: `rel-${index}`, source_agent_id: "agent-0", target_agent_id: "agent-1",
        relationship_event_id: `event-${index}`, delta,         old_type: "friend", new_type: index === 1 ? "enemy" : "friend",
        old_strength: 50, new_strength: 50 + delta, interaction_kind: "teaching",
        occurred_at: "2026-09-01T00:00:00Z", story_hook: "A recorded exchange.",
      })) });
    });
    await page.goto("/relationships");
    await expect(page.getByText("Ren toward Mei", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("Friend · unchanged", { exact: true })).toBeVisible();
    await page.goto("/gossip");
    await expect(page.getByRole("heading", { name: "Ren toward Mei: negative recorded relationship change" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Ren toward Mei: unchanged recorded relationship change" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Suspicion" })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Admiration" })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Tensions" })).toHaveCount(0);
    await expect(page.getByText("Recorded relationship change", { exact: true })).toHaveCount(2);
    await expect(page.getByRole("button", { name: /Faction/ })).toHaveCount(0);
    await expect(page.getByText("Faction Friction", { exact: true })).toHaveCount(0);
  });

  test("post-founding Today shows the sourced ongoing situation without replacing unknown people", async ({ page, context }) => {
    const interactions: string[] = [];
    await page.route("**/api/backend/api/v1/sects/*/story-issue/interactions", async (route) => {
      interactions.push(route.request().postDataJSON().interaction);
      await route.fulfill({ status: 200, contentType: "application/json", body: '{"recorded":true}' });
    });
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-mei", sect_id: "sect-1", name: "Mei", cultivation_stage: "foundation", loyalty: 0.8, qi_affinity: 0.7 },
          { id: "agent-elder", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "foundation", loyalty: 0.9, qi_affinity: 0.8 },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/story-issue", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          snapshot_id: "snapshot-1",
          policy_version: "story-issue-v1",
          as_of_simulation_date: "2026-11-02",
          main_story: {
            thread_id: "thread-1",
            status: "open",
            root_event_id: "event-root",
            source_event_ids: ["event-root", "event-latest"],
            participant_ids: ["agent-mei", "agent-missing"],
            unresolved_question: "What changes after this recorded disagreement?",
            unresolved_consequence_event_id: "event-root",
            latest_event_id: "event-latest",
            latest_event_type: "conflict",
            occurred_at: "2026-11-02T08:00:00Z",
          },
          secondary_stories: [],
          character_updates: [],
        }),
      });
    });

    await page.goto("/");

    await expect(page.getByTestId("story-issue-main")).toContainText("What changes after this recorded disagreement?");
    await expect(page.getByTestId("story-issue-main").getByRole("link", { name: "Mei" })).toHaveAttribute("href", "/agents/agent-mei");
    await expect(page.getByTestId("story-issue-main").getByRole("link", { name: "Open person record" })).toHaveAttribute("href", "/agents/agent-missing");
    await expect(page.getByRole("link", { name: "Opening event" })).toHaveAttribute("href", "/story-chains/event-root");
    await expect(page.getByRole("link", { name: "Latest event" })).toHaveAttribute("href", "/story-chains/event-latest");
    await expect(page.getByTestId("story-issue-panel").getByText("Elder Ren", { exact: true })).toHaveCount(0);
    await expect.poll(() => interactions).toContain("viewed");
    await page.getByRole("button", { name: "Clear", exact: true }).click();
    await expect.poll(() => interactions).toContain("comprehension_clear");
    expect(interactions).not.toContain("comprehension_unclear");
  });

  test("disabled Story Issue rollout preserves prior Today without querying issues", async ({ page, context }) => {
    test.skip(process.env.NEXT_PUBLIC_STORY_ISSUES_ENABLED !== "false", "Requires the disabled deployment configuration");
    await seedSession(page, context, 20);
    let issueReads = 0;
    await page.route("**/api/backend/api/v1/sects/*/story-issue", async (route) => {
      issueReads += 1;
      await route.abort();
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "No Chronicle prose recorded" })).toBeVisible();
    await expect(page.getByTestId("story-issue-panel")).toHaveCount(0);
    expect(issueReads).toBe(0);
  });

  test("post-founding Today distinguishes a quiet issue from a failed read and retries", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let issueReads = 0;
    await page.route("**/api/backend/api/v1/sects/sect-1/story-issue", async (route) => {
      issueReads += 1;
      if (issueReads === 1) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          snapshot_id: "snapshot-empty",
          policy_version: "story-issue-v1",
          as_of_simulation_date: "2026-11-02",
          main_story: null,
          secondary_stories: [],
          character_updates: [],
        }),
      });
    });

    await page.goto("/");
    await expect(page.getByText("Current situations could not be loaded.")).toBeVisible();
    await expect(page.getByTestId("story-issue-quiet")).toHaveCount(0);
    await page.getByRole("button", { name: "Retry situations" }).click();
    await expect(page.getByTestId("story-issue-quiet")).toBeVisible();
    expect(issueReads).toBe(2);
  });

  test("founding Today does not request or render the post-founding Story Issue", async ({ page, context }) => {
    await seedSession(page, context, 1);
    let issueReads = 0;
    await page.route("**/api/backend/api/v1/sects/*/story-issue", async (route) => {
      issueReads += 1;
      await route.fulfill({ status: 200, contentType: "application/json", body: "{}" });
    });

    await page.goto("/");

    await expect(page.getByText("The first situation is waiting for your attention.")).toBeVisible();
    await expect(page.getByTestId("story-issue-panel")).toHaveCount(0);
    expect(issueReads).toBe(0);
  });

  test("guest route-guard matrix leaves public auth routes accessible", async ({ page }) => {
    for (const route of guestAccessibleRouteMatrix) {
      await page.goto(route.path);
      await expect(page.getByRole("heading", { name: route.heading })).toBeVisible();
      expect(new URL(page.url()).pathname).toBe(route.path);
    }
  });

  test("password recovery clearly reports that no reset service is available", async ({ page }) => {
    await page.goto("/forgot-password");

    await expect(page.getByRole("heading", { name: "Password recovery unavailable" })).toBeVisible();
    await expect(page.getByRole("status")).toContainText("No recovery email has been sent.");
    await expect(page.getByRole("link", { name: "Return to sign in" })).toHaveAttribute("href", "/login");
    await expect(page.getByRole("textbox", { name: "Email" })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Send recovery link" })).toHaveCount(0);
  });

  test("login return targets stay on the same origin", () => {
    const origin = "https://chronicles.example";
    expect(getSafeReturnPath("/notifications?page=2#unread", origin)).toBe("/notifications?page=2#unread");
    expect(getSafeReturnPath("https://attacker.example/collect", origin)).toBe("/");
    expect(getSafeReturnPath("//attacker.example/collect", origin)).toBe("/");
    expect(getSafeReturnPath("/\\attacker.example/collect", origin)).toBe("/");
  });

  test("malformed player payload reaches the route error state instead of appearing sectless", async ({ page, context }) => {
    await seedSession(page, context, 1);
    await page.route("**/api/backend/api/v1/player", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ id: "player-1", username: "keeper", email: "keeper@example.com", sects: "not-an-array" }),
      });
    });

    await page.goto("/");
    await expect(page.getByRole("heading", { name: "This page could not be read." })).toBeVisible();
    await expect(page.getByText("Create a sect to begin your chronicle.")).toHaveCount(0);
  });

  test("malformed event payload does not become an empty Today state", async ({ page, context }) => {
    await seedSession(page, context, 1);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "event-invalid", event_type: 3, severity: "unknown", occurred_at: "not-a-date" }]),
      });
    });

    await page.goto("/");
    await expect(page.getByRole("heading", { name: "This page could not be read." })).toBeVisible();
    await expect(page.getByText("No Chronicle prose is recorded for this entry yet.")).toHaveCount(0);
  });

  test("first-session Today explains the real loop and shows server states", async ({ page, context }) => {
    await seedSession(page, context, 1);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "event-orientation",
          sect_id: "sect-1",
          event_type: "sect_founded",
          context: { scene: "Elder Ren asks Mei to demonstrate the first form.", response_options: [{ kind: "encourage", label: "Encourage Mei", description: "Give her room to try." }] },
          occurred_at: "2026-10-22T08:00:00Z",
          participants: [{ agent_id: "agent-2", role: "disciple" }],
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.9, qi_affinity: 0.8, traits: [{ role: "founding_elder" }], goals: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", loyalty: 0.8, qi_affinity: 0.7, traits: [], goals: [] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([{ id: "chronicle-1", sect_id: "sect-1", event_id: "event-orientation", narrative: "Mei began the first form as Ren watched.", generation_mode: "deterministic_low_value", used_fallback: true, generated_at: "2026-10-22T08:00:00Z" }]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/sect-actions/active**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "action-pending-1",
          sect_id: "sect-1",
          action: "grouped_expedition",
          status: "committed",
          timing_era: "early_sect",
          submitted_at: "2026-10-22T08:00:00Z",
          expected_return_at: "2026-10-23T12:30:00Z",
              completed_at: null,
          consequence: "The scouting party is still away.",
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/sects/culture?**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ sect_id: "sect-1", culture_slug: "wuxia", locale: "en-US", display_name: "Wuxia", theme: "ink-wash" }),
      });
    });

    await page.goto("/");
    await expect(page.getByText("First-session orientation")).toBeVisible();
    await expect(page.getByRole("button", { name: /Read the Chronicle/ })).toBeVisible();
    await expect(page.getByText(/not advanced by a button on this page/)).toBeVisible();
    await expect(page.getByRole("heading", { name: "Sect actions in progress" })).toBeVisible();
    await expect(page.getByText("The scouting party is still away.")).toBeVisible();
    await expect(page.getByText(/Expected Oct 23, 2026/)).toBeVisible();
    await expect(page.getByText(/Chronicle presentation: Wuxia · en-US/)).toBeVisible();
    await expect(page.getByText(/does not change simulation outcomes/)).toBeVisible();
  });

  test("Today exposes the chronicle entry point", async ({ page, context }) => {
    await page.setViewportSize({ width: 390, height: 844 });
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
            severity: 0.25,
            occurred_at: "2026-09-01T08:00:00Z",
            context: {
              scene: "At the first gathering, Elder Ren challenges Mei's account of what happened in the courtyard. Mei insists an important detail was missed; Li Shen watches as the circle falls quiet.",
              tension: "Mei wants the detail heard. Elder Ren wants to keep the circle disciplined without dismissing a useful observation.",
              story_hook: "Will Mei explain the missed detail when the circle responds?",
              what_changed: "Mei's objection interrupted the elder's account.",
              why_it_matters: "The first disagreement is now part of the founding record.",
              actor_reaction: "Mei waits to see whether anyone will let her finish.",
              witness_reaction: "Li Shen watches the elder before choosing where to stand.",
              future_hook: "Will Li Shen support Mei when she answers?",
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
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "chronicle-opening-1",
          event_id: "event-founding-1",
          sect_id: "sect-1",
          narrative: "The first gathering remembered Mei's account and Elder Ren's pause before answering.",
          generation_mode: "llm",
          used_fallback: false,
          generated_at: "2026-09-01T08:00:00Z",
        }]),
      });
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
    const inlineChronicle = page.getByTestId("today-chronicle-disclosure");
    await expect(inlineChronicle.getByText("Read today's Chronicle")).toBeVisible();
    await expect(inlineChronicle.getByText("Storyteller-rendered")).toBeVisible();
    await expect(inlineChronicle.getByText("The first gathering remembered", { exact: false })).toBeHidden();
    await inlineChronicle.getByText("Read today's Chronicle").click();
    await expect(inlineChronicle.getByText("The first gathering remembered", { exact: false })).toBeVisible();
    await expect(page.getByText("Response needed")).toBeVisible();
    await expect(page.getByText(/Elder Ren challenges Mei's account/)).toBeVisible();
    await expect(page.getByText(/Mei wants the detail heard/)).toBeVisible();
    await expect(page.getByText("Still unresolved: Will Mei explain the missed detail when the circle responds?", { exact: true })).toBeVisible();
    await expect(page.getByText("Li Shen watches the elder before choosing where to stand.")).toBeHidden();
    await page.getByText("More from this account").click();
    await expect(page.getByText("Li Shen watches the elder before choosing where to stand.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Choose who to respond to" })).toBeVisible();
    await expect(page.getByText("Who will you stand with?")).toBeVisible();
    await expect(page.getByText("How will you respond?")).toBeVisible();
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
    await expect(page.getByText("Daily Decisions").last()).toBeHidden();
  });

  test("Today labels deterministic Chronicle fallback without claiming storyteller authorship", async ({ page, context }) => {
    await seedSession(page, context, 1);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "chronicle-fallback-1",
          event_id: "event-routine-1",
          sect_id: "sect-1",
          narrative: "The record keeps a quiet account of the day's practice.",
          generation_mode: "deterministic_low_value",
          used_fallback: true,
          generated_at: "2026-09-01T08:00:00Z",
        }]),
      });
    });

    await page.goto("/");
    const disclosure = page.getByTestId("today-chronicle-disclosure");
    await expect(disclosure.getByText("Deterministic account")).toBeVisible();
    await expect(disclosure.getByText("Storyteller-rendered")).toHaveCount(0);
  });

  test("Operations renders alpha funnel and storyteller/worker failure metrics", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/admin/events/metrics/operational-dashboard**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          metric_date: "2026-10-23",
          queue_pending: 0,
          queue_processing: 0,
          queue_failed: 0,
          queue_dead_letter: 0,
          queue_published: 2,
          queue_oldest_pending_age_seconds: 0,
          chronicle_attempts: 2,
          chronicle_success_rate: 0.5,
          simulation_failures: 1,
          avg_chronicle_latency_seconds: 1.2,
          p95_chronicle_latency_seconds: 1.8,
          chronicle_open_rate: 0.5,
          notification_interaction_rate: 0,
          decision_completed_players: 1,
          return_after_consequence_players: 0,
          registration_players: 3,
          onboarding_completed_players: 2,
          daily_runs_enqueued_players: 2,
          action_submitted_players: 2,
          historical_sites_viewed_players: 1,
          expeditions_submitted_players: 1,
          expedition_results_viewed_players: 1,
          storyteller_fallbacks: 2,
          storyteller_failures: 1,
          worker_failure_ticks: 1,
          worker_failures: 2,
          registration_to_onboarding_rate: 0.8,
          onboarding_to_daily_run_rate: 0.75,
          action_to_chronicle_open_rate: 0.5,
          site_to_expedition_rate: 0.5,
          expedition_to_result_rate: 1.0,
          avg_time_to_first_chronicle_seconds: 600,
          daily_return_rate: 0,
          d1_return_rate: 0,
          d7_return_rate: 0,
          alerts: [],
        }),
      });
    });
    await page.goto("/operations");
    await expect(page.getByRole("heading", { name: "Alpha Funnel" })).toBeVisible();
    await expect(page.getByText("Registered", { exact: true })).toBeVisible();
    await expect(page.getByText("Storyteller Failures", { exact: true })).toBeVisible();
    await expect(page.getByText("Worker Failure Ticks", { exact: true })).toBeVisible();
    await expect(page.getByText("Unique players · 2026-10-23")).toBeVisible();
    await expect(page.getByText("Registration → Onboarding", { exact: true })).toBeVisible();
    await expect(page.getByText("Time to First Chronicle", { exact: true })).toBeVisible();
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

  test("Historical Sites route exposes one main landmark and 44px primary form controls", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/sects/sect-1/historical-sites", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "site-1",
          source_event_id: "event-site-1",
          site_kind: "archive_ruin",
          source_subject_id: "subject-1",
          origin_family: "discovery",
          region_id: "region-1",
          origin_sect_id: "sect-1",
          visibility_scope: "private",
          lifecycle_state: "ruined",
          version: 1,
          last_transition_event_id: null,
          has_resolution_profile: true,
          created_at: "2026-10-28T08:00:00Z",
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/expeditions", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "agent-leader",
          sect_id: "sect-1",
          name: "Mei",
          cultivation_stage: "foundation",
          loyalty: 0.8,
          qi_affinity: 0.7,
          traits: [],
          goals: [],
        }]),
      });
    });

    await page.goto("/historical-sites");
    await expect(page.getByRole("heading", { name: "Recorded Sites" })).toBeVisible();
    await expect(page.getByRole("main")).toHaveCount(1);
    for (const control of [
      page.locator("select"),
      page.getByRole("button", { name: "Submit expedition" }),
    ]) {
      const box = await control.boundingBox();
      expect(box).not.toBeNull();
      if (box) {
        expect(box.width).toBeGreaterThanOrEqual(44);
        expect(box.height).toBeGreaterThanOrEqual(44);
      }
    }
  });

  test("relationship filter chips meet the 44px touch target", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.goto("/relationships");
    const allFilter = page.getByRole("button", { name: "All", exact: true });
    const box = await allFilter.boundingBox();
    expect(box).not.toBeNull();
    if (box) {
      expect(box.width).toBeGreaterThanOrEqual(44);
      expect(box.height).toBeGreaterThanOrEqual(44);
    }
  });

  test("Dashboard reports refresh failure without replacing cached empty participants", async ({ page, context }) => {
    await page.clock.install();
    await seedSession(page, context, 20);
    let agentRequests = 0;
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      agentRequests += 1;
      if (agentRequests > 1) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(Array.from({ length: 6 }, (_, index) => ({
          id: `founding-response-${index}`,
          sect_id: "sect-1",
          event_type: "teaching_exchange",
          severity: 0.3,
          occurred_at: `2026-09-${String(index + 1).padStart(2, "0")}T08:00:00Z`,
          context: { system: "founding_era", resolution_mode: "immediate" },
          participants: [{ agent_id: "founder", role: "disciple" }],
        }))),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    let actionRequests = 0;
    await page.route("**/api/backend/api/v1/sect-actions/active**", async (route) => {
      actionRequests += 1;
      if (actionRequests > 1) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/");
    await expect(page.getByText("No founding participant links are available in this record.")).toBeVisible();
    await page.clock.fastForward(31_000);
    await context.setOffline(true);
    await context.setOffline(false);

    await expect(page.getByText("Founding participant refresh failed; cached results are unchanged.")).toBeVisible();
    await expect(page.getByText("No founding participant links are available in this record.")).toBeVisible();
    await expect(page.getByText("Scheduled action refresh failed; cached results are unchanged.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Sect actions in progress" })).toHaveCount(0);
    expect(agentRequests).toBeGreaterThan(1);
    expect(actionRequests).toBeGreaterThan(1);
  });

  test("early Today can retry a failed Chronicle read", async ({ page, context }) => {
    await seedSession(page, context, 1);
    let chronicleRequests = 0;
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      chronicleRequests += 1;
      if (chronicleRequests < 3) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "chronicle-early-retry", sect_id: "sect-1", event_id: "event-early-retry", narrative: "The recovered Chronicle records the first lesson.", generated_at: "2026-09-01T08:00:00Z" }]),
      });
    });

    await page.goto("/");
    await expect(page.getByRole("alert").filter({ hasText: "Chronicle prose could not be loaded." })).toBeVisible();
    await page.getByRole("button", { name: "Retry Chronicle" }).click();
    await expect(page.getByText("The recovered Chronicle records the first lesson.").first()).toBeVisible();
    expect(chronicleRequests).toBe(3);
  });

  test("server decision previews control cost, availability, and estimates", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let canExecute = true;
    let previewBodies: Record<string, unknown>[] = [];
    let submittedBody: Record<string, unknown> | undefined;
    await page.route("**/api/backend/api/v1/sects/sect-1/actions/preview", async (route) => {
      const body = route.request().postDataJSON() as Record<string, unknown>;
      previewBodies.push(body);
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          action: body.action,
          cost: 27.5,
          momentum_before: 60,
          momentum_after: canExecute ? 32.5 : null,
          can_execute: canExecute,
          blocking_reason: canExecute ? null : "Blocked by server policy.",
          timing_era: "early_sect",
          estimated_return_at: "2099-06-16T12:30:00Z",
          expected_outcomes: ["Server-recorded training action"],
          risks: ["Other priorities receive less relative attention."],
          impacted_factions: ["Training disciples"],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/sect-actions", async (route) => {
      submittedBody = route.request().postDataJSON() as Record<string, unknown>;
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          player_id: "player-1",
          action: "train_disciple",
          cost: 27.5,
          momentum_before: 60,
          momentum_after: 32.5,
          momentum_current: 32.5,
          qi_current: 0,
          occurred_at: "2099-06-15T10:00:00Z",
          status: "committed",
          expected_return_at: "2099-06-16T12:30:00Z",
        }),
      });
    });

    await page.goto("/decisions");
    await page.getByRole("button", { name: /Train a Disciple/ }).click();
    await expect(page.getByText("27.5%", { exact: true })).toBeVisible();
    await expect(page.getByText("10% Momentum", { exact: true })).toHaveCount(0);
    await expect(page.getByText("Estimated Return if committed", { exact: true })).toBeVisible();
    await expect(page.locator('time[datetime="2099-06-16T12:30:00Z"]')).toBeVisible();
    await expect(page.getByText("Server-recorded training action")).toBeVisible();
    await context.setOffline(true);
    await expect(page.getByText("Decisions are read-only offline. Reconnect before confirming or retrying an action.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Unavailable offline" })).toBeDisabled();
    expect(submittedBody).toBeUndefined();
    await context.setOffline(false);
    await page.getByRole("button", { name: "Confirm decision" }).click();
    await expect(page.getByText("Decision recorded.")).toBeVisible();
    expect(previewBodies[0]).toEqual({ action: "train_disciple" });
    expect(submittedBody).toMatchObject({ sect_id: "sect-1", action: "train_disciple" });
    expect(submittedBody).not.toHaveProperty("sect_size");
    expect(submittedBody).not.toHaveProperty("efficiency_bonus");

    await page.getByRole("button", { name: "Close", exact: true }).click();
    canExecute = false;
    await page.getByRole("button", { name: /Send an Expedition/ }).click();
    await expect(page.getByText("Blocked by server policy.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Not available yet" })).toBeDisabled();
    expect(previewBodies.at(-1)).toEqual({ action: "expedition" });
  });

  test("decision preview failure blocks commit and can be retried", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let previewAttempts = 0;
    await page.route("**/api/backend/api/v1/sects/sect-1/actions/preview", async (route) => {
      previewAttempts += 1;
      if (previewAttempts === 1) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "preview unavailable" }) });
        return;
      }
      if (previewAttempts === 2) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ sect_id: "sect-1", action: "train_disciple", cost: "not-a-number" }),
        });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          action: "train_disciple",
          cost: 10,
          momentum_before: 72,
          momentum_after: 62,
          can_execute: true,
          timing_era: "early_sect",
          estimated_return_at: null,
          expected_outcomes: ["A canonical sect action will be recorded."],
          risks: [],
          impacted_factions: [],
        }),
      });
    });

    await page.goto("/decisions");
    await page.getByRole("button", { name: /Train a Disciple/ }).click();
    await expect(page.getByRole("alert").filter({ hasText: "Decision preview could not be loaded." })).toBeVisible();
    await expect(page.getByRole("button", { name: "Preview unavailable" })).toBeDisabled();
    await page.getByRole("button", { name: "Retry preview" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "Decision preview could not be loaded." })).toBeVisible();
    await expect(page.getByRole("button", { name: "Preview unavailable" })).toBeDisabled();
    await page.getByRole("button", { name: "Retry preview" }).click();
    await expect(page.getByText("10%", { exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "Confirm decision" })).toBeEnabled();
    expect(previewAttempts).toBe(3);
  });

  test("expired decision preview requires refresh without claiming an outcome is pending", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let previewAttempts = 0;
    await page.route("**/api/backend/api/v1/sects/sect-1/actions/preview", async (route) => {
      previewAttempts += 1;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          action: "train_disciple",
          cost: 10,
          momentum_before: 72,
          momentum_after: 62,
          can_execute: true,
          timing_era: "early_sect",
          estimated_return_at: previewAttempts === 1 ? "2020-01-01T12:00:00Z" : "2099-06-16T12:30:00Z",
          expected_outcomes: [],
          risks: [],
          impacted_factions: [],
        }),
      });
    });

    await page.goto("/decisions");
    await page.getByRole("button", { name: /Train a Disciple/ }).click();
    await expect(page.getByText("Preview estimate expired; refresh before committing.")).toBeVisible();
    await expect(page.getByText("Expected return time has passed; the outcome is still pending.")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Estimate expired" })).toBeDisabled();
    await page.getByRole("button", { name: "Refresh preview" }).click();
    await expect(page.locator('time[datetime="2099-06-16T12:30:00Z"]')).toBeVisible();
    await expect(page.getByRole("button", { name: "Confirm decision" })).toBeEnabled();
    expect(previewAttempts).toBe(2);
  });

  test("decision return timing is shown only when the server provides it", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let expectedReturnAt: string | undefined;
    let actionStatus: "committed" | "resolved" = "committed";
    let completedAt: string | undefined;
    await page.route("**/api/backend/api/v1/sects/sect-1/actions/preview", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          action: "train_disciple",
          cost: 10,
          momentum_before: 72,
          momentum_after: 62,
          can_execute: true,
          timing_era: "early_sect",
          estimated_return_at: null,
          expected_outcomes: [],
          risks: [],
          impacted_factions: [],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/sect-actions", async (route) => {
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          player_id: "player-1",
          action: "train_disciple",
          cost: 10,
          momentum_before: 72,
          momentum_after: 62,
          momentum_current: 62,
          qi_current: 0,
          occurred_at: "2099-06-15T10:00:00Z",
          event_id: "event-decision-1",
          status: actionStatus,
          ...(expectedReturnAt ? { expected_return_at: expectedReturnAt } : {}),
          ...(completedAt ? { completed_at: completedAt } : {}),
        }),
      });
    });

    await page.goto("/decisions");
    await page.getByRole("button", { name: /Train a Disciple/ }).click();
    await expect(page.getByRole("dialog")).toBeVisible();
    const closeDecisionReview = page.getByRole("button", { name: "Close decision review" });
    const closeDecisionBox = await closeDecisionReview.boundingBox();
    expect(closeDecisionBox).not.toBeNull();
    if (closeDecisionBox) {
      expect(closeDecisionBox.width).toBeGreaterThanOrEqual(44);
      expect(closeDecisionBox.height).toBeGreaterThanOrEqual(44);
    }
    await expect(page.getByText("Expected Return", { exact: true })).toHaveCount(0);
    await page.getByRole("button", { name: "Confirm decision" }).click();
    await expect(page.getByText("Decision recorded.")).toBeVisible();
    await expect(page.getByText("Expected Return", { exact: true })).toHaveCount(0);
    await expect(page.getByText(/\b(?:\d+h\s+)?\d+m remaining\b/)).toHaveCount(0);

    await page.getByRole("button", { name: "Close", exact: true }).click();
    expectedReturnAt = "2099-06-16T12:30:00Z";
    await page.getByRole("button", { name: /Train a Disciple/ }).click();
    await page.getByRole("button", { name: "Confirm decision" }).click();
    await expect(page.getByText("Expected Return", { exact: true })).toBeVisible();
    await expect(page.locator('time[datetime="2099-06-16T12:30:00Z"]')).toBeVisible();

    await page.getByRole("button", { name: "Close", exact: true }).click();
    expectedReturnAt = "2020-01-01T12:00:00Z";
    await page.getByRole("button", { name: /Train a Disciple/ }).click();
    await page.getByRole("button", { name: "Confirm decision" }).click();
    await expect(page.getByText("Expected return time has passed; the outcome is still pending.")).toBeVisible();
    await expect(page.getByText(/\b(?:\d+h\s+)?\d+m remaining\b/)).toHaveCount(0);

    await page.getByRole("button", { name: "Close", exact: true }).click();
    expectedReturnAt = "2099-06-16T12:30:00Z";
    actionStatus = "resolved";
    completedAt = "2099-06-16T12:00:00Z";
    await page.getByRole("button", { name: /Train a Disciple/ }).click();
    await page.getByRole("button", { name: "Confirm decision" }).click();
    await expect(page.getByText("Decision resolved.")).toBeVisible();
    await expect(page.getByText("Expected Return", { exact: true })).toHaveCount(0);
    await expect(page.getByText(/Return then to see what changed/)).toHaveCount(0);
    await expect(page.getByText("The recorded outcome is available.", { exact: true })).toBeVisible();
    await expect(page.getByText(/\b(?:\d+h\s+)?\d+m remaining\b/)).toHaveCount(0);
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
    await expect(page.locator("aside nav").getByRole("link", { name: "Today" })).toHaveAttribute("aria-current", "page");
    await expect(page.locator("aside nav").getByRole("link", { name: "Annals" })).toHaveCount(0);

    await page.setViewportSize({ width: 390, height: 844 });
    const mobileNavigation = page.getByRole("navigation", { name: "Mobile Navigation" });
    await expect(mobileNavigation.getByRole("link", { name: "Today" })).toHaveAttribute("aria-current", "page");
    await expect(mobileNavigation.getByRole("link", { name: "Annals" })).toHaveCount(0);
    await expect(mobileNavigation.getByRole("link", { name: "Decisions" })).toHaveCount(0);
    const mobileContentPadding = await page.getByRole("main").evaluate((main) =>
      Number.parseFloat(window.getComputedStyle(main).paddingBottom),
    );
    expect(mobileContentPadding).toBeGreaterThanOrEqual(112);
    await page.setViewportSize({ width: 1280, height: 900 });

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

    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "event-latest",
          sect_id: "sect-1",
          event_type: "teaching_exchange",
          severity: 0.7,
          context: {
            consequence: "Mei kept the lesson open for another student.",
            next_question: "Will she teach the next novice?",
          },
          simulation_date: "2026-09-07",
          occurred_at: "2026-09-07T08:00:00Z",
          participants: [{ agent_id: "agent-1", role: "teacher" }, { agent_id: "agent-2", role: "student" }],
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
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
          { id: "rel-1", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-latest", interaction_kind: "teaching_exchange", score_before: 24, score_after: 42, delta: 18, old_type: "distant", new_type: "respectful", story_hook: "The lesson created a moment neither could forget.", occurred_at: "2026-09-07T08:00:00Z" },
        ]),
      });
    });

    await page.goto("/agents");
    await expect(page.getByRole("heading", { name: "People of the Sect" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Lineage Tree" })).toBeVisible();
    await expect(page.getByText(/Founders & Elders/)).toBeVisible();
    await expect(page.getByRole("link", { name: /Elder Ren/i })).toBeVisible();
    await expect(page.getByText("Founding Elder").first()).toBeVisible();
    await expect(page.getByText("“”", { exact: true })).toHaveCount(0);
    await expect(page.getByText("Relationship changed").first()).toBeVisible();
    await expect(page.getByText("Distant to Respectful").first()).toBeVisible();
    await expect(page.getByText("Will she teach the next novice?").first()).toBeVisible();
    await expect(page.getByRole("link", { name: /Social & Gossip/i })).toHaveCount(0);
    await page.getByRole("button", { name: "Lineage Tree" }).click();
    await expect(page.getByRole("heading", { name: "Founding Cast & Recorded Mentor Bonds" })).toBeVisible();
    await expect(page.getByText("No explicit mentor bond is recorded yet.")).toBeVisible();
    await expect(page.getByText(/No mentor is assigned in the record for: Mei of the Reed Hall\./)).toBeVisible();
  });

  test("Sprint 32 People card keeps an absent participant event explicit", async ({ page, context }) => {
    await seedSession(page, context, 3);
    await page.route((url) => url.pathname === "/api/backend/api/v1/agents", async (route) => {
      await route.fulfill({ json: [
        { id: "agent-sparse-card", sect_id: "sect-1", name: "Han", cultivation_stage: "Breath Gathering", traits: [], goals: [] },
      ] });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ json: [] });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ json: [] });
    });

    await page.goto("/agents");
    const person = page.getByRole("link", { name: /Han Realm: Breath Gathering/ });
    await expect(person.getByText("No participant-linked event is available in this record.")).toBeVisible();
  });

  test("People roster distinguishes failed agent read from an empty roster", async ({ page, context }) => {
    await seedSession(page, context, 3);
    let allowAgents = false;
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      if (!allowAgents) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "agent-recovered", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [], goals: [] }]),
      });
    });

    await page.goto("/agents");
    await expect(page.getByText("No disciples found in this sect record.")).toHaveCount(0);
    await expect(page.getByText("People could not be loaded.")).toBeVisible();

    allowAgents = true;
    await page.getByRole("button", { name: "Retry", exact: true }).click();
    await expect(page.getByText("Mei", { exact: true }).first()).toBeVisible();
  });

  test("Arrival Letter stays open after completion failure and closes after retry succeeds", async ({ page, context }) => {
    await seedSession(page, context, 1);
    let arrivalCompletedAt: string | null = null;
    let completionAttempts = 0;
    const completionKeys: string[] = [];
    let releaseArrival = () => {};
    const arrivalGate = new Promise<void>((resolve) => { releaseArrival = resolve; });
    let signalArrivalRetry = () => {};
    const arrivalRetryReceived = new Promise<void>((resolve) => { signalArrivalRetry = resolve; });
    await page.route("**/api/backend/api/v1/player", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ id: "player-1", username: "keeper", email: "keeper@example.com", arrival_letter_completed_at: arrivalCompletedAt, sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "sky", sect_age: 1, momentum_current: 72, momentum_cap: 100 }] }),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([{ id: "agent-1", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [], goals: [] }]) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/player/onboarding/arrival-letter", async (route) => {
      completionAttempts += 1;
      completionKeys.push(route.request().headers()["idempotency-key"] || "");
      if (completionAttempts === 1) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "arrival completion failed" }) });
        return;
      }
      signalArrivalRetry();
      await arrivalGate;
      arrivalCompletedAt = "2026-09-28T00:00:00Z";
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ completed_at: arrivalCompletedAt }) });
    });

    await page.goto("/");
    await expect(page.getByText("Arrival Letter")).toBeVisible();
    await context.setOffline(true);
    await expect(page.getByText("Arrival cannot be recorded offline. Reconnect before entering Today.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Enter Today" })).toBeDisabled();
    expect(completionAttempts).toBe(0);
    await context.setOffline(false);
    await page.getByRole("button", { name: "Enter Today" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "arrival completion failed" })).toBeVisible();
    await expect(page.getByText("Arrival Letter")).toBeVisible();
    expect(await page.evaluate(() => window.localStorage.getItem("wuxia_arrival_letter_seen"))).not.toBe("true");

    await page.getByRole("button", { name: /Retry arrival completion/i }).click();
    await arrivalRetryReceived;
    await expect(page.getByRole("button", { name: "Recording arrival…" })).toBeDisabled();
    expect(completionAttempts).toBe(2);
    releaseArrival();
    await expect(page.getByText("Arrival Letter")).toHaveCount(0);
    expect(completionAttempts).toBe(2);
    expect(completionKeys[0]).toBeTruthy();
    expect(completionKeys[1]).toBe(completionKeys[0]);
  });

  test("People, Sect, and Annals show pending state before declaring records empty", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let releaseAgents: (() => void) | undefined;
    let holdAgents = false;
    const agentsGate = new Promise<void>((resolve) => { releaseAgents = resolve; });
    let releaseSect = () => {};
    let holdSect = false;
    const sectGate = new Promise<void>((resolve) => { releaseSect = resolve; });
    let releaseSnapshots = () => {};
    let holdSnapshots = false;
    const snapshotsGate = new Promise<void>((resolve) => { releaseSnapshots = resolve; });

    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      if (holdAgents) await agentsGate;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
      if (holdSect) await sectGate;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1", mastery_states: [], recent_discoveries: [], recent_identity_events: [] }) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      if (holdSect) await sectGate;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1" }) });
    });
    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      if (holdSnapshots) await snapshotsGate;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ start_year: 1, end_year: 1, total_snapshots: 0, dominant_realm_sects: [], total_tournaments_held: 0, total_ruins_conquered: 0, epoch_narrative: "No epoch narrative." }) });
    });

    holdAgents = true;
    await page.goto("/agents");
    await expect(page.getByText("Loading the sect roster…")).toBeVisible();
    await expect(page.getByText("No disciples found in this sect record.")).toHaveCount(0);
    holdAgents = false;
    releaseAgents?.();
    await expect(page.getByText("No disciples found in this sect record.")).toBeVisible();

    holdSect = true;
    await page.goto("/sect");
    await expect(page.getByText("Loading sect records…")).toBeVisible();
    holdSect = false;
    releaseSect();
    await expect(page.getByText("Identity not yet recorded").first()).toBeVisible();

    holdSnapshots = true;
    await page.goto("/archive");
    await expect(page.getByText("Loading archive records…")).toBeVisible();
    await expect(page.getByText("No snapshots for selected filter.")).toHaveCount(0);
    holdSnapshots = false;
    releaseSnapshots();
    await expect(page.getByText("No snapshots for selected filter.")).toBeVisible();
  });

  test("Sprint 32 dossier leads with one sourced moment and progressively discloses older history", async ({ page, context }, testInfo) => {
    await page.setViewportSize({ width: 390, height: 844 });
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
    await page.route((url) => url.pathname === "/api/backend/api/v1/agents", async (route) => {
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
            id: "event-earlier",
            sect_id: "sect-1",
            event_type: "training",
            severity: 0.2,
            simulation_date: "2026-09-05",
            occurred_at: "2026-09-05T08:00:00Z",
            context: { consequence: "An earlier recorded practice remains available." },
            participants: [{ agent_id: "agent-1", role: "mentor" }, { agent_id: "agent-2", role: "student" }],
          },
          {
            id: "event-1",
            sect_id: "sect-1",
            event_type: "teaching_exchange",
            severity: 0.4,
            simulation_date: "2026-09-06",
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

    await page.route("**/api/backend/api/v1/agents/agent-1/memories**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.goto("/agents/agent-1");
    await expect(page.getByText("Not yet recorded").first()).toBeVisible();
    await expect(page.getByText("Latest returned participant record")).toBeVisible();
    await expect(page.getByText("A promise between disciples changed the tone of the hall.")).toBeVisible();
    await expect(page.getByText(/Mentor/)).toBeVisible();
    await expect(page.getByRole("link", { name: "Open source event" })).toHaveAttribute("href", "/story-chains/event-1");
    await expect(page.getByText("This view uses the recent sect event feed and may not include a person's full history.")).toBeVisible();
    await expect(page.getByText("The vow became a private promise with visible social consequences for the sect.")).not.toBeVisible();
    await page.screenshot({ path: testInfo.outputPath("sprint32-dossier-mobile.png") });
    const moreFromRecord = page.getByText("More from this record", { exact: true });
    await moreFromRecord.focus();
    await page.keyboard.press("Enter");
    await expect(page.getByText("The vow became a private promise with visible social consequences for the sect.")).toBeVisible();
    await expect(page.getByText("Earlier participant history (1)")).toBeVisible();
    await expect(page.getByText("An earlier recorded practice remains available.")).not.toBeVisible();
    await page.keyboard.press("Enter");
    await page.getByText("View recorded development details", { exact: true }).click();
    await expect(page.getByText(/No starting score is assumed/)).toBeVisible();
    await page.getByText("Earlier participant history (1)", { exact: true }).click();
    await expect(page.getByText("An earlier recorded practice remains available.")).toBeVisible();
    await expect(page.getByText("Milestone Summary")).toHaveCount(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await page.getByText("View recorded development details", { exact: true }).click();
    await page.getByText("Earlier participant history (1)", { exact: true }).click();

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.evaluate(() => {
      if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
    });
    await expect(page.getByText("Latest returned participant record")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(1440);
    await page.screenshot({ path: testInfo.outputPath("sprint32-dossier-desktop.png") });

    await page.goto("/notifications");
    await expect(page.getByText("Consequence loop")).toBeVisible();
    await expect(page.getByRole("heading", { name: "A promise between disciples begins to alter the sect." }).first()).toBeVisible();
  });

  test("Sprint 32 sparse dossier states that no participant event is available", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route((url) => url.pathname === "/api/backend/api/v1/agents", async (route) => {
      await route.fulfill({ json: [
        { id: "agent-sparse", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [], goals: [] },
      ] });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ json: [] });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ json: [] });
    });
    await page.route("**/api/backend/api/v1/agents/agent-sparse/memories**", async (route) => {
      await route.fulfill({ json: [] });
    });

    await page.goto("/agents/agent-sparse");
    await expect(page.getByRole("heading", { name: "No participant-linked event appears in the available record" })).toBeVisible();
    await expect(page.getByText("Earlier participant history", { exact: false })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Open source event" })).toHaveCount(0);
  });

  test("agent profile reports roster failure instead of claiming the person is missing", async ({ page, context }) => {
    await seedSession(page, context);
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
    });

    await page.goto("/agents/agent-1");

    await expect(page.getByText("The sect roster could not be loaded.")).toBeVisible();
    await expect(page.getByRole("heading", { level: 1, name: "Character Dossier" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Person Not In Available Roster" })).toHaveCount(0);
  });

  test("agent dossier shows Wisdom growth with its committed source event", async ({ page, context }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await seedSession(page, context);
    await page.route("**/api/backend/api/v1/agents?*", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "agent-wisdom",
            sect_id: "sect-1",
            name: "Mei",
            cultivation_stage: "Breath Gathering",
            loyalty: 0.8,
            qi_affinity: 0.7,
            traits: [],
            goals: [],
          },
        ]),
      });
    });
    await page.route(
      "**/api/backend/api/v1/agents/agent-wisdom/development",
      async (route) => {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            wisdom: {
              status: "available",
              value: 5,
              max_value: 100,
              recent_changes: [
                {
                  previous_value: 0,
                  gained_value: 5,
                  new_value: 5,
                  source_event_id: "event-research-1",
                  source_occurred_at: "2026-09-08T02:00:00Z",
                  ruleset_version: "wisdom_assigned_research_v1",
                },
              ],
              history_truncated: false,
            },
          }),
        });
      },
    );
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/agents/agent-wisdom");

    await page.getByText("View recorded development details", { exact: true }).click();
    await expect(page.getByRole("heading", { name: "Wisdom" })).toBeVisible();
    await expect(page.getByText("Recorded development", { exact: true })).toBeVisible();
    await expect(page.getByText("Permanent recorded value: 5 / 100", { exact: true })).toBeVisible();
    await expect(page.getByText("0 to 5 (+5)", { exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "Open source event" })).toHaveAttribute(
      "href",
      "/story-chains/event-research-1",
    );
    await expect(
      page.getByText(/repeating eligible research may still contribute/i),
    ).toBeVisible();

    await page.setViewportSize({ width: 1440, height: 900 });
    await expect(page.getByRole("region", { name: "Wisdom", exact: true })).toBeVisible();

    await page.route(
      "**/api/backend/api/v1/agents/agent-wisdom/development",
      async (route) => {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            wisdom: {
              status: "available",
              value: 100,
              max_value: 100,
              recent_changes: [
                {
                  previous_value: 95,
                  gained_value: 5,
                  new_value: 100,
                  source_event_id: "event-research-cap",
                  source_occurred_at: "2026-09-09T02:00:00Z",
                  ruleset_version: "wisdom_assigned_research_v1",
                },
              ],
              history_truncated: false,
            },
          }),
        });
      },
    );
    await page.reload();
    await page.getByText("View recorded development details", { exact: true }).click();
    await expect(page.getByText("At cap", { exact: true })).toBeVisible();
    await expect(page.getByText("Permanent recorded value: 100 / 100", { exact: true })).toBeVisible();
  });

  test("agent dossier distinguishes not-started Wisdom from a read failure", async ({
    page,
    context,
  }) => {
    await seedSession(page, context);
    await page.route("**/api/backend/api/v1/agents?*", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "agent-wisdom-not-started",
            sect_id: "sect-1",
            name: "Mei",
            cultivation_stage: "Breath Gathering",
            loyalty: 0.8,
            qi_affinity: 0.7,
            traits: [],
            goals: [],
          },
        ]),
      });
    });
    await page.route(
      "**/api/backend/api/v1/agents/agent-wisdom-not-started/development",
      async (route) => {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            wisdom: {
              status: "not_started",
              value: null,
              max_value: 100,
              recent_changes: [],
              history_truncated: false,
            },
          }),
        });
      },
    );
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/agents/agent-wisdom-not-started");
    await page.getByText("View recorded development details", { exact: true }).click();

    const developmentPanel = page.getByRole("region", { name: "Wisdom", exact: true });
    await expect(developmentPanel.getByText("Not yet recorded")).toBeVisible();
    await expect(developmentPanel.getByText(/No starting score is assumed/)).toBeVisible();
    await expect(developmentPanel.getByRole("progressbar")).toHaveCount(0);
    await expect(page.getByRole("heading", { name: "Endurance", exact: true })).toHaveCount(0);
  });

  for (const [name, status, value, extra] of [
    ["available value", "available", null, {}],
    ["not_started value", "not_started", 5, {}],
    ["unsupported attribute", "available", 5, { strength: { status: "available", value: 5 } }],
  ] as const) {
    test(`agent dossier rejects inconsistent Wisdom ${name}`, async ({ page, context }) => {
      await seedSession(page, context);
      await page.route("**/api/backend/api/v1/agents?*", async (route) => {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify([{
            id: "agent-wisdom-invalid",
            sect_id: "sect-1",
            name: "Mei",
            cultivation_stage: "Breath Gathering",
            loyalty: 0.8,
            qi_affinity: 0.7,
            traits: [],
            goals: [],
          }]),
        });
      });
      await page.route(
        "**/api/backend/api/v1/agents/agent-wisdom-invalid/development",
        async (route) => {
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({
              ...extra,
              wisdom: {
                status,
                value,
                max_value: 100,
                recent_changes: [],
                history_truncated: false,
              },
            }),
          });
        },
      );

      await page.goto("/agents/agent-wisdom-invalid");

      const panel = page.getByRole("region", { name: "Attribute Development", exact: true });
      await expect(panel.getByText("Character development could not be loaded.")).toBeVisible();
      await expect(panel.getByText("Not yet recorded")).toHaveCount(0);
      await expect(panel.getByRole("progressbar")).toHaveCount(0);
    });
  }

  test("agent dossier keeps development read failures distinct from no history", async ({
    page,
    context,
  }) => {
    await seedSession(page, context);
    await page.route("**/api/backend/api/v1/agents?*", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "agent-wisdom-error",
            sect_id: "sect-1",
            name: "Mei",
            cultivation_stage: "Breath Gathering",
            loyalty: 0.8,
            qi_affinity: 0.7,
            traits: [],
            goals: [],
          },
        ]),
      });
    });
    await page.route(
      "**/api/backend/api/v1/agents/agent-wisdom-error/development",
      async (route) => {
        await route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({ detail: "unavailable" }),
        });
      },
    );
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/agents/agent-wisdom-error");

    const developmentPanel = page.locator(
      'section[aria-labelledby="character-development-heading"]',
    );
    await expect(
      developmentPanel.getByText("Character development could not be loaded."),
    ).toBeVisible();
    await expect(developmentPanel.getByText("Not yet recorded")).toHaveCount(0);
    await expect(developmentPanel.getByRole("button", { name: "Retry" })).toBeVisible();
  });

  for (const width of [390, 1440]) {
    test(`Sprint 27 dossier explains all supported development at ${width}px without offline evidence`, async ({ page, context }) => {
      await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
      await seedSession(page, context);
      await page.route("**/api/backend/api/v1/agents?*", (route) => route.fulfill({
        status: 200, contentType: "application/json",
        body: JSON.stringify([{ id: "agent-development", sect_id: "sect-1", name: "Mei",
          cultivation_stage: "mortal", loyalty: 0.8, qi_affinity: 0.5, traits: [], goals: [] }]),
      }));
      const record = (key: string, value: number) => ({
        status: "available", value, max_value: 100, history_truncated: key === "strength",
        recent_changes: [{
          previous_value: value - 1, gained_value: 1, new_value: value,
          source_event_id: `source-${key}`, source_occurred_at: "2026-12-29T12:00:00Z",
          ruleset_version: key === "strength" ? "physical_weighted_form_v2" : `${key}_v1`,
        }],
      });
      let failRead = false;
      let accessLost = false;
      await page.route("**/api/backend/api/v1/agents/agent-development/development", (route) => route.fulfill({
        status: accessLost ? 403 : failRead ? 503 : 200, contentType: "application/json",
        body: accessLost || failRead ? '{"detail":"Unavailable"}' : JSON.stringify({
          wisdom: { status: "not_started", value: null, max_value: 100, history_truncated: false, recent_changes: [] },
          discovery: record("discovery", 1), exploration: record("exploration", 2),
          perception: record("perception", 3), survival: record("survival", 4), strength: record("strength", 100),
        }),
      }));
      await page.goto("/agents/agent-development");
      const panel = page.getByRole("region", { name: "Attribute Development", exact: true });
      await expect(panel.getByRole("heading", { name: "Supported development at a glance" })).toBeVisible();
      await expect(panel.getByRole("heading", { name: "Strength", exact: true })).toBeVisible();
      await expect(panel.getByText("99 to 100 (+1)", { exact: true }).first()).toBeVisible();
      await panel.getByText("View recorded development details", { exact: true }).focus();
      await page.keyboard.press("Enter");
      for (const key of ["wisdom", "discovery", "exploration", "perception", "survival", "strength"]) {
        const name = key[0].toUpperCase() + key.slice(1);
        const section = panel.getByRole("region", { name, exact: true });
        await expect(section.getByRole("heading", { name, exact: true })).toBeVisible();
        if (key === "wisdom") {
          await expect(section.getByText("Not yet recorded")).toBeVisible();
          await expect(section.getByText(/Permanent recorded value/)).toHaveCount(0);
        } else {
          await expect(section.getByRole("link", { name: "Open source event" }))
            .toHaveAttribute("href", `/story-chains/source-${key}`);
        }
        await section.getByText(`What ${name} can change`, { exact: true }).click();
        await expect(section.getByText(/Historical growth does not prove the rule is enabled now/)).toBeVisible();
      }
      await expect(panel.getByText("At cap", { exact: true })).toBeVisible();
      await expect(panel.getByText(/Showing the 10 most recent changes/)).toBeVisible();
      await expect(panel.getByRole("heading", { name: /Endurance|Luck|Resources/ })).toHaveCount(0);
      for (const control of await panel.locator("summary, button, a").all()) {
        const bounds = await control.boundingBox();
        expect(bounds?.height).toBeGreaterThanOrEqual(44);
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      failRead = true;
      await panel.getByRole("button", { name: "Refresh development", exact: true }).click();
      await expect(panel.getByText(/Development could not be refreshed/)).toBeVisible();
      await expect(panel.getByText("Permanent recorded value: 100 / 100")).toBeVisible();
      failRead = false;
      await panel.getByRole("button", { name: "Retry", exact: true }).click();
      await expect(panel.getByText(/Development could not be refreshed/)).toHaveCount(0);
      accessLost = true;
      await panel.getByRole("button", { name: "Refresh development", exact: true }).click();
      await expect(panel.getByText(/no longer available to this account/)).toBeVisible();
      await expect(panel.getByRole("link", { name: "Open source event" })).toHaveCount(0);
      accessLost = false;
      await panel.getByRole("button", { name: "Retry", exact: true }).click();
      await expect(panel.getByText(/no longer available to this account/)).toHaveCount(0);
      await context.setOffline(true);
      await expect(panel.getByText(/Character development is private and not available offline/)).toBeVisible();
      await expect(panel.getByRole("link", { name: "Open source event" })).toHaveCount(0);
      await expect(panel.getByText(/Permanent recorded value/)).toHaveCount(0);
    });
  }

  test("Sprint 27 development drops a previous account's record during session reset", async ({ page, context }) => {
    await seedSession(page, context);
    await page.route("**/api/backend/api/v1/agents?*", (route) => route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify([{ id: "agent-session", sect_id: "sect-1", name: "Mei",
        cultivation_stage: "mortal", loyalty: 0.8, qi_affinity: 0.5, traits: [], goals: [] }]),
    }));
    let owner = "player-1";
    await page.route("**/api/backend/api/v1/player", (route) => route.fulfill({
      status: 200, contentType: "application/json", body: JSON.stringify({
        id: owner, username: "keeper", email: "keeper@example.test",
        arrival_letter_completed_at: "2026-09-01T00:00:00Z",
        sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "mortal", momentum_current: 72, momentum_cap: 100 }],
      }),
    }));
    await page.route("**/api/backend/api/v1/agents/agent-session/development", (route) => route.fulfill({
      status: 200, contentType: "application/json", body: JSON.stringify({
        wisdom: { status: "available", value: owner === "player-1" ? 5 : 9, max_value: 100,
          history_truncated: false, recent_changes: [] },
      }),
    }));
    await page.goto("/agents/agent-session");
    await page.getByText("View recorded development details", { exact: true }).click();
    await expect(page.getByText("Permanent recorded value: 5 / 100")).toBeVisible();
    owner = "player-2";
    await page.evaluate(() => window.dispatchEvent(new CustomEvent("wuxia:session-data-reset")));
    await expect(page.getByText("Permanent recorded value: 5 / 100")).toHaveCount(0);
    await page.getByRole("link", { name: "Back to Lineage Roster" }).click();
    await page.goto("/agents/agent-session");
    await page.getByText("View recorded development details", { exact: true }).click();
    await expect(page.getByText("Permanent recorded value: 9 / 100")).toBeVisible();
    await expect(page.getByText("Permanent recorded value: 5 / 100")).toHaveCount(0);
  });

  test("agent profile keeps a page heading when the player read fails", async ({ page, context }) => {
    await seedSession(page, context);
    await page.route("**/api/backend/api/v1/player", async (route) => {
      await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
    });

    await page.goto("/agents/agent-1");

    await expect(page.getByRole("heading", { level: 1, name: "Character Dossier" })).toBeVisible();
    await expect(page.getByText("The current sect could not be loaded.")).toBeVisible();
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
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "event-old", sect_id: "sect-1", event_type: "ritual", severity: 0.2, context: { headline: "Earlier turning point", consequence: "The hall first gathered." }, simulation_date: "2026-09-01", occurred_at: "2026-09-01T00:00:00Z", participants: [{ agent_id: "agent-1", role: "witness" }] },
          { id: "event-new", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.7, context: { headline: "Latest turning point", consequence: "Mei passed the lesson onward." }, simulation_date: "2026-09-14", occurred_at: "2026-09-14T00:00:00Z", participants: [{ agent_id: "agent-2", role: "teacher" }] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.9, qi_affinity: 0.7, traits: [], goals: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", loyalty: 0.8, qi_affinity: 0.6, traits: [], goals: [] },
        ]),
      });
    });

    await page.goto("/archive");
    await expect(page.getByRole("heading", { name: "The Living Timeline" })).toBeVisible();
    await expect(page.getByTestId("annals-turning-point").first().getByRole("heading", { name: "Latest turning point" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Mei" })).toHaveAttribute("href", "/agents/agent-2");
    await expect(page.getByRole("heading", { name: "Annals of the Living Realm" })).toBeVisible();
    await expect(page.getByText("Major Historical Turning Points")).toBeVisible();
    await expect(page.getByText("What the sects became")).toBeVisible();
    await expect(page.getByRole("link", { name: "Annals" }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: /Sect & Traditions/i })).toHaveCount(0);
  });

  test("Annals distinguishes failed snapshot read from an empty archive", async ({ page, context }) => {
    await seedSession(page, context, 10);
    let allowSnapshots = false;
    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      if (!allowSnapshots) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "snapshot-retry", year: 1, season: "spring", sect_records: [], landmark_influence_maps: [], major_milestone_headlines: ["Recovered archive entry"], realm_chronicle: "The recovered seasonal chronicle.", created_at: "2026-09-01T00:00:00Z" }]),
      });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ start_year: 1, end_year: 1, total_snapshots: 0, dominant_realm_sects: [], total_tournaments_held: 0, total_ruins_conquered: 0, epoch_narrative: "No epoch narrative." }) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1" }) });
    });

    await page.goto("/archive");
    await expect(page.getByText("Archive snapshots could not be loaded.")).toBeVisible();
    await expect(page.getByText("No snapshots for selected filter.")).toHaveCount(0);

    allowSnapshots = true;
    await page.getByRole("button", { name: /Retry snapshots/i }).click();
    await expect(page.getByText("Recovered archive entry")).toBeVisible();
  });

  test("Annals dossier distinguishes failed public record from missing title", async ({ page, context }) => {
    await seedSession(page, context, 10);
    let allowDossier = false;
    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ start_year: 1, end_year: 1, total_snapshots: 0, dominant_realm_sects: [], total_tournaments_held: 0, total_ruins_conquered: 0, epoch_narrative: "No epoch narrative." }) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      if (!allowDossier) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1", sect_name: "Cloud Peak Sect", historical_title: "Recovered Annal Title", legacy_milestones: [] }) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/archive");
    await page.getByRole("button", { name: /Public Sect Dossier/i }).click();
    await expect(page.getByText("Public sect dossier could not be loaded.")).toBeVisible();
    await expect(page.getByText("No historical title recorded")).toHaveCount(0);

    allowDossier = true;
    await page.getByRole("button", { name: /Retry dossier/i }).click();
    await expect(page.getByText("Recovered Annal Title")).toBeVisible();
  });

  test("Annals timeline distinguishes failed event read from an empty timeline", async ({ page, context }) => {
    await seedSession(page, context, 10);
    let allowEvents = false;
    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ start_year: 1, end_year: 1, total_snapshots: 0, dominant_realm_sects: [], total_tournaments_held: 0, total_ruins_conquered: 0, epoch_narrative: "No epoch narrative." }) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1" }) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      if (!allowEvents) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([{ id: "event-annals-recovered", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.3, occurred_at: "2026-09-08T00:00:00Z", context: { consequence: "The recovered event entered the archive." }, participants: [] }]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/archive");
    await expect(page.getByText("Archive events could not be refreshed.")).toBeVisible();
    await expect(page.getByText("The timeline is unavailable until canonical events can be read.")).toBeVisible();
    await expect(page.getByText("The next page waits for the next canonical event.")).toHaveCount(0);

    allowEvents = true;
    await page.getByRole("button", { name: "Retry events" }).click();
    await expect(page.getByText("The recovered event entered the archive.")).toBeVisible();
  });

  test("Day 20 exposes Sect history as a narrative interpretation surface", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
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
    await expect(page.getByRole("heading", { name: "The Character of the Sect" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Founders & Elders" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Traditions" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Institutions" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Reputation" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Historical Milestones" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "What We Are Becoming" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Mastery Ladder", exact: true }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: /Sect & Traditions/i }).first()).toBeVisible();
  });

  test("Sect empty dossier uses explicit not-recorded states", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/sects/**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ sect_id: "sect-1", mastery_states: [], recent_discoveries: [], recent_identity_events: [] }),
      });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1" }) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/sect");

    await expect(page.getByText("Identity not yet recorded").first()).toBeVisible();
    await expect(page.getByText("No tradition has entered the record yet.")).toBeVisible();
    await expect(page.getByText("No historical title recorded")).toBeVisible();
    await expect(page.getByText("Emerging Local Sect", { exact: true })).toHaveCount(0);
  });

  test("Sect dossier distinguishes failed identity read from unrecorded identity", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowDossier = false;
    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1", mastery_states: [], recent_discoveries: [], recent_identity_events: [] }) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      if (!allowDossier) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ sect_id: "sect-1", sect_name: "Cloud Peak Sect", identity_name: "The Recovered Tradition", historical_title: "The Recovered Title", active_traditions: ["The Recovered Tradition"], legacy_milestones: [] }),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/sect");
    await expect(page.getByText("No historical title recorded")).toHaveCount(0);
    await expect(page.getByText("Sect dossier could not be loaded.")).toBeVisible();

    allowDossier = true;
    await page.getByRole("button", { name: /Retry dossier/i }).click();
    await expect(page.getByText("The Recovered Title")).toBeVisible();
  });

  test("Sect rename recovers from failed PATCH and refreshes player projection", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let sectName = "Cloud Peak Sect";
    let renameAttempts = 0;
    const renamePayloads: string[] = [];
    let releaseRename = () => {};
    const renameGate = new Promise<void>((resolve) => { releaseRename = resolve; });
    let signalRenameRetry = () => {};
    const renameRetryReceived = new Promise<void>((resolve) => { signalRenameRetry = resolve; });
    await page.route("**/api/backend/api/v1/player", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ id: "player-1", username: "keeper", email: "keeper@example.com", arrival_letter_completed_at: "2026-09-01T00:00:00Z", sects: [{ id: "sect-1", name: sectName, tier: "sky", sect_age: 20, momentum_current: 72, momentum_cap: 100 }] }),
      });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/name", async (route) => {
      renameAttempts += 1;
      const body = route.request().postDataJSON() as { name: string };
      renamePayloads.push(body.name);
      if (renameAttempts === 1) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "rename write failed" }) });
        return;
      }
      signalRenameRetry();
      await renameGate;
      sectName = body.name;
      await route.fulfill({ status: 204, body: "" });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1", mastery_states: [], recent_discoveries: [], recent_identity_events: [] }) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1" }) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/sect");
    const renameSectButton = page.getByRole("button", { name: "Rename Sect" });
    const renameButtonBox = await renameSectButton.boundingBox();
    expect(renameButtonBox).not.toBeNull();
    if (renameButtonBox) {
      expect(renameButtonBox.width).toBeGreaterThanOrEqual(44);
      expect(renameButtonBox.height).toBeGreaterThanOrEqual(44);
    }
    await renameSectButton.click();
    await expect(page.getByRole("dialog")).toBeVisible();
    const nameInput = page.getByRole("dialog").locator('input[type="text"]');
    const closeRenameDialog = page.getByRole("button", { name: "Close rename dialog" });
    const closeRenameBox = await closeRenameDialog.boundingBox();
    expect(closeRenameBox).not.toBeNull();
    if (closeRenameBox) {
      expect(closeRenameBox.width).toBeGreaterThanOrEqual(44);
      expect(closeRenameBox.height).toBeGreaterThanOrEqual(44);
    }
    await closeRenameDialog.focus();
    await page.keyboard.press("Tab");
    await expect(nameInput).toBeFocused();
    const nameInputFocus = await nameInput.evaluate((input) => {
      const style = window.getComputedStyle(input);
      return { visible: input.matches(":focus-visible"), outline: style.outlineStyle, width: Number.parseFloat(style.outlineWidth) };
    });
    expect(nameInputFocus.visible).toBe(true);
    expect(nameInputFocus.outline).not.toBe("none");
    expect(nameInputFocus.width).toBeGreaterThanOrEqual(2);
    await nameInput.fill("Cloud Peak Reframed");
    await context.setOffline(true);
    await expect(page.getByText("Sect names cannot be changed offline. Reconnect before saving.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Unavailable offline" })).toBeDisabled();
    expect(renameAttempts).toBe(0);
    await context.setOffline(false);
    const saveButton = page.getByRole("button", { name: "Save Name" });
    await saveButton.click();
    await expect(page.getByRole("alert").filter({ hasText: "rename write failed" })).toBeVisible();
    await expect(saveButton).toBeEnabled();

    await saveButton.click();
    await renameRetryReceived;
    await expect(page.getByRole("button", { name: "Naming..." })).toBeDisabled();
    releaseRename();

    await expect(page.getByRole("dialog")).toHaveCount(0);
    await expect(page.getByRole("heading", { name: "Cloud Peak Reframed" })).toBeVisible();
    expect(renameAttempts).toBe(2);
    expect(renamePayloads).toEqual(["Cloud Peak Reframed", "Cloud Peak Reframed"]);
  });

  test("Reading Room does not claim an empty event record after a failed read", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowEvents = false;
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      if (!allowEvents) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "reader-event-recovered", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.3, occurred_at: "2026-09-08T00:00:00Z", context: {}, participants: [] }]),
      });
    });

    await page.goto("/chronicles");
    await expect(page.getByRole("alert").filter({ hasText: "Source events could not be loaded." }).first()).toBeVisible();
    await expect(page.getByText("No canonical events have entered the chronicle yet.")).toHaveCount(0);
    await page.locator('button[title="Regional Annal Newspaper View"]').click();
    await expect(page.getByText("Source event state is unavailable; no conclusion can be drawn about whether events exist.")).toBeVisible();
    await expect(page.getByText("No canonical events are recorded for this dispatch.")).toHaveCount(0);

    await context.setOffline(true);
    await expect(page.getByRole("button", { name: "Retry events" })).toHaveCount(0);
    allowEvents = true;
    await context.setOffline(false);
    const retryEventsButton = page.getByRole("button", { name: "Retry events" });
    if (await retryEventsButton.count()) await retryEventsButton.click();
    await expect(page.getByText("teaching exchange", { exact: true })).toBeVisible();
  });

  test("Today and Chronicle empty states stay factual without canonical records", async ({ page, context }) => {
    await seedSession(page, context, 1);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/");
    await expect(page.getByText("No Chronicle prose is recorded for this entry yet.")).toBeVisible();
    await expect(page.getByText(/morning mist|incense burner|outer realm|old hands/i)).toHaveCount(0);

    await page.goto("/chronicles");
    await expect(page.getByText("undefined", { exact: true })).toHaveCount(0);
    await expect(page.getByText("No canonical events have entered the chronicle yet.")).toBeVisible();
    await page.locator('button[title="Regional Annal Newspaper View"]').click();
    await expect(page.getByText("No Chronicle prose is recorded yet.")).toBeVisible();
    await expect(page.getByText("No canonical shift has been recorded for this entry.")).toBeVisible();
    await expect(page.getByText("No canonical interpretation has been recorded for this entry.")).toBeVisible();
    await expect(page.getByText("No canonical events are recorded for this dispatch.")).toBeVisible();
    await expect(page.getByText("Next Dawn Dispatch · 06:00")).toHaveCount(0);
    await expect(page.getByText("Causal Fact Pipeline Verified")).toHaveCount(0);
    await expect(page.getByText(/chronicler's ink is currently drying/i)).toHaveCount(0);
    await expect(page.getByText(/Mount Hua|Spirit Jade|Auspicious Winds|Grand Scribe/i)).toHaveCount(0);
  });

  test("Newspaper explains an existing Chronicle record with blank prose", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "chronicle-blank",
          event_id: "event-blank",
          sect_id: "sect-1",
          narrative: "   ",
          generated_at: "2026-10-28T08:00:00Z",
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/chronicles");
    await page.getByRole("button", { name: /Newspaper/i }).click();
    await expect(page.getByRole("heading", { name: "Chronicle record has no prose" })).toBeVisible();
    await expect(page.getByText("The Chronicle record contains no prose text.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "What the day gathered" })).toHaveCount(0);
  });

  test("Today labels recorded follow-up without a client-generated dawn estimate", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "event-recorded-follow-up",
          sect_id: "sect-1",
          event_type: "sect_event",
          severity: 0.4,
          occurred_at: "2026-10-28T08:00:00Z",
          context: { future_hook: "Will the elder answer the question?" },
          participants: [],
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/");
    await expect(page.getByText("Recorded follow-up")).toBeVisible();
    await expect(page.getByText("Will the elder answer the question?")).toBeVisible();
    await expect(page.getByText("Next Dawn Dispatch in ~18h")).toHaveCount(0);
    await expect(page.getByText("Recorded at Dawn", { exact: true })).toHaveCount(0);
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

  test("Sect evolution distinguishes unavailable discovery data from no mastery tracks", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowEvolution = false;
    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
      if (!allowEvolution) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1", mastery_states: [], recent_discoveries: [], recent_identity_events: [] }) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/sect/evolution");
    await expect(page.getByText("Sect evolution data could not be loaded.")).toBeVisible();
    await expect(page.getByText("No active mastery tracks established yet.")).toHaveCount(0);
    await expect(page.getByText("Sanctuary state is unavailable until evolution data can be read.")).toBeVisible();

    allowEvolution = true;
    await page.getByRole("button", { name: /Retry evolution/i }).click();
    await expect(page.getByText("No active mastery tracks established yet.")).toBeVisible();
    await expect(page.getByText("No tradition has formed yet.")).toBeVisible();
  });

  test("Founding response becomes the day's consequence", async ({ page, context }) => {
    await seedSession(page, context, 1);
    let actionResolved = false;
    let allowRelationshipHistory = false;
    let actionAttempts = 0;
    const actionKeys: string[] = [];
    let releaseActionRetry = () => {};
    const actionRetryGate = new Promise<void>((resolve) => { releaseActionRetry = resolve; });
    let signalActionRetry = () => {};
    const actionRetryReceived = new Promise<void>((resolve) => { signalActionRetry = resolve; });

    await page.route("**/api/backend/api/v1/events**", async (route) => {
      const events = actionResolved
        ? [{
            id: "event-founding-2",
            sect_id: "sect-1",
            event_type: "founding_scene",
          severity: 0.3,
          occurred_at: "2026-09-01T08:01:00Z",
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
          severity: 0.25,
          occurred_at: "2026-09-01T08:00:00Z",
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
      if (route.request().method() !== "POST") {
        await route.fallback();
        return;
      }
      actionAttempts += 1;
      actionKeys.push(route.request().headers()["idempotency-key"] || "");
      if (actionAttempts === 1) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "founding write failed" }) });
        return;
      }
      signalActionRetry();
      await actionRetryGate;
      actionResolved = true;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          player_id: "player-1",
          action: "train_disciple",
          cost: 10,
          momentum_before: 72,
          momentum_after: 62,
          qi_current: 0,
          momentum_current: 62,
          occurred_at: "2026-09-01T08:00:00Z",
          applied: true,
          target_agent_id: "agent-2",
          response_kind: "ask_what_they_saw",
          status: "resolved",
          timing_era: "founding_era",
          expected_return_at: "2026-09-01T08:00:00Z",
          completed_at: "2026-09-01T08:00:00Z",
          event_id: "event-founding-result-1",
          consequence: "The chosen disciple stayed after the others left.",
          relationship_consequence: "The disciple and elder now carry this moment between them.",
          relationship_event_id: "relationship-event-1",
        }),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      if (actionResolved && !allowRelationshipHistory) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "relationship read failed" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(actionResolved ? [{
          id: "relationship-change-1",
          sect_id: "sect-1",
          source_agent_id: "agent-2",
          target_agent_id: "agent-1",
          relationship_event_id: "relationship-event-1",
          interaction_kind: "public_praise",
          score_before: 20,
          score_after: 26,
          delta: 6,
          old_type: "distant",
          new_type: "respectful",
          story_hook: "Mei's public voice earned Elder Ren's respect.",
          occurred_at: "2026-09-01T08:00:00Z",
        }] : []),
      });
    });

    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Choose who to respond to" })).toBeVisible();
    await page.getByRole("button", { name: /Select this disciple|Choose this person/ }).first().click();
    await page.getByRole("button", { name: /Ask what they saw/ }).click();
    await expect(page.getByRole("button", { name: /Respond to Mei/ })).toBeVisible();
    await context.setOffline(true);
    await expect(page.getByText("Today responses cannot be recorded offline. Reconnect before submitting.")).toBeVisible();
    await expect(page.getByRole("button", { name: /Respond to Mei/ })).toBeDisabled();
    expect(actionAttempts).toBe(0);
    await context.setOffline(false);
    await page.getByRole("button", { name: /Respond to Mei/ }).click();
    await expect(page.getByRole("alert").filter({ hasText: "founding write failed" })).toBeVisible();
    await expect(page.getByRole("button", { name: /Respond to Mei/ })).toBeEnabled();
    await page.getByRole("button", { name: /Respond to Mei/ }).click();
    await actionRetryReceived;
    await expect(page.getByRole("button", { name: "Recording your response..." })).toBeDisabled();
    expect(actionAttempts).toBe(2);
    releaseActionRetry();
    await expect(page.getByText("The chosen disciple stayed after the others left.").first()).toBeVisible();
    const relationshipStatus = page.getByRole("region", { name: "Relationship status" });
    await expect(relationshipStatus.getByText("Relationship moment recorded")).toBeVisible();
    await expect(relationshipStatus.getByText("The relationship record could not be refreshed.")).toBeVisible();
    await expect(relationshipStatus.getByText("Distant")).toHaveCount(0);
    allowRelationshipHistory = true;
    await page.getByRole("button", { name: /Retry relationships/i }).click();
    await expect(relationshipStatus.getByText("Distant")).toBeVisible();
    await expect(relationshipStatus.getByText("Respectful")).toBeVisible();
    await expect(relationshipStatus.getByText("Mei's public voice earned Elder Ren's respect.")).toBeVisible();
    await expect(page.getByRole("link", { name: "Read why it changed" })).toHaveAttribute("href", "/story-chains/relationship-event-1");
    await expect(page.getByText("Freshly entered into the founding record")).toBeVisible();
    await expect(page.getByText("What changed today")).toHaveCount(0);
    await expect(page.getByText("Founding Chapter 2/6").first()).toBeVisible();
    await expect(page.getByRole("heading", { name: /Chapter Consequence/ }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: /Proceed to Chapter|Enter the Living Realm/ })).toBeVisible();
    expect(actionAttempts).toBe(2);
    expect(actionKeys[0]).toBeTruthy();
    expect(actionKeys[1]).toBe(actionKeys[0]);
  });

  test("courtyard record response uses the declared root and does not spend Momentum", async ({ page, context }) => {
    await seedSession(page, context, 1);
    let responsePayload: Record<string, unknown> | undefined;
    let responseCommitted = false;
    let trainingPayload: Record<string, unknown> | undefined;
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(responseCommitted
          ? [{
              id: "courtyard-next-scene",
              sect_id: "sect-1",
              event_type: "ritual",
              severity: 0.2,
              occurred_at: "2026-11-04T08:00:00.001Z",
              context: {
                system: "founding_era",
                chapter: 2,
                resolution_mode: "founding_scene",
                scene: "The shared record preserves both accounts as disputed.",
                response_options: [
                  { kind: "stay_with_them", label: "Drill Fundamental Stance", description: "Practice together." },
                  { kind: "ask_what_they_saw", label: "Seek Elder's Insight", description: "Ask the elder." },
                ],
              },
              participants: [
                { agent_id: "agent-2", role: "target" },
                { agent_id: "agent-1", role: "witness" },
              ],
            }]
          : [{
              id: "courtyard-root-1",
              sect_id: "sect-1",
              event_type: "ritual",
              severity: 0.2,
              occurred_at: "2026-11-04T08:00:00Z",
              context: {
                system: "founding_era",
                scene: "Elder Ren reads the courtyard record. Mei says a sequence is missing.",
                tension: "The record should separate an account from a verified detail.",
                next_question: "Should the shared courtyard account include the correction?",
                founding_situation: {
                  schema_version: 1,
                  situation_key: "founding.courtyard_record.v1",
                  record_key: "courtyard_drill_record",
                  claimant_agent_id: "agent-2",
                  elder_agent_id: "agent-1",
                },
                response_options: [
                  { kind: "record_both_accounts", label: "Record both accounts as disputed", description: "Keep both accounts without deciding which is true." },
                  { kind: "defer_for_review", label: "Leave the entry pending review", description: "Do not amend the entry yet." },
                ],
              },
              participants: [
                { agent_id: "agent-2", role: "target" },
                { agent_id: "agent-1", role: "witness" },
              ],
            }]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ role: "founding_elder" }], goals: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [{ role: "disciple" }], goals: [] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/founding-situations/responses", async (route) => {
      responsePayload = route.request().postDataJSON();
      responseCommitted = true;
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          player_id: "player-1",
          action: "founding_response",
          cost: 0,
          momentum_before: 72,
          momentum_after: 72,
          qi_current: 0,
          momentum_current: 72,
          occurred_at: "2026-11-04T08:00:00Z",
          event_id: "courtyard-response-1",
          target_agent_id: "agent-2",
          response_kind: "record_both_accounts",
          status: "resolved",
          timing_era: "immediate",
          expected_return_at: "2026-11-04T08:00:00Z",
          completed_at: "2026-11-04T08:00:00Z",
          consequence: "Both accounts are preserved as disputed; neither claim is confirmed.",
          what_changed: "The current entry and correction are preserved side by side.",
          who_changed: "Mei",
        }),
      });
    });
    await page.route("**/api/backend/api/v1/sect-actions", async (route) => {
      trainingPayload = route.request().postDataJSON();
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          player_id: "player-1",
          action: "train_disciple",
          cost: 10,
          momentum_before: 72,
          momentum_after: 62,
          qi_current: 0,
          momentum_current: 62,
          occurred_at: "2026-11-04T08:00:01Z",
          event_id: "chapter-2-response",
          target_agent_id: "agent-2",
          response_kind: trainingPayload?.response_kind ?? "stay_with_them",
          status: "resolved",
          timing_era: "founding_era",
          expected_return_at: "2026-11-04T08:00:01Z",
          completed_at: "2026-11-04T08:00:01Z",
          consequence: "The circle practiced together.",
        }),
      });
    });

    await page.goto("/");
    await expect(page.getByText("Correction raised by")).toBeVisible();
    await expect(page.getByText("Mei", { exact: true }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: /Record both accounts as disputed/ })).toBeVisible();
    await expect(page.getByRole("button", { name: /Leave the entry pending review/ })).toBeVisible();
    await page.getByRole("button", { name: "Record this decision" }).click();
    await expect(page.getByText("Both accounts are preserved as disputed; neither claim is confirmed.").first()).toBeVisible();
    expect(responsePayload).toMatchObject({
      sect_id: "sect-1",
      schema_version: 1,
      situation_key: "founding.courtyard_record.v1",
      root_event_id: "courtyard-root-1",
      response_kind: "record_both_accounts",
    });
    await page.getByRole("button", { name: /Proceed to Chapter 3/ }).click();
    await expect(page.getByRole("button", { name: /Respond to Mei/ })).toBeVisible();
    await page.getByRole("button", { name: /Respond to Mei/ }).click();
    await expect(page.getByRole("heading", { name: /Chapter Consequence/ })).toBeVisible();
    expect(trainingPayload?.response_kind).toBe("stay_with_them");
  });

  test("Chapter 5 asks how to handle representation, not which sect foundation to choose", async ({ page, context }) => {
    await seedSession(page, context, 1);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "founding-scene-5",
            sect_id: "sect-1",
            event_type: "founding_scene",
            severity: 0.3,
            occurred_at: "2026-09-05T06:00:00Z",
            context: {
              system: "founding_era",
              chapter: 5,
              resolution_mode: "founding_scene",
              scene: "As the founding circle prepares to open the gate, Mei asks to speak for the sect. Elder Ren hesitates, concerned that one voice should not carry everyone's account.",
              tension: "Mei wants the circle to be heard. Elder Ren is unsure whether the disciple should speak for everyone.",
              next_question: "How will you respond to Mei's request to represent the circle?",
              response_options: [
                { kind: "stay_with_them", label: "Hear Mei privately", description: "Make room for her concern before deciding what the circle should say." },
                { kind: "ask_what_they_saw", label: "Ask Elder Ren what worries him", description: "Understand why he hesitates to choose one speaker." },
                { kind: "invite_them_to_speak", label: "Let Mei answer the circle", description: "Give Mei a chance to speak while the others listen." },
              ],
            },
            participants: [{ agent_id: "agent-2", role: "target" }, { agent_id: "agent-1", role: "witness" }],
          },
          ...Array.from({ length: 4 }, (_, index) => ({
            id: `founding-action-${index + 1}`,
            sect_id: "sect-1",
            event_type: "training",
            severity: 0.25,
            occurred_at: `2026-09-0${index + 1}T05:00:00Z`,
            context: { system: "founding_era", chapter: index + 1, resolution_mode: "immediate" },
            participants: [{ agent_id: `agent-${index + 2}`, role: "target" }],
          })),
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", traits: [{ role: "founding_elder" }], goals: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [{ role: "disciple" }], goals: [] },
          { id: "agent-3", sect_id: "sect-1", name: "Li Shen", cultivation_stage: "Breath Gathering", traits: [{ role: "disciple" }], goals: [] },
          { id: "agent-4", sect_id: "sect-1", name: "Tao Qing", cultivation_stage: "Breath Gathering", traits: [{ role: "disciple" }], goals: [] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/");
    await expect(page.getByText("Founding Chapter 5/6").first()).toBeVisible();
    const interpersonalScene = page.getByText(/Mei asks to speak for the sect/).first();
    await expect(interpersonalScene).toBeVisible();
    await expect(page.getByText("Choose how to respond to the people in this scene.")).toBeVisible();
    await expect(page.getByText(/Mei asks to speak for the sect/)).toHaveCount(1);
    await expect(page.getByText("How will you respond to Mei's request to represent the circle?").first()).toBeVisible();
    await expect(page.getByRole("button", { name: /Hear Mei privately/ })).toBeVisible();
    await expect(page.getByRole("button", { name: /Ask Elder Ren what worries him/ })).toBeVisible();
    await expect(page.getByRole("button", { name: /Let Mei answer the circle/ })).toBeVisible();
    await expect(page.getByRole("button", { name: /Way of the Sword|Scholarly Wisdom|Alchemical Harmony|founding pillar/i })).toHaveCount(0);
  });

  test("Chapter 6 closes with an evidence-backed founding recap, not an identity choice", async ({ page, context }) => {
    await seedSession(page, context, 1);
    let actionResolved = false;
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      const events = [
        {
          id: "founding-scene-6",
          sect_id: "sect-1",
          event_type: "founding_scene",
          severity: 0.3,
          occurred_at: "2026-09-06T06:00:00Z",
          context: {
            system: "founding_era",
            chapter: 6,
            resolution_mode: "founding_scene",
            scene: "The founding circle gathers before the gate.",
            next_question: "Will the circle enter the wider realm together?",
            response_options: [
              { kind: "stay_with_them", label: "Seal the charter", description: "Record the circle's founding." },
              { kind: "ask_what_they_saw", label: "Hear one another", description: "Let each person speak." },
              { kind: "invite_them_to_speak", label: "Ring the bell", description: "Announce the circle's arrival." },
            ],
          },
          participants: ["agent-1", "agent-2", "agent-3", "agent-4", "agent-5"].map((agent_id) => ({ agent_id, role: "witness" })),
        },
        ...Array.from({ length: 5 }, (_, index) => ({
          id: `founding-action-${index + 1}`,
          sect_id: "sect-1",
          event_type: "training",
          severity: 0.25,
          occurred_at: `2026-09-0${index + 1}T05:00:00Z`,
          context: { system: "founding_era", chapter: index + 1, resolution_mode: "immediate", response_kind: "stay_with_them" },
          participants: [{ agent_id: `agent-${Math.min(index + 2, 5)}`, role: "target" }],
        })),
        ...(actionResolved ? [{
          id: "founding-action-6",
          sect_id: "sect-1",
          event_type: "training",
          severity: 0.25,
          occurred_at: "2026-09-06T06:01:00Z",
          context: { system: "founding_era", chapter: 6, resolution_mode: "immediate", response_kind: "invite_them_to_speak", consequence: "The circle heard Mei's account.", future_hook: "Whose voice will represent the sect when the wider realm answers?" },
          participants: [{ agent_id: "agent-2", role: "target" }],
        }] : []),
      ];
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(events) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Patriarch", cultivation_stage: "Foundation", traits: [{ role: "sect_master" }], goals: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [{ role: "disciple" }], goals: [] },
          { id: "agent-3", sect_id: "sect-1", name: "Li Shen", cultivation_stage: "Breath Gathering", traits: [{ role: "disciple" }], goals: [] },
          { id: "agent-4", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", traits: [{ role: "founding_elder" }], goals: [] },
          { id: "agent-5", sect_id: "sect-1", name: "Tao Qing", cultivation_stage: "Breath Gathering", traits: [{ role: "disciple" }], goals: [] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      const history = [
        { id: "rel-1", sect_id: "sect-1", source_agent_id: "agent-2", target_agent_id: "agent-4", relationship_event_id: "relationship-1", interaction_kind: "public_praise", score_before: 20, score_after: 28, delta: 8, old_type: "distant", new_type: "respectful", story_hook: "Mei's account earned Elder Ren's attention.", occurred_at: "2026-09-04T05:00:00Z" },
        { id: "rel-2", sect_id: "sect-1", source_agent_id: "agent-3", target_agent_id: "agent-2", relationship_event_id: "relationship-2", interaction_kind: "shared_training", score_before: 24, score_after: 32, delta: 8, old_type: "neutral", new_type: "friend", story_hook: "Li Shen stayed to help Mei finish the drill.", occurred_at: "2026-09-05T05:00:00Z" },
        ...(actionResolved ? [{ id: "rel-3", sect_id: "sect-1", source_agent_id: "agent-2", target_agent_id: "agent-4", relationship_event_id: "relationship-final", interaction_kind: "public_praise", score_before: 28, score_after: 36, delta: 8, old_type: "respectful", new_type: "trusted_companion", story_hook: "Elder Ren listened as Mei answered before the circle.", occurred_at: "2026-09-06T06:01:00Z" }] : []),
      ];
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(history) });
    });
    await page.route("**/api/backend/api/v1/sect-actions**", async (route) => {
      if (route.request().method() !== "POST") {
        await route.fallback();
        return;
      }
      actionResolved = true;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          player_id: "player-1",
          action: "train_disciple",
          cost: 10,
          momentum_before: 72,
          momentum_after: 62,
          qi_current: 0,
          momentum_current: 62,
          occurred_at: "2026-09-06T06:01:00Z",
          applied: true,
          target_agent_id: "agent-2",
          response_kind: "invite_them_to_speak",
          status: "resolved",
          timing_era: "founding_era",
          expected_return_at: "2026-09-06T06:01:00Z",
          completed_at: "2026-09-06T06:01:00Z",
          event_id: "founding-action-result-6",
          consequence: "The circle heard Mei's account.",
          relationship_event_id: "relationship-final",
          relationship_consequence: "Mei and Elder Ren's exchange was recorded.",
        }),
      });
    });

    await page.goto("/");
    await expect(page.getByText("Founding Chapter 6/6").first()).toBeVisible();
    await page.getByRole("button", { name: /Mei.*Select this disciple/ }).click();
    await page.getByRole("button", { name: /Ring the bell/ }).click();
    await page.getByRole("button", { name: /Respond to Mei/ }).click();

    await expect(page.getByRole("region", { name: "Founding record summary" })).toBeVisible();
    const recap = page.getByRole("region", { name: "Founding record summary" });
    await expect(recap.getByText("6 responses recorded")).toBeVisible();
    await expect(recap.getByRole("link", { name: "Mei" })).toHaveAttribute("href", "/agents/agent-2");
    await expect(recap.getByRole("link", { name: "Li Shen" })).toHaveAttribute("href", "/agents/agent-3");
    await expect(recap.getByText("Li Shen stayed to help Mei finish the drill.")).toBeVisible();
    await expect(recap.getByText("Whose voice will represent the sect when the wider realm answers?")).toBeVisible();
    await expect(page.getByText("Will the circle enter the wider realm together?")).toHaveCount(0);
    await expect(page.getByRole("button", { name: /foundation|tradition|alignment|establish/i })).toHaveCount(0);
  });

  test("Sect Evolution does not claim a pattern without canonical discovery", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/sects/**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          mastery_states: [{ kind: "scholar", score: 60, stage: "tradition", evolution_tier: "tradition" }],
          identity_summary: { dominant_masteries: ["scholar"], stage: "latent", identity_name: null, tradition_score: 0 },
          recent_discoveries: [],
          recent_identity_events: [],
        }),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/sect/evolution");
    await expect(page.getByText("No tradition has formed yet.")).toBeVisible();
    await expect(page.getByText("Pattern recorded")).toHaveCount(0);
    await expect(page.getByRole("button", { name: /Establish Scholar Hall|Remain Generalist/i })).toHaveCount(0);
  });

  test("Sect Evolution shows a server-declared identity pattern with its source", async ({ page, context }) => {
    await seedSession(page, context, 20);

    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "disc-1",
          sect_id: "sect-1",
          event_type: "identity_discovery",
          severity: 0.3,
          context: { system: "sect_evolution", discovery_type: "mastery_manifestation", mastery: "scholar", summary: "The disciples gathered to preserve the old scripts." },
          occurred_at: "2026-09-06T08:00:00Z",
          participants: [],
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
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

    await page.goto("/sect/evolution");
    await expect(page.getByText("Scholar is part of the sect's history")).toBeVisible();
    await expect(page.getByText("Pattern recorded")).toBeVisible();
    await expect(page.getByRole("link", { name: "Read the recorded discovery" })).toHaveAttribute("href", "/story-chains/disc-1");
    await expect(page.getByRole("button", { name: /Establish Scholar Hall|Remain Generalist/i })).toHaveCount(0);
  });

  test("Sect Evolution presents contested Memory readings with canonical provenance", async ({ page, context }) => {
    await seedSession(page, context, 20);
    const eventId = "00000000-0000-4000-8000-000000000101";
    const characterId = "00000000-0000-4000-8000-000000000201";
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: characterId, sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "foundation", loyalty: 0.9, qi_affinity: 0.7 },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          mastery_states: [],
          identity_summary: {
            dominant_masteries: [],
            stage: "latent",
            tradition_score: 0,
            support_masteries: [],
            tradition_scores: {},
            mastery_focus_tier: "individual",
            memory_interpretation: {
              concept_key: "memory",
              status: "contested",
              selected_key: null,
              evaluated_at: "2026-10-12T12:00:00Z",
              schema_version: 1,
              candidates: [
                {
                  key: "living_legacy",
                  score: 7,
                  supporting_event_ids: [eventId],
                  contradicting_event_ids: [],
                  supporting_character_ids: [characterId],
                  evidence_kinds: ["loss", "memory"],
                },
                {
                  key: "open_knowledge",
                  score: 8,
                  supporting_event_ids: [eventId],
                  contradicting_event_ids: [eventId],
                  supporting_character_ids: [characterId],
                  evidence_kinds: ["knowledge", "memory"],
                },
              ],
            },
          },
          identity_trend: { direction: "latent", headline: "History remains open.", source: "summary", stage: "latent" },
          recent_discoveries: [],
          recent_identity_events: [],
        }),
      });
    });

    await page.goto("/sect/evolution");
    await expect(page.getByRole("heading", { name: "Memory Interpretations" })).toBeVisible();
    await expect(page.getByText("Contested", { exact: true })).toBeVisible();
    await expect(page.getByText(/^Evaluated /)).toBeVisible();
    await expect(page.getByText("The record leaves the question unresolved.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Living Legacy" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Open Knowledge" })).toBeVisible();
    await expect(page.getByRole("link", { name: /View event/ }).first()).toHaveAttribute(
      "href",
      `/story-chains/${eventId}`,
    );
    await expect(page.getByRole("link", { name: "Elder Ren" }).first()).toHaveAttribute(
      "href",
      `/agents/${characterId}`,
    );
  });

  test("Sect Evolution marks legacy interpretation data as absent", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          mastery_states: [],
          identity_summary: { dominant_masteries: [], stage: "latent", tradition_score: 0 },
          identity_trend: { direction: "latent", headline: "No pattern yet.", source: "summary", stage: "latent" },
          recent_discoveries: [],
          recent_identity_events: [],
        }),
      });
    });

    await page.goto("/sect/evolution");
    await expect(page.getByText("No interpretation record is available for this history yet.")).toBeVisible();
    await expect(page.getByText("No reading currently has enough independent event and character evidence.")).toHaveCount(0);
  });

  test("Today reports an emerging identity as status instead of a foundation choice", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/evolution", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          sect_id: "sect-1",
          mastery_states: [{ kind: "scholar", score: 24, stage: "latent", evolution_tier: "individual" }],
          identity_summary: { dominant_masteries: [], composite_identity: null, stage: "latent", identity_name: null, tradition_score: 0, support_masteries: [], tradition_scores: {}, mastery_focus_tier: "individual" },
          identity_trend: { direction: "latent", headline: "No sect identity pattern has surfaced yet.", source: "summary", stage: "latent" },
          recent_discoveries: [],
          recent_identity_events: [],
        }),
      });
    });

    await page.goto("/");
    await expect(page.getByText("Not yet formed")).toBeVisible();
    await expect(page.getByText("No tradition has formed yet.").first()).toBeVisible();
    await expect(page.getByRole("link", { name: "Read the history" })).toHaveAttribute("href", "/sect/evolution");
    await expect(page.getByRole("link", { name: "Establish Sanctuary Now" })).toHaveCount(0);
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
            severity: 0.25,
            occurred_at: "2026-09-01T08:00:00Z",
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
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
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
      await expect(page.getByRole("heading", { name: /What the day gathered|No Chronicle prose recorded/i })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }
  });

  test("Story Chain Detail Screen renders canonical causes, persisted memories, and Chronicle sources", async ({ page, context }) => {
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
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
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
          {
            id: "chron-unrelated",
            event_id: "event-unrelated",
            sect_id: "sect-1",
            narrative: "This excerpt belongs to a different event and must not appear here.",
            generated_at: "2026-09-08T07:00:00Z",
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "rel-linked", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-chain-999", interaction_kind: "shared_trial", score_before: 20, score_after: 30, delta: 10, old_type: "distant", new_type: "respectful", story_hook: "This linked shift belongs to the selected expedition.", occurred_at: "2026-09-08T00:00:00Z" },
          { id: "rel-unrelated", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-unrelated", interaction_kind: "other_event", score_before: 30, score_after: 40, delta: 10, old_type: "respectful", new_type: "close", story_hook: "This relationship shift belongs to a different event.", occurred_at: "2026-09-08T01:00:00Z" },
        ]),
      });
    });

    await page.route("**/api/backend/api/v1/events/event-chain-999/consequences", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
        event: {
          id: "event-chain-999", sect_id: "sect-1", event_type: "expedition_ruins_discovery", severity: 0.85, occurred_at: "2026-09-08T00:00:00Z",
          context: {
            scene: "The expedition cohort entered the sunken hall of the ancient stone pagoda.",
            tension: "The guardian array hummed with forgotten lightning.",
            consequence: "Elder Ren deciphered the talisman before the seal shattered.",
            next_question: "What remains buried in the deeper crypts?",
            memories: [{ agent_id: "agent-1", agent_name: "Elder Ren", memory_type: "Triumph", description: "Held the talisman steady under lightning pressure.", importance: 0.9 }],
          },
          participants: [{ agent_id: "agent-1", role: "mentor" }],
        },
        linked_events: [],
        relationships: [{ id: "rel-linked", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-chain-999", interaction_kind: "shared_trial", score_before: 20, score_after: 30, delta: 10, old_type: "distant", new_type: "respectful", story_hook: "This linked shift belongs to the selected expedition.", occurred_at: "2026-09-08T00:00:00Z" }],
        memories: [{ id: "memory-999", agent_id: "agent-1", event_id: "event-chain-999", source_event_id: "event-chain-999", memory_type: "shared_trial", summary: "Ren remembered deciphering the talisman with the cohort.", importance: 0.7, emotional_weight: 0.4, created_at: "2026-09-08T00:00:00Z" }],
        chronicles: [{ id: "chron-999", event_id: "event-chain-999", sect_id: "sect-1", narrative: "The expedition party returned at dusk carrying stone rubbings from the pagoda.\n\nElder Ren gathered the disciples to demonstrate the ancient talisman form.", generated_at: "2026-09-08T06:00:00Z" }],
        journals: [], truncated: false,
      }) });
    });
    await page.goto("/story-chains/event-chain-999");
    await expect(page.getByRole("heading", { name: "Expedition Ruins Discovery" })).toBeVisible();
    await expect(page.getByText("The expedition cohort entered the sunken hall")).toBeVisible();
    const timeline = page.getByRole("region", { name: "Cause and Effect Timeline" });
    await expect(timeline.getByLabel("Recorded participant roles")).toContainText("Elder Ren · mentor");
    await expect(timeline).toContainText("The expedition party returned at dusk");
    await expect(timeline.getByText("Ren remembered deciphering the talisman with the cohort.")).toBeVisible();
    await expect(timeline.getByText("Held the talisman steady under lightning pressure.")).toHaveCount(0);
    await expect(page.getByText("This account is separate from the canonical records and recorded changes above.")).toBeVisible();
    await expect(timeline.getByText("This linked shift belongs to the selected expedition.")).toBeVisible();
    await expect(page.getByText("This relationship shift belongs to a different event.")).toHaveCount(0);
    await expect(page.getByText("This excerpt belongs to a different event and must not appear here.")).toHaveCount(0);
  });

  test("Story Thread does not invent memories from event participation alone", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "event-without-memory",
          sect_id: "sect-1",
          event_type: "teaching_exchange",
          severity: 0.4,
          occurred_at: "2026-09-08T00:00:00Z",
          context: { scene: "Mei attended the lesson." },
          participants: [{ agent_id: "agent-1", role: "student" }],
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "agent-1", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [] }]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "chron-without-memory", event_id: "event-without-memory", sect_id: "sect-1", narrative: "The lesson was entered in the daily chronicle.", generated_at: "2026-09-08T01:00:00Z" }]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "rel-without-memory", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-without-memory", interaction_kind: "teaching_exchange", score_before: 20, score_after: 25, delta: 5, old_type: "distant", new_type: "respectful", story_hook: "The lesson changed their working relationship.", occurred_at: "2026-09-08T00:00:00Z" }]),
      });
    });

    await page.route("**/api/backend/api/v1/events/event-without-memory/consequences", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
        event: { id: "event-without-memory", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.4, occurred_at: "2026-09-08T00:00:00Z", context: { scene: "Mei attended the lesson." }, participants: [{ agent_id: "agent-1", role: "student" }] },
        linked_events: [], memories: [], journals: [], truncated: false,
        chronicles: [{ id: "chron-without-memory", event_id: "event-without-memory", sect_id: "sect-1", narrative: "The lesson was entered in the daily chronicle.", generated_at: "2026-09-08T01:00:00Z" }],
        relationships: [{ id: "rel-without-memory", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-without-memory", interaction_kind: "teaching_exchange", score_before: 20, score_after: 25, delta: 5, old_type: "distant", new_type: "respectful", story_hook: "The lesson changed their working relationship.", occurred_at: "2026-09-08T00:00:00Z" }],
      }) });
    });
    await page.goto("/story-chains/event-without-memory");

    await expect(page.getByText("Mei attended the lesson.")).toBeVisible();
    await expect(page.getByRole("region", { name: "Cause and Effect Timeline" }).getByText("The lesson was entered in the daily chronicle.")).toBeVisible();
    await expect(page.getByText("Carries the memory of this day.")).toHaveCount(0);
    const timeline = page.getByRole("region", { name: "Cause and Effect Timeline" });
    await expect(timeline.getByText("No persisted memory is linked to these source events yet.")).toBeVisible();
    await expect(timeline.getByText("Reason: teaching exchange")).toBeVisible();
    await expect(timeline.getByText("The lesson changed their working relationship.")).toBeVisible();
  });

  test("Story Thread preserves event, memory, and relationship when chronicle is absent", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "event-without-chronicle",
          sect_id: "sect-1",
          event_type: "teaching_exchange",
          severity: 0.4,
          occurred_at: "2026-09-08T00:00:00Z",
          context: { scene: "Mei repeated the opening form.", consequence: "Elder Ren corrected her stance.", memories: [{ agent_id: "agent-1", agent_name: "Elder Ren", description: "Elder Ren noted the corrected stance." }] },
          participants: [{ agent_id: "agent-1", role: "mentor" }, { agent_id: "agent-2", role: "student" }],
        }]),
      });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", traits: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [] },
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
        body: JSON.stringify([{ id: "rel-without-chronicle", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-without-chronicle", interaction_kind: "teaching_exchange", score_before: 20, score_after: 25, delta: 5, old_type: "distant", new_type: "respectful", story_hook: "They continued the lesson with greater trust.", occurred_at: "2026-09-08T00:00:00Z" }]),
      });
    });

    await page.route("**/api/backend/api/v1/events/event-without-chronicle/consequences", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
        event: { id: "event-without-chronicle", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.4, occurred_at: "2026-09-08T00:00:00Z", context: { scene: "Mei repeated the opening form.", consequence: "Elder Ren corrected her stance.", memories: [{ agent_id: "agent-1", agent_name: "Elder Ren", description: "Elder Ren noted the corrected stance." }] }, participants: [{ agent_id: "agent-1", role: "mentor" }, { agent_id: "agent-2", role: "student" }] },
        linked_events: [], memories: [], chronicles: [], journals: [], truncated: false,
        relationships: [{ id: "rel-without-chronicle", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-without-chronicle", interaction_kind: "teaching_exchange", score_before: 20, score_after: 25, delta: 5, old_type: "distant", new_type: "respectful", story_hook: "They continued the lesson with greater trust.", occurred_at: "2026-09-08T00:00:00Z" }],
      }) });
    });
    await page.goto("/story-chains/event-without-chronicle");

    await expect(page.getByText("Mei repeated the opening form.")).toBeVisible();
    await expect(page.getByText("Elder Ren corrected her stance.")).toBeVisible();
    const timeline = page.getByRole("region", { name: "Cause and Effect Timeline" });
    await expect(timeline.getByText("Elder Ren noted the corrected stance.")).toHaveCount(0);
    await expect(timeline.getByText("They continued the lesson with greater trust.")).toBeVisible();
    await expect(timeline.getByText("No Chronicle or personal account is linked to these events yet.")).toBeVisible();
  });

  test("Story Thread preserves event, memory, and chronicle when relationship projection is absent", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{
          id: "event-without-relationship",
          sect_id: "sect-1",
          event_type: "teaching_exchange",
          severity: 0.4,
          occurred_at: "2026-09-08T00:00:00Z",
          context: { scene: "Mei repeated the opening form.", consequence: "Elder Ren corrected her stance.", memories: [{ agent_id: "agent-1", agent_name: "Elder Ren", description: "Elder Ren noted the corrected stance." }] },
          participants: [{ agent_id: "agent-1", role: "mentor" }, { agent_id: "agent-2", role: "student" }],
        }]),
      });
    });
    await page.route((url) => url.pathname === "/api/backend/api/v1/agents", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", traits: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "chron-without-relationship", event_id: "event-without-relationship", sect_id: "sect-1", narrative: "The chronicle records the lesson.", generated_at: "2026-09-08T01:00:00Z" }]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.route("**/api/backend/api/v1/agents/agent-2/memories?*", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/events/event-without-relationship/consequences", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
        event: { id: "event-without-relationship", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.4, occurred_at: "2026-09-08T00:00:00Z", context: { scene: "Mei repeated the opening form.", consequence: "Elder Ren corrected her stance.", memories: [{ agent_id: "agent-1", agent_name: "Elder Ren", description: "Elder Ren noted the corrected stance." }] }, participants: [{ agent_id: "agent-1", role: "mentor" }, { agent_id: "agent-2", role: "student" }] },
        linked_events: [], memories: [], relationships: [], journals: [], truncated: false,
        chronicles: [{ id: "chron-without-relationship", event_id: "event-without-relationship", sect_id: "sect-1", narrative: "The chronicle records the lesson.", generated_at: "2026-09-08T01:00:00Z" }],
      }) });
    });
    await page.goto("/story-chains/event-without-relationship");

    await expect(page.getByText("Mei repeated the opening form.")).toBeVisible();
    await expect(page.getByText("Elder Ren corrected her stance.")).toBeVisible();
    const timeline = page.getByRole("region", { name: "Cause and Effect Timeline" });
    await expect(timeline.getByText("Elder Ren noted the corrected stance.")).toHaveCount(0);
    await expect(timeline.getByText("The chronicle records the lesson.")).toBeVisible();
    await expect(timeline.getByText("No relationship change is recorded against these source events.")).toBeVisible();

    await page.goto("/agents/agent-2");
    await expect(page.getByText("Elder Ren corrected her stance.").first()).toBeVisible();
    await expect(page.getByText("No relationship change involving this person is recorded here. This history does not establish whether a bond exists.")).toBeVisible();
  });

  test("Story Thread event read failure offers retry instead of claiming the event is missing", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let retryAllowed = false;
    await page.route("**/api/backend/api/v1/events/event-retry-1/consequences", async (route) => {
      if (!retryAllowed) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ event: { id: "event-retry-1", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.3, occurred_at: "2026-09-08T00:00:00Z", context: { scene: "Mei returned to the lesson." }, participants: [] }, linked_events: [], relationships: [], memories: [], chronicles: [], journals: [], truncated: false }),
      });
    });

    await page.goto("/story-chains/event-retry-1");
    await expect(page.getByRole("button", { name: /Retry/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Story chain not found" })).toHaveCount(0);

    const retryResponse = page.waitForResponse((response) =>
      response.url().endsWith("/api/v1/events/event-retry-1/consequences") && response.status() === 200,
    );
    retryAllowed = true;
    await page.getByRole("button", { name: /Retry/i }).click();
    await retryResponse;
    await expect(page.getByRole("heading", { name: "Teaching Exchange" })).toBeVisible();
    await expect(page.getByText("Mei returned to the lesson.")).toBeVisible();
  });

  test("Story Thread shows loading while canonical event read is pending", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let releaseEventResponse = () => {};
    const eventResponseGate = new Promise<void>((resolve) => {
      releaseEventResponse = resolve;
    });
    await page.route("**/api/backend/api/v1/events/event-loading-1/consequences", async (route) => {
      await eventResponseGate;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ event: { id: "event-loading-1", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.3, occurred_at: "2026-09-08T00:00:00Z", context: { scene: "Mei returned after the record loaded." }, participants: [] }, linked_events: [], relationships: [], memories: [], chronicles: [], journals: [], truncated: false }),
      });
    });

    await page.goto("/story-chains/event-loading-1");
    await expect(page.getByRole("status").getByText("Loading canonical event record…")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Story chain not found" })).toHaveCount(0);

    releaseEventResponse();
    await expect(page.getByRole("heading", { name: "Teaching Exchange" })).toBeVisible();
    await expect(page.getByText("Mei returned after the record loaded.")).toBeVisible();
  });

  test("Story Thread aggregate unavailable state retries all projections together", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowConsequences = false;
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([{ id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", traits: [] }]) });
    });
    await page.route("**/api/backend/api/v1/events/event-optional-retry/consequences", async (route) => {
      if (!allowConsequences) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          event: { id: "event-optional-retry", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.5, occurred_at: "2026-09-08T00:00:00Z", context: { scene: "Mei returned to practice.", consequence: "Elder Ren corrected the form." }, participants: [{ agent_id: "agent-1", role: "mentor" }] },
          linked_events: [], memories: [], journals: [], truncated: false,
          chronicles: [{ id: "chron-optional-retry", event_id: "event-optional-retry", sect_id: "sect-1", narrative: "The recovered chronicle records the corrected form.", generated_at: "2026-09-08T01:00:00Z" }],
          relationships: [{ id: "rel-optional-retry", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-optional-retry", interaction_kind: "teaching_exchange", score_before: 20, score_after: 25, delta: 5, old_type: "distant", new_type: "respectful", story_hook: "They continued with a clearer understanding.", occurred_at: "2026-09-08T00:00:00Z" }],
        }),
      });
    });

    await page.goto("/story-chains/event-optional-retry");
    await expect(page.getByRole("heading", { name: "Event record unavailable" })).toBeVisible();
    await expect(page.getByText("Mei returned to practice.")).toHaveCount(0);
    await expect(page.getByText("Elder Ren corrected the form.")).toHaveCount(0);
    await expect(page.getByRole("heading", { name: "Story chain not found" })).toHaveCount(0);
    await expect(page.getByText("No chronicle text has been generated for this event yet.")).toHaveCount(0);
    await expect(page.getByText("No relationship state transitions are currently linked to this event.")).toHaveCount(0);

    allowConsequences = true;
    await page.getByRole("button", { name: /Retry/i }).click();
    await expect(page.getByRole("region", { name: "Cause and Effect Timeline" }).getByText("The recovered chronicle records the corrected form.")).toBeVisible();
    await expect(page.getByText("Mei returned to practice.")).toHaveCount(1);
    await expect(page.getByRole("region", { name: "Cause and Effect Timeline" }).getByText("They continued with a clearer understanding.")).toBeVisible();
    await expect(page.getByText("Elder Ren corrected the form.")).toHaveCount(1);
  });

  test("Chronicle reader separates failed read from empty record and retries", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowChronicle = false;
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      if (!allowChronicle) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "chron-retry-reader", event_id: "event-reader-1", sect_id: "sect-1", narrative: "The recovered daily record names the lesson." , generated_at: "2026-09-08T01:00:00Z" }]),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/chronicles");
    await expect(page.getByText("Chronicle refresh failed.")).toBeVisible();
    await expect(page.getByText("The chronicle could not be loaded.")).toBeVisible();
    await expect(page.getByText("The chronicle is gathering...")).toHaveCount(0);

    allowChronicle = true;
    await page.getByRole("alert").filter({ hasText: "Chronicle refresh failed." }).getByRole("button", { name: "Retry" }).click();
    await expect(page.getByText("The recovered daily record names the lesson.")).toBeVisible();
  });

  test("Person dossier keeps event history unavailable distinct from no history and retries", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowEvents = false;
    await page.route((url) => url.pathname === "/api/backend/api/v1/agents", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "agent-profile-retry", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [], goals: [] }]),
      });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      if (!allowEvents) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "event-profile-retry", sect_id: "sect-1", event_type: "teaching_exchange", severity: 0.3, occurred_at: "2026-09-08T00:00:00Z", context: { consequence: "Mei completed the opening form." }, participants: [{ agent_id: "agent-profile-retry", role: "student" }] }]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.route("**/api/backend/api/v1/agents/agent-profile-retry/memories?*", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.goto("/agents/agent-profile-retry");
    await expect(page.getByText("Event history could not be loaded.")).toBeVisible();
    await expect(page.getByText("No milestone is recorded yet")).toHaveCount(0);
    await expect(page.getByText("No event naming this person as a participant is available in this record.")).toHaveCount(0);

    allowEvents = true;
    await page
      .getByRole("alert")
      .filter({ hasText: "Event history could not be loaded." })
      .getByRole("button", { name: /Retry/i })
      .click();
    await expect(page.getByText("Mei completed the opening form.").first()).toBeVisible();
  });

  test("one canonical event stays aligned across Today, Chronicle, People, and Story Thread", async ({ page, context }) => {
    await seedSession(page, context, 20);

    const sharedEvent = {
      id: "event-parity-42",
      sect_id: "sect-1",
      event_type: "teaching_exchange",
      severity: 0.6,
      occurred_at: "2026-09-08T02:00:00Z",
      context: {
        scene: "Mei asked Elder Ren to repeat the opening movement.",
        what_changed: "Mei began the movement without prompting.",
        consequence: "Elder Ren agreed to teach Mei the next form.",
        next_question: "Will Mei be ready to lead the next practice?",
        memories: [{ agent_id: "agent-2", agent_name: "Mei", memory_type: "Lesson", description: "Mei remembered the opening movement." }],
      },
      participants: [
        { agent_id: "agent-1", role: "mentor" },
        { agent_id: "agent-2", role: "student" },
      ],
    };
    const unrelatedEvent = {
      id: "event-parity-unrelated",
      sect_id: "sect-1",
      event_type: "unrelated_training",
      severity: 0.4,
      occurred_at: "2026-09-08T03:00:00Z",
      context: { consequence: "An unrelated event must not replace the selected event's consequence." },
      participants: [],
    };
    const foundingEvents = Array.from({ length: 6 }, (_, index) => ({
      id: `founding-${index + 1}`,
      sect_id: "sect-1",
      event_type: "founding_action",
      severity: 0.1,
      occurred_at: `2026-09-07T0${index}:00:00Z`,
      context: { system: "founding_era", resolution_mode: "immediate" },
      participants: [],
    }));

    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([unrelatedEvent, sharedEvent, ...foundingEvents]),
      });
    });
    await page.route((url) => url.pathname === "/api/backend/api/v1/agents", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "agent-1", sect_id: "sect-1", name: "Elder Ren", cultivation_stage: "Foundation", traits: [{ role: "founding_elder" }], goals: [] },
          { id: "agent-2", sect_id: "sect-1", name: "Mei", cultivation_stage: "Breath Gathering", traits: [], goals: [] },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "chron-parity-42", event_id: "event-parity-42", sect_id: "sect-1", narrative: "Elder Ren recorded the lesson after Mei began the opening movement.", generated_at: "2026-09-08T04:00:00Z" },
          { id: "chron-parity-unrelated", event_id: "event-parity-unrelated", sect_id: "sect-1", narrative: "Unrelated chronicle text must not appear in this event thread.", generated_at: "2026-09-08T05:00:00Z" },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/relationships/history**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { id: "rel-parity-42", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-parity-42", interaction_kind: "teaching_exchange", score_before: 20, score_after: 30, delta: 10, old_type: "distant", new_type: "respectful", story_hook: "The lesson changed how they work together.", occurred_at: "2026-09-08T02:00:00Z" },
        ]),
      });
    });

    await page.route("**/api/backend/api/v1/agents/agent-2/memories?*", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/events/event-parity-42/consequences", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
        event: sharedEvent, linked_events: [], memories: [], journals: [], truncated: false,
        relationships: [{ id: "rel-parity-42", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-parity-42", interaction_kind: "teaching_exchange", score_before: 20, score_after: 30, delta: 10, old_type: "distant", new_type: "respectful", story_hook: "The lesson changed how they work together.", occurred_at: "2026-09-08T02:00:00Z" }],
        chronicles: [{ id: "chron-parity-42", event_id: "event-parity-42", sect_id: "sect-1", narrative: "Elder Ren recorded the lesson after Mei began the opening movement.", generated_at: "2026-09-08T04:00:00Z" }],
      }) });
    });
    await page.goto("/");
    await expect(page.getByText(/recorded the lesson after Mei began the opening movement/).first()).toBeVisible();
    await expect(page.getByText("An unrelated event must not replace the selected event's consequence.")).toHaveCount(0);

    await page.goto("/chronicles");
    await expect(page.getByText("Elder Ren agreed to teach Mei the next form.").first()).toBeVisible();
    await expect(page.getByText("An unrelated event must not replace the selected event's consequence.")).toHaveCount(0);

    await page.goto("/agents");
    await expect(page.getByRole("link", { name: /Mei Realm: Breath Gathering/ }).getByText("Mei began the movement without prompting.")).toBeVisible();
    await expect(page.getByText("Relationship changed").first()).toBeVisible();
    await expect(page.getByText("Elder Ren: Distant to Respectful")).toBeVisible();
    await expect(page.getByRole("link", { name: "Open recent event" }).first()).toHaveAttribute(
      "href",
      "/story-chains/event-parity-42",
    );

    await page.goto("/agents/agent-2");
    await page.getByText("More from this record", { exact: true }).click();
    await expect(page.getByText("Elder Ren agreed to teach Mei the next form.").first()).toBeVisible();
    await expect(page.getByRole("heading", { name: "Social Bonds" })).toBeVisible();
    await expect(page.getByText("Relationship changed").first()).toBeVisible();
    await expect(page.getByText("Distant to Respectful", { exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "View cause" })).toHaveAttribute(
      "href",
      "/story-chains/event-parity-42",
    );
    await expect(page.getByRole("link", { name: "Open source event" }).first()).toHaveAttribute(
      "href",
      "/story-chains/event-parity-42",
    );
    await page.goto("/story-chains/event-parity-42");
    await expect(page.getByText("Mei asked Elder Ren to repeat the opening movement.")).toBeVisible();
    await expect(page.getByText("Elder Ren agreed to teach Mei the next form.")).toBeVisible();
    await expect(page.getByText("Will Mei be ready to lead the next practice?")).toBeVisible();
    await expect(page.getByRole("region", { name: "Cause and Effect Timeline" }).getByText("The lesson changed how they work together.")).toBeVisible();
    await expect(page.getByText("Unrelated chronicle text must not appear in this event thread.")).toHaveCount(0);
  });

  test("Memorial Hall hides unsupported ancestors and actions in live mode", async ({ page, context }) => {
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
    const memorial = page.getByRole("region", { name: "Memorial records unavailable" });
    await expect(memorial).toContainText("Canonical memorial records are not available.");
    await expect(memorial.getByText("Patriarch Shen Feng")).toHaveCount(0);
    await expect(page.getByRole("button", { name: /Offer Incense/ })).toHaveCount(0);
    await expect(page.getByText(/Max Sect Momentum Cap|Breakthrough Resonance/)).toHaveCount(0);
    await memorial.getByRole("link", { name: "Read seasonal annals" }).click();

    // Switches back to Chronicles tab and displays Year 1 Spring Record
    await expect(page.getByRole("heading", { name: "Annals of the Living Realm" })).toBeVisible();
    await expect(page.getByText("The founding spring began under the solitary blade")).toBeVisible();
  });

  test("Social records use neutral source groups and retain canonical event links", async ({ page, context }) => {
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
            relationship_event_id: "relationship-record-1",
            interaction_kind: "feud_sparring",
            score_before: 50,
            score_after: 25,
            delta: -25,
            old_type: "friendly",
            new_type: "rival",
            story_hook: "A disagreement over the inner scripture forms left a cold silence between them.",
            occurred_at: "2026-09-10T00:00:00Z",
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

    await page.route("**/api/backend/api/v1/events/event-discord-1/consequences", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
        event: { id: "event-discord-1", sect_id: "sect-1", event_type: "feud_sparring", severity: 0.8, occurred_at: "2026-09-09T00:00:00Z", context: { tension: "The disciples are whispering about who truly holds authority over the sparring grounds.", scene: "The practice swords clashed with unnecessary force." }, participants: [{ agent_id: "agent-1", role: "elder" }, { agent_id: "agent-2", role: "disciple" }] },
        linked_events: [], memories: [], chronicles: [], journals: [], truncated: false,
        relationships: [{ id: "rel-tension-1", sect_id: "sect-1", source_agent_id: "agent-1", target_agent_id: "agent-2", relationship_event_id: "event-discord-1", interaction_kind: "feud_sparring", score_before: 50, score_after: 25, delta: -25, old_type: "friendly", new_type: "rival", story_hook: "A disagreement over the inner scripture forms left a cold silence between them.", occurred_at: "2026-09-09T00:00:00Z" }],
      }) });
    });
    await page.goto("/gossip");
    await expect(page.getByRole("heading", { name: "Social Records" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Elder Ren toward Mei of the Reed Hall: negative recorded relationship change" })).toBeVisible();
    await expect(page.getByText("A disagreement over the inner scripture forms")).toBeVisible();
    await expect(page.getByText("Recorded relationship change", { exact: true })).toBeVisible();
    await expect(page.getByText("Recorded event context", { exact: true })).toBeVisible();
    await expect(page.getByText("Suspicion", { exact: true })).toHaveCount(0);
    await expect(page.getByText("Tension", { exact: true })).toHaveCount(0);
    await expect(page.getByRole("link", { name: /Story chain/i }).last()).toBeVisible();
    await page.getByRole("link", { name: /Story chain/i }).last().click();
    await expect(page.getByRole("heading", { name: "Feud Sparring", exact: true })).toBeVisible();
    await expect(page.getByText("The practice swords clashed with unnecessary force.")).toBeVisible();
    await expect(page.getByRole("region", { name: "Cause and Effect Timeline" }).getByText("No persisted memory is linked to these source events yet.")).toBeVisible();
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

  test("Diplomacy does not invent treaty narratives or renewal advice", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: "treaty-breached-no-prose",
            kind: "non_aggression_pact",
            initiator_sect_id: "sect-1",
            initiator_sect_name: "Cloud Peak Sect",
            target_sect_id: "rival-breach",
            target_sect_name: "Iron Talon Pavilion",
            status: "breached",
            proposed_at: "2026-08-01T00:00:00Z",
            expires_at: "2026-09-01T00:00:00Z",
            duration_days: 30,
            days_remaining: 0,
            trade_yield_bonus: 0,
            breach_penalty_score: 50,
            notes: "A non-aggression pact was recorded.",
          },
          {
            id: "treaty-fulfilled-no-prose",
            kind: "trade_agreement",
            initiator_sect_id: "sect-1",
            initiator_sect_name: "Cloud Peak Sect",
            target_sect_id: "rival-fulfilled",
            target_sect_name: "Jade River Sect",
            status: "fulfilled",
            proposed_at: "2026-07-01T00:00:00Z",
            expires_at: "2026-08-01T00:00:00Z",
            duration_days: 30,
            days_remaining: 0,
            trade_yield_bonus: 0,
            breach_penalty_score: 0,
            notes: "A trade agreement was recorded.",
          },
          {
            id: "treaty-active-expiring",
            kind: "trade_agreement",
            initiator_sect_id: "sect-1",
            initiator_sect_name: "Cloud Peak Sect",
            target_sect_id: "rival-active",
            target_sect_name: "Pine Gate Sect",
            status: "active",
            proposed_at: "2026-09-01T00:00:00Z",
            expires_at: "2026-11-01T00:00:00Z",
            duration_days: 60,
            days_remaining: 3,
            trade_yield_bonus: 0,
            breach_penalty_score: 0,
            notes: "An active trade agreement was recorded.",
          },
        ]),
      });
    });
    await page.route("**/api/backend/api/v1/diplomacy/landmarks**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/diplomacy/rivals**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/realm/world-feed**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/diplomacy");
    await expect(page.getByText("No breach narrative is attached to this treaty record.")).toBeVisible();
    await expect(page.getByText("No fulfillment narrative is attached to this treaty record.")).toBeVisible();
    await expect(page.getByText("The treaty record shows this accord expires in 3 days.")).toBeVisible();
    await expect(page.getByText(/Hostilities erupted|concluded in good faith|Prepare envoys/i)).toHaveCount(0);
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
    await expect(page.getByRole("heading", { name: "The Living Timeline" })).toBeVisible();
    await expect(page.getByText("Tournament Bout").first()).toBeVisible();
    await expect(page.getByText(/Elder Ren claimed the spring circuit laurel for Cloud Peak Sect/).first()).toBeVisible();
    await expect(page.getByRole("link", { name: /Read source thread/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Annals of the Living Realm" })).toBeVisible();
    await expect(page.getByText("min read").first()).toBeVisible();
    await expect(page.getByText("Martial Circuits & Tournament Annals")).toBeVisible();
    await expect(page.getByText("Elder Ren vs Disciple Xiao Ran")).toBeVisible();
    await expect(page.getByText("Victor: Elder Ren")).toBeVisible();
    await expect(page.getByRole("link", { name: /Duel thread/i })).toBeVisible();
  });

  test("Annals does not claim tournament outcomes when no tournament events are recorded", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([{ id: "snapshot-empty-tournament", year: 1, season: "spring", sect_records: [], landmark_influence_maps: [], major_milestone_headlines: [], realm_chronicle: "A quiet spring record.", created_at: "2026-09-01T00:00:00Z" }]) });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ start_year: 1, end_year: 1, total_snapshots: 1, dominant_realm_sects: [], total_tournaments_held: 0, total_ruins_conquered: 0, epoch_narrative: "A quiet epoch record." }) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1" }) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/agents**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/archive");
    await expect(page.getByText("No tournament records are available in this archive view.")).toBeVisible();
    await expect(page.getByText(/Tournament laurels throughout this season were contested/i)).toHaveCount(0);
  });

  test("Notifications read failure is distinct from quiet inbox and acknowledgement still works after recovery", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowReads = false;
    let acknowledged = false;
    let dismissed = false;
    await page.route("**/api/backend/api/v1/notifications**", async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      if (request.method() === "POST" && url.pathname.endsWith("/notice-recovered/acknowledge")) {
        acknowledged = true;
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      if (request.method() === "POST" && url.pathname.endsWith("/notice-dismiss/dismiss")) {
        dismissed = true;
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      if (!allowReads) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      if (url.pathname.endsWith("/summary")) {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: acknowledged ? 0 : 1 }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          { event_id: "notice-recovered", sect_name: "Cloud Peak Sect", occurred_at: "2026-09-08T00:00:00Z", notification_kind: "identity_discovery", headline: "A recorded tradition advanced.", summary: "The sect recorded a teaching milestone.", unread: !acknowledged },
          ...(!dismissed ? [{ event_id: "notice-dismiss", sect_name: "Cloud Peak Sect", occurred_at: "2026-09-08T00:10:00Z", notification_kind: "relationship_consequence", headline: "A relationship record arrived.", summary: "This notice remains independently actionable.", unread: true }] : []),
        ]),
      });
    });

    await page.goto("/notifications");
    await expect(page.getByText("Notifications could not be loaded.")).toBeVisible();
    await expect(page.getByText("The archive is quiet")).toHaveCount(0);

    allowReads = true;
    await page.getByRole("button", { name: /Retry notifications/i }).click();
    await expect(page.getByRole("heading", { name: "A recorded tradition advanced." }).first()).toBeVisible();
    const acknowledgeResponse = page.waitForResponse((response) =>
      response.request().method() === "POST" && response.url().endsWith("/notice-recovered/acknowledge") && response.status() === 204,
    );
    await page.getByRole("article").filter({ hasText: "A recorded tradition advanced." }).getByRole("button", { name: "Acknowledge" }).click();
    await acknowledgeResponse;
    expect(acknowledged).toBe(true);
    await expect(page.getByText("0 unread")).toBeVisible();
    await expect(page.locator("#notification-notice-recovered")).toHaveCount(1);
    const dismissResponse = page.waitForResponse((response) =>
      response.request().method() === "POST" && response.url().endsWith("/notice-dismiss/dismiss") && response.status() === 204,
    );
    await page.getByRole("article").filter({ hasText: "A relationship record arrived." }).getByRole("button", { name: "Dismiss notification" }).click();
    await dismissResponse;
    expect(dismissed).toBe(true);
    await expect(page.locator("#notification-notice-dismiss")).toHaveCount(0);
    await expect(page.locator("#notification-notice-recovered")).toHaveCount(1);
  });

  test("Diplomacy treaty read failure is distinct from no treaties and leaves proposal available", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowTreaties = false;
    await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
      if (!allowTreaties) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "treaty-recovered", kind: "trade_agreement", initiator_sect_id: "sect-1", initiator_sect_name: "Cloud Peak Sect", target_sect_id: "rival-1", target_sect_name: "Azure Crane Pavilion", status: "active", proposed_at: "2026-09-01T00:00:00Z", expires_at: "2026-10-01T00:00:00Z", duration_days: 30, days_remaining: 12, trade_yield_bonus: 0.1, breach_penalty_score: 20, notes: "Recovered treaty read." }]),
      });
    });
    await page.route("**/api/backend/api/v1/diplomacy/landmarks", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/diplomacy/rivals**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/realm/world-feed**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/diplomacy");
    await expect(page.getByText("Treaty records could not be refreshed.")).toBeVisible();
    await expect(page.getByText("No active or past treaties.")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Propose Diplomatic Treaty" })).toBeEnabled();

    allowTreaties = true;
    await page.getByRole("button", { name: "Retry treaties" }).click();
    await expect(page.getByText("Recovered treaty read.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Propose Diplomatic Treaty" })).toBeEnabled();
  });

  test("Successful treaty proposal reconciles to one server record across tab changes", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let proposal: Record<string, unknown> | undefined;
    let treatyReads = 0;
    await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
      if (route.request().method() === "POST") {
        expect(route.request().headers()["idempotency-key"]).toBeTruthy();
        proposal = {
          id: "treaty-server-confirmed",
          kind: "trade_agreement",
          initiator_sect_id: "sect-1",
          initiator_sect_name: "Cloud Peak Sect",
          target_sect_id: "rival-1",
          target_sect_name: "Azure Crane Pavilion",
          status: "active",
          proposed_at: "2026-09-28T00:00:00Z",
          expires_at: "2026-10-28T00:00:00Z",
          duration_days: 30,
          days_remaining: 30,
          trade_yield_bonus: 0.15,
          breach_penalty_score: 20,
          notes: "Server-confirmed proposal record.",
        };
        await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify(proposal) });
        return;
      }
      treatyReads += 1;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(proposal ? [proposal] : []) });
    });
    await page.route("**/api/backend/api/v1/diplomacy/landmarks", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/diplomacy/rivals**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/realm/world-feed**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/diplomacy");
    await expect(page.getByText("No active or past treaties.")).toBeVisible();
    await page.getByRole("button", { name: "Propose Diplomatic Treaty" }).click();
    const proposalClose = page.getByRole("button", { name: "Close treaty proposal" });
    const proposalCloseBox = await proposalClose.boundingBox();
    expect(proposalCloseBox).not.toBeNull();
    if (proposalCloseBox) {
      expect(proposalCloseBox.width).toBeGreaterThanOrEqual(44);
      expect(proposalCloseBox.height).toBeGreaterThanOrEqual(44);
    }
    const targetSectSelect = page.getByRole("combobox").first();
    await proposalClose.focus();
    await page.keyboard.press("Tab");
    await expect(targetSectSelect).toBeFocused();
    const targetSelectFocus = await targetSectSelect.evaluate((select) => {
      const style = window.getComputedStyle(select);
      return { visible: select.matches(":focus-visible"), outline: style.outlineStyle, width: Number.parseFloat(style.outlineWidth) };
    });
    expect(targetSelectFocus.visible).toBe(true);
    expect(targetSelectFocus.outline).not.toBe("none");
    expect(targetSelectFocus.width).toBeGreaterThanOrEqual(2);
    await context.setOffline(true);
    await expect(page.getByText("Treaty proposals cannot be sent offline. Reconnect before dispatching this pact.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Unavailable offline" })).toBeDisabled();
    expect(proposal).toBeUndefined();
    await context.setOffline(false);
    await page.getByRole("button", { name: "Seal & Dispatch Treaty" }).click();

    await expect(page.getByText("Server-confirmed proposal record.")).toBeVisible();
    await expect(page.getByText("Server-confirmed proposal record.")).toHaveCount(1);
    expect(treatyReads).toBeGreaterThanOrEqual(2);

    await page.getByRole("button", { name: /Recognized Rivals/ }).click();
    await page.getByRole("button", { name: /Treaties/ }).click();
    await expect(page.getByText("Server-confirmed proposal record.")).toHaveCount(1);
  });

  test("Failed treaty proposal retry reuses idempotency key and creates one treaty", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let proposalAttempts = 0;
    let proposal: Record<string, unknown> | undefined;
    const idempotencyKeys: string[] = [];
    let releaseProposalRetry = () => {};
    const proposalRetryGate = new Promise<void>((resolve) => { releaseProposalRetry = resolve; });
    let signalProposalRetry = () => {};
    const proposalRetryReceived = new Promise<void>((resolve) => { signalProposalRetry = resolve; });
    await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
      const request = route.request();
      if (request.method() === "POST") {
        proposalAttempts += 1;
        idempotencyKeys.push(request.headers()["idempotency-key"] || "");
        if (proposalAttempts === 1) {
          await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "proposal write failed" }) });
          return;
        }
        signalProposalRetry();
        await proposalRetryGate;
        proposal = {
          id: "treaty-idempotent-retry",
          kind: "trade_agreement",
          initiator_sect_id: "sect-1",
          initiator_sect_name: "Cloud Peak Sect",
          target_sect_id: "rival-1",
          target_sect_name: "Azure Crane Pavilion",
          status: "active",
          proposed_at: "2026-09-28T00:00:00Z",
          expires_at: "2026-10-28T00:00:00Z",
          duration_days: 30,
          days_remaining: 30,
          trade_yield_bonus: 0.15,
          breach_penalty_score: 20,
          notes: "One treaty created by an idempotent retry.",
        };
        await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify(proposal) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(proposal ? [proposal] : []) });
    });
    await page.route("**/api/backend/api/v1/diplomacy/landmarks", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/diplomacy/rivals**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/realm/world-feed**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/diplomacy");
    await page.getByRole("button", { name: "Propose Diplomatic Treaty" }).click();
    const submitButton = page.getByRole("button", { name: "Seal & Dispatch Treaty" });
    await submitButton.click();
    await expect(page.getByRole("alert").filter({ hasText: "Treaty proposal could not be saved" })).toBeVisible();
    await expect(submitButton).toBeEnabled();
    await submitButton.click();
    await proposalRetryReceived;
    await expect(page.getByRole("button", { name: "Submitting..." })).toBeDisabled();
    expect(proposalAttempts).toBe(2);
    releaseProposalRetry();

    await expect(page.getByText("One treaty created by an idempotent retry.")).toBeVisible();
    expect(proposalAttempts).toBe(2);
    expect(idempotencyKeys[0]).toBeTruthy();
    expect(idempotencyKeys[1]).toBe(idempotencyKeys[0]);
    await expect(page.getByText("One treaty created by an idempotent retry.")).toHaveCount(1);
    await page.getByRole("button", { name: /Recognized Rivals/ }).click();
    await page.getByRole("button", { name: /Treaties/ }).click();
    await expect(page.getByText("One treaty created by an idempotent retry.")).toHaveCount(1);
  });

  test("Notifications preserves inbox when unread summary fails", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let allowSummary = false;
    await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
      if (!allowSummary) {
        await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: 1 }) });
    });
    await page.route("**/api/backend/api/v1/notifications?**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([{ event_id: "notice-summary-independent", sect_name: "Cloud Peak Sect", occurred_at: "2026-09-08T00:00:00Z", notification_kind: "identity_discovery", headline: "The inbox remains available.", summary: "This notice loaded successfully.", unread: true }]) });
    });

    await page.goto("/notifications");
    await expect(page.getByText("Unread count could not be refreshed.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "The inbox remains available." }).first()).toBeVisible();
    await expect(page.getByText("The archive is quiet")).toHaveCount(0);

    allowSummary = true;
    await page.getByRole("button", { name: /Retry unread count/i }).click();
    await expect(page.getByText("1 unread")).toBeVisible();
  });

  test("Failed notification acknowledge retry reuses its idempotency key", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let acknowledgeAttempts = 0;
    let dismissAttempts = 0;
    let acknowledged = false;
    let dismissed = false;
    const acknowledgeKeys: string[] = [];
    const dismissKeys: string[] = [];
    let releaseAcknowledge = () => {};
    const acknowledgeGate = new Promise<void>((resolve) => { releaseAcknowledge = resolve; });
    let signalAcknowledgeRetry = () => {};
    const acknowledgeRetryReceived = new Promise<void>((resolve) => { signalAcknowledgeRetry = resolve; });
    await page.route("**/api/backend/api/v1/notifications**", async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      if (request.method() === "POST" && url.pathname.endsWith("/notice-idempotent/acknowledge")) {
        acknowledgeAttempts += 1;
        acknowledgeKeys.push(request.headers()["idempotency-key"] || "");
        if (acknowledgeAttempts === 1) {
          await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "acknowledgement write failed" }) });
          return;
        }
        signalAcknowledgeRetry();
        await acknowledgeGate;
        acknowledged = true;
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      if (request.method() === "POST" && url.pathname.endsWith("/notice-idempotent/dismiss")) {
        dismissAttempts += 1;
        dismissKeys.push(request.headers()["idempotency-key"] || "");
        if (dismissAttempts === 1) {
          await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "dismissal write failed" }) });
          return;
        }
        dismissed = true;
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      if (url.pathname.endsWith("/summary")) {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: acknowledged && !dismissed ? 0 : dismissed ? 0 : 1 }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(dismissed ? [] : [{ event_id: "notice-idempotent", sect_name: "Cloud Peak Sect", occurred_at: "2026-09-08T00:00:00Z", notification_kind: "identity_discovery", headline: "Retry this acknowledgement", summary: "The server owns the final read state.", unread: !acknowledged }]),
      });
    });

    await page.goto("/notifications");
    const notice = page.getByRole("article").filter({ hasText: "Retry this acknowledgement" });
    await context.setOffline(true);
    await expect(page.getByText("Notification updates are unavailable offline.")).toBeVisible();
    await expect(notice.getByRole("button", { name: "Acknowledge" })).toBeDisabled();
    expect(acknowledgeAttempts).toBe(0);
    await context.setOffline(false);
    await notice.getByRole("button", { name: "Acknowledge" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "acknowledgement write failed" })).toBeVisible();
    await notice.getByRole("button", { name: "Acknowledge" }).click();
    await acknowledgeRetryReceived;
    await expect(notice.getByRole("button", { name: "Updating..." })).toBeDisabled();
    releaseAcknowledge();

    await expect(page.getByText("0 unread")).toBeVisible();
    await expect(page.getByRole("article").filter({ hasText: "Retry this acknowledgement" })).toHaveCount(1);

    const recoveredNotice = page.getByRole("article").filter({ hasText: "Retry this acknowledgement" });
    await recoveredNotice.getByRole("button", { name: "Dismiss notification" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "dismissal write failed" })).toBeVisible();
    await recoveredNotice.getByRole("button", { name: "Dismiss notification" }).click();
    await expect(page.locator("#notification-notice-idempotent")).toHaveCount(0);

    expect(acknowledgeAttempts).toBe(2);
    expect(acknowledgeKeys[0]).toBeTruthy();
    expect(acknowledgeKeys[1]).toBe(acknowledgeKeys[0]);
    expect(dismissAttempts).toBe(2);
    expect(dismissKeys[0]).toBeTruthy();
    expect(dismissKeys[1]).toBe(dismissKeys[0]);
    expect(dismissKeys[0]).not.toBe(acknowledgeKeys[0]);
  });

  test("Batch notification retries preserve key and selected event set", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let acknowledgeAttempts = 0;
    let dismissAttempts = 0;
    let acknowledged = false;
    let dismissed = false;
    const batchKeys: Record<string, string[]> = { acknowledge: [], dismiss: [] };
    const batchEventSets: Record<string, string[][]> = { acknowledge: [], dismiss: [] };
    await page.route("**/api/backend/api/v1/notifications**", async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      if (request.method() === "POST" && url.pathname.endsWith("/acknowledge/batch")) {
        acknowledgeAttempts += 1;
        batchKeys.acknowledge.push(request.headers()["idempotency-key"] || "");
        batchEventSets.acknowledge.push((request.postDataJSON() as { event_ids: string[] }).event_ids);
        if (acknowledgeAttempts === 1) {
          await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "batch acknowledge failed" }) });
          return;
        }
        acknowledged = true;
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      if (request.method() === "POST" && url.pathname.endsWith("/dismiss/batch")) {
        dismissAttempts += 1;
        batchKeys.dismiss.push(request.headers()["idempotency-key"] || "");
        batchEventSets.dismiss.push((request.postDataJSON() as { event_ids: string[] }).event_ids);
        if (dismissAttempts === 1) {
          await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "batch dismiss failed" }) });
          return;
        }
        dismissed = true;
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      if (url.pathname.endsWith("/summary")) {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: acknowledged && !dismissed ? 0 : dismissed ? 0 : 2 }) });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(dismissed ? [] : [
          { event_id: "batch-notice-1", sect_name: "Cloud Peak Sect", occurred_at: "2026-09-08T00:00:00Z", notification_kind: "identity_discovery", headline: "Batch notice one", summary: "First selected notice.", unread: !acknowledged },
          { event_id: "batch-notice-2", sect_name: "Cloud Peak Sect", occurred_at: "2026-09-08T00:01:00Z", notification_kind: "relationship_consequence", headline: "Batch notice two", summary: "Second selected notice.", unread: !acknowledged },
        ]),
      });
    });

    await page.goto("/notifications");
    await page.getByRole("button", { name: "Acknowledge Page (2)" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "batch acknowledge failed" })).toBeVisible();
    await page.getByRole("button", { name: "Acknowledge Page (2)" }).click();
    await expect(page.getByText("0 unread")).toBeVisible();
    expect(acknowledgeAttempts).toBe(2);
    expect(batchKeys.acknowledge[1]).toBe(batchKeys.acknowledge[0]);
    expect(batchEventSets.acknowledge[1]).toEqual(batchEventSets.acknowledge[0]);
    await expect(page.getByRole("article").filter({ hasText: "Batch notice one" })).toHaveCount(1);
    await expect(page.getByRole("article").filter({ hasText: "Batch notice two" })).toHaveCount(1);

    await page.getByRole("button", { name: "Dismiss Page" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "batch dismiss failed" })).toBeVisible();
    await page.getByRole("button", { name: "Dismiss Page" }).click();
    await expect(page.getByText("The archive is quiet")).toBeVisible();
    expect(dismissAttempts).toBe(2);
    expect(batchKeys.dismiss[1]).toBe(batchKeys.dismiss[0]);
    expect(batchEventSets.dismiss[1]).toEqual(batchEventSets.dismiss[0]);
    expect(batchKeys.dismiss[0]).not.toBe(batchKeys.acknowledge[0]);
  });

  test("Diplomacy reports independent rival, feed, and landmark read failures", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([{ id: "treaty-sibling-ok", kind: "trade_agreement", initiator_sect_id: "sect-1", initiator_sect_name: "Cloud Peak Sect", target_sect_id: "rival-1", target_sect_name: "Azure Crane Pavilion", status: "active", proposed_at: "2026-09-01T00:00:00Z", expires_at: "2026-10-01T00:00:00Z", duration_days: 30, days_remaining: 12, trade_yield_bonus: 0.1, breach_penalty_score: 20, notes: "Treaty projection remains available." }]) });
    });
    await page.route("**/api/backend/api/v1/diplomacy/rivals**", async (route) => {
      await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
    });
    await page.route("**/api/backend/api/v1/realm/world-feed**", async (route) => {
      await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
    });
    await page.route("**/api/backend/api/v1/diplomacy/landmarks", async (route) => {
      await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "temporarily unavailable" }) });
    });
    await page.route("**/api/backend/api/v1/events**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    });

    await page.goto("/diplomacy");
    await expect(page.getByText("Treaty projection remains available.")).toBeVisible();
    await expect(page.getByText("Rival sect records could not be refreshed.")).toBeVisible();

    await page.getByRole("button", { name: /Realm Discovery Feed/ }).click();
    await expect(page.getByText("Realm discovery feed could not be refreshed.")).toBeVisible();
    await expect(page.getByText("The discovery feed is unavailable until it can be read.")).toBeVisible();
    await expect(page.getByText("No dispatches found matching this filter.")).toHaveCount(0);

    await page.getByRole("button", { name: /Landmarks/ }).click();
    await page.getByRole("button", { name: "Grid" }).click();
    await expect(page.getByText("Landmark records could not be refreshed.")).toBeVisible();
    await expect(page.getByText("Landmark records are unavailable until they can be read.")).toBeVisible();
    await expect(page.getByText("No regional landmarks found for this filter.")).toHaveCount(0);
  });

  test("Archive restores tab, season, and snapshot from the URL", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/archive/snapshots", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([
        { id: "snapshot-spring", year: 1, season: "spring", sect_records: [{ sect_id: "sect-1", sect_name: "Cloud Peak Sect", tier: "mortal", accumulated_prestige: 0, dominant_masteries: [], active_traditions: [], landmarks_controlled: 0, tournaments_won: 0, ruins_conquered: 0, treaties_fulfilled: 0, feuds_won: 0, historical_title: "Spring Record", seasonal_legacy_summary: "Spring continuity." }], landmark_influence_maps: [], major_milestone_headlines: [], realm_chronicle: "The spring chronicle.", created_at: "2026-03-01T00:00:00Z" },
        { id: "snapshot-summer", year: 2, season: "summer", sect_records: [{ sect_id: "sect-1", sect_name: "Cloud Peak Sect", tier: "mortal", accumulated_prestige: 0, dominant_masteries: [], active_traditions: [], landmarks_controlled: 0, tournaments_won: 0, ruins_conquered: 0, treaties_fulfilled: 0, feuds_won: 0, historical_title: "Summer Record", seasonal_legacy_summary: "Summer continuity." }], landmark_influence_maps: [], major_milestone_headlines: [], realm_chronicle: "The summer chronicle.", created_at: "2026-06-01T00:00:00Z" },
      ]) });
    });
    await page.route("**/api/backend/api/v1/archive/epoch-summary", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ start_year: 1, end_year: 2, total_snapshots: 2, dominant_realm_sects: [], total_tournaments_held: 0, total_ruins_conquered: 0, epoch_narrative: "Two seasons entered the record." }) });
    });
    await page.route("**/api/backend/api/v1/sects/sect-1/public-dossier", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ sect_id: "sect-1", sect_name: "Cloud Peak Sect", tier: "mortal", historical_title: "A Young Record", world_reputation_summary: "The sect has begun its record." }) });
    });

    await page.goto("/archive?tab=chronicles&season=summer&snapshot=snapshot-summer&keep=1");
    await expect(page.getByRole("heading", { name: "Realm Record of Year 2, SUMMER" })).toBeVisible();
    await expect(page.getByText("Summer continuity.").first()).toBeVisible();
    await expect(page.getByText("Spring continuity.")).toHaveCount(0);

    await page.getByRole("button", { name: "Memorial Hall of Ancestors" }).click();
    await expect(page.getByRole("heading", { name: "Memorial Hall of Ancestors" })).toBeVisible();
    await expect.poll(() => new URL(page.url()).searchParams.get("tab")).toBe("ancestors");
    expect(new URL(page.url()).searchParams.get("season")).toBe("summer");
    expect(new URL(page.url()).searchParams.get("snapshot")).toBe("snapshot-summer");
    expect(new URL(page.url()).searchParams.get("keep")).toBe("1");

    await page.goBack();
    await expect(page.getByRole("heading", { name: "Realm Record of Year 2, SUMMER" })).toBeVisible();
    await page.getByRole("button", { name: "winter", exact: true }).click();
    await expect(page.getByText("No snapshots for selected filter.")).toBeVisible();
    expect(new URL(page.url()).searchParams.get("season")).toBe("winter");
    expect(new URL(page.url()).searchParams.get("snapshot")).toBeNull();

    await page.goto("/archive?tab=unknown&season=monsoon&snapshot=missing");
    await expect(page.getByText("Spring continuity.").first()).toBeVisible();
  });

  test("Diplomacy restores tabs and filters from the URL without refetching", async ({ page, context }) => {
    await seedSession(page, context, 20);
    let feedReads = 0;
    await page.route("**/api/backend/api/v1/diplomacy/treaties**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/diplomacy/rivals**", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route("**/api/backend/api/v1/diplomacy/landmarks", async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([
        { landmark_id: "north-pass", landmark_name: "North Pass", region_name: "Northern Reach", dominant_affinity: "sword", status: "contested", sect_influence_shares: [], prestige_gravity: 10 },
        { landmark_id: "south-lake", landmark_name: "South Lake", region_name: "Southern Reach", dominant_affinity: "water", status: "unclaimed", sect_influence_shares: [], prestige_gravity: 5 },
      ]) });
    });
    await page.route("**/api/backend/api/v1/realm/world-feed**", async (route) => {
      feedReads += 1;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([
        { id: "feed-rival", feed_type: "rival_move", title: "Rival scouts arrived", summary: "Scouts crossed the pass.", provenance_system: "rivalry", occurred_at: "2026-10-01T00:00:00Z" },
        { id: "feed-discovery", feed_type: "discovery", title: "A hidden manual surfaced", summary: "The manual entered the record.", provenance_system: "exploration", occurred_at: "2026-10-02T00:00:00Z" },
      ]) });
    });

    await page.goto("/diplomacy?tab=landmarks&region=Northern%20Reach&keep=1");
    await page.getByRole("button", { name: "Cards Grid" }).click();
    await expect(page.getByRole("heading", { name: "North Pass" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "South Lake" })).toHaveCount(0);
    const initialFeedReads = feedReads;

    await page.getByRole("button", { name: /Realm Discovery Feed/ }).click();
    await page.getByRole("button", { name: "Rival Moves" }).click();
    await expect(page.getByText("Rival scouts arrived")).toBeVisible();
    await expect(page.getByText("A hidden manual surfaced")).toHaveCount(0);
    const url = new URL(page.url());
    expect(url.searchParams.get("tab")).toBe("world_feed");
    expect(url.searchParams.get("region")).toBe("Northern Reach");
    expect(url.searchParams.get("feedType")).toBe("rival_move");
    expect(url.searchParams.get("keep")).toBe("1");
    expect(feedReads).toBe(initialFeedReads);

    await page.goBack();
    await expect(page.getByRole("heading", { name: "North Pass" })).toBeVisible();
    expect(new URL(page.url()).searchParams.get("tab")).toBe("landmarks");
  });

  test("Notifications restores pagination and dismissed filter while preserving event links", async ({ page, context }) => {
    await seedSession(page, context, 20);
    await page.route("**/api/backend/api/v1/notifications**", async (route) => {
      const url = new URL(route.request().url());
      if (url.pathname.endsWith("/summary")) {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ unread_count: 1 }) });
        return;
      }
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([
        { event_id: "notice-1", sect_name: "Cloud Peak Sect", occurred_at: "2026-10-01T00:00:00Z", notification_kind: "relationship_change", headline: "A linked notice", summary: "This notice remains tied to its source event.", unread: true },
      ]) });
    });

    await page.goto("/notifications?page=3&includeDismissed=1&event=notice-1&keep=1");
    await expect(page.getByText("Page 3")).toBeVisible();
    await expect(page.getByText("Showing dismissed")).toBeVisible();
    await expect(page.locator("#notification-notice-1")).toHaveCount(1);
    await page.getByRole("button", { name: "Previous" }).click();
    await expect.poll(() => new URL(page.url()).searchParams.get("page")).toBe("2");
    await expect(page.getByText("Page 2")).toBeVisible();

    await page.goBack();
    await expect(page.getByText("Page 3")).toBeVisible();
    await page.getByRole("button", { name: "Hide dismissed" }).click();
    await expect(page.getByText("Page 1")).toBeVisible();
    await expect(page.getByText("Active notices")).toBeVisible();
    const url = new URL(page.url());
    expect(url.searchParams.get("page")).toBeNull();
    expect(url.searchParams.get("includeDismissed")).toBeNull();
    expect(url.searchParams.get("event")).toBe("notice-1");
    expect(url.searchParams.get("keep")).toBe("1");

    await page.goto("/notifications?page=0&includeDismissed=maybe");
    await expect(page.getByText("Page 1")).toBeVisible();
    await expect(page.getByText("Active notices")).toBeVisible();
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
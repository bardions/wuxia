# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: smoke.spec.ts >> dashboard notification entry opens the notifications inbox
- Location: tests/e2e/smoke.spec.ts:378:5

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByText('1 new')
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" getByText('1 new') with timeout 5000ms
  - waiting for getByText('1 new')

```

```yaml
- complementary:
  - img
  - paragraph: Chronicles
  - paragraph: Iron Fist Sect
  - text: Momentum 80%
  - navigation:
    - link "Today":
      - /url: /
      - img
      - text: Today
    - link "Chronicles":
      - /url: /chronicles
      - img
      - text: Chronicles
    - link "Decisions":
      - /url: /decisions
      - img
      - text: Decisions
    - link "Sect & Traditions":
      - /url: /sect
      - img
      - text: Sect & Traditions
    - link "Mastery Evolution":
      - /url: /sect/evolution
      - img
      - text: Mastery Evolution
    - link "Disciples & Elders":
      - /url: /agents
      - img
      - text: Disciples & Elders
    - link "Story Threads":
      - /url: /story-chains
      - img
      - text: Story Threads
    - link "Social & Gossip":
      - /url: /gossip
      - img
      - text: Social & Gossip
    - link "Notifications 1":
      - /url: /notifications
      - img
      - text: Notifications 1
    - img
    - text: Provincial Realm
    - button "Fog of War":
      - text: Fog of War
      - img
    - paragraph: Unlocks as renown spreads (>100 Prestige or Day 4)
  - link "Settings":
    - /url: /settings
    - img
    - text: Settings
  - link "Operations Gate":
    - /url: /operations
    - img
    - text: Operations Gate
- banner:
  - paragraph: Iron Fist Sect
  - paragraph: The Grand Sanctum • Morning Dispatch
  - link "80% Momentum":
    - /url: /decisions
  - link "Notifications":
    - /url: /notifications
    - img
  - button "Switch to Dark Mode":
    - img
- main:
  - img
  - text: Keeper's Orientation 3-Step Daily Loop
  - heading "Welcome to Iron Fist Sect" [level=2]
  - paragraph: This is a deterministic cultivation simulator where daily events shape a living story.
  - button "Toggle guide view":
    - img
  - button "Dismiss guide":
    - img
  - button "1 Read Today's Chronicle The living soul of the day":
    - text: "1"
    - img
    - paragraph: Read Today's Chronicle
    - paragraph: The living soul of the day
  - button "2 Discover Sect Mastery & Evolution Emergent identity without class locks":
    - text: "2"
    - img
    - paragraph: Discover Sect Mastery & Evolution
    - paragraph: Emergent identity without class locks
  - button "3 Direct Today's Momentum Your daily energy budget":
    - text: "3"
    - img
    - paragraph: Direct Today's Momentum
    - paragraph: Your daily energy budget
  - img
  - 'heading "Step 1: Read Today''s Chronicle" [level=3]'
  - paragraph: Every day, your disciples train, forge bonds, resolve rivalries, and make breakthroughs. The Chronicle reflects what happened while you were away.
  - link "Open Chronicle":
    - /url: /chronicles
    - text: Open Chronicle
    - img
  - img
  - strong: What is Momentum?
  - paragraph: The primary percentage-based sect energy. It is refreshed daily and powers your decisions.
  - img
  - strong: "Deterministic Simulation:"
  - paragraph: Outcomes are calculated strictly through rules and event chains—AI only writes the narrative chronicle.
  - img
  - text: Today's Chronicle Record Recorded at Dawn
  - link "Open Reading Room":
    - /url: /chronicles
    - img
    - text: Open Reading Room
    - img
  - heading "Waiting Upon the Chronicler's Ink" [level=1]
  - text: The morning mist clears over the mountain. Disciples have gathered before the incense burner to review today's forms and listen for news from the outer realm.
  - img
  - text: 0 Cultivators in Harmony
  - img
  - text: "Social Standing:"
  - strong: Emerging Local Sect
  - link "Inspect Underlying Story Threads":
    - /url: /story-chains
    - text: Inspect Underlying Story Threads
    - img
  - img
  - heading "The Sect Mandate & Opportunities" [level=2]
  - text: 80% Attention Available Expedition Crossing
  - img
  - heading "Wilderness Scouting" [level=4]
  - paragraph:
    - text: Choose between
    - strong: Split Scouting Pairs
    - text: for wider territory coverage or a
    - strong: Unified Cohort
    - text: for safety against ambush.
  - link "Select Strategy":
    - /url: /decisions
    - text: Select Strategy
    - img
  - text: Martial Guidance
  - img
  - heading "Inner Hall Forms" [level=4]
  - paragraph: Direct the disciples toward intensive blade sparring or contemplative scripture research to shape emerging masteries.
  - link "Direct Forms":
    - /url: /decisions
    - text: Direct Forms
    - img
  - text: Realm Social Standing
  - heading "Emerging Local Sect" [level=3]
  - paragraph: Known in nearby villages and valleys
  - img
  - img
  - img
  - img
  - img
  - text: Emerging Sect DNA
  - paragraph: Emerging Daoist Lineage
  - paragraph: Steered organically by your disciples' daily exploits.
  - text: Provincial Standing
  - paragraph: "Tier: Mortal"
  - link "Review Emergent Traditions →":
    - /url: /sect/evolution
  - complementary:
    - img
    - heading "Key Figures of the Hall" [level=3]
    - link "All (0)":
      - /url: /agents
    - text: Disciples & Aspirants
    - link "Inspect Lineage Map":
      - /url: /agents
      - text: Inspect Lineage Map
      - img
- alert
```

# Test source

```ts
  376 | });
  377 | 
  378 | test("dashboard notification entry opens the notifications inbox", async ({
  379 |   page,
  380 |   context,
  381 | }) => {
  382 |   await context.addCookies(
  383 |     localOrigins.flatMap((url) => [
  384 |       {
  385 |         name: "wuxia_access_token",
  386 |         value: "access-token",
  387 |         url,
  388 |       },
  389 |     ])
  390 |   );
  391 | 
  392 |   await page.route("**/api/backend/api/v1/player", async (route) => {
  393 |     await route.fulfill({
  394 |       status: 200,
  395 |       contentType: "application/json",
  396 |       body: JSON.stringify({
  397 |         id: "player-1",
  398 |         username: "keeper",
  399 |         email: "keeper@example.com",
  400 |         sects: [
  401 |           {
  402 |             id: "sect-1",
  403 |             name: "Iron Fist Sect",
  404 |             tier: "mortal",
  405 |             momentum_current: 80,
  406 |             momentum_cap: 100,
  407 |           },
  408 |         ],
  409 |       }),
  410 |     });
  411 |   });
  412 | 
  413 |   await page.route("**/api/backend/api/v1/chronicle**", async (route) => {
  414 |     await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  415 |   });
  416 |   await page.route("**/api/backend/api/v1/events**", async (route) => {
  417 |     await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  418 |   });
  419 |   await page.route("**/api/backend/api/v1/agents**", async (route) => {
  420 |     await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  421 |   });
  422 |   await page.route("**/api/backend/api/v1/sects/**", async (route) => {
  423 |     await route.fulfill({
  424 |       status: 200,
  425 |       contentType: "application/json",
  426 |       body: JSON.stringify({
  427 |         sect_id: "sect-1",
  428 |         mastery_states: [],
  429 |         identity_summary: {
  430 |           dominant_masteries: [],
  431 |           stage: "unknown",
  432 |           tradition_score: 0,
  433 |           support_masteries: [],
  434 |           tradition_scores: {},
  435 |           mastery_focus_tier: "individual",
  436 |         },
  437 |         identity_trend: {
  438 |           direction: "stable",
  439 |           headline: "",
  440 |           source: "summary",
  441 |           stage: "unknown",
  442 |           latest_event_at: null,
  443 |         },
  444 |         recent_discoveries: [],
  445 |         recent_identity_events: [],
  446 |       }),
  447 |     });
  448 |   });
  449 |   await page.route("**/api/backend/api/v1/notifications/summary", async (route) => {
  450 |     await route.fulfill({
  451 |       status: 200,
  452 |       contentType: "application/json",
  453 |       body: JSON.stringify({ unread_count: 1 }),
  454 |     });
  455 |   });
  456 |   await page.route("**/api/backend/api/v1/notifications**", async (route) => {
  457 |     await route.fulfill({
  458 |       status: 200,
  459 |       contentType: "application/json",
  460 |       body: JSON.stringify([
  461 |         {
  462 |           notification_id: "notification-1",
  463 |           event_id: "event-1",
  464 |           sect_name: "Iron Fist Sect",
  465 |           occurred_at: "2026-09-07T00:00:00Z",
  466 |           notification_kind: "discovery",
  467 |           headline: "An omen requires your attention",
  468 |           summary: "A quiet rivalry has sharpened in the archive.",
  469 |           unread: true,
  470 |         },
  471 |       ]),
  472 |     });
  473 |   });
  474 | 
  475 |   await page.goto("/");
> 476 |   await expect(page.getByText("1 new")).toBeVisible();
      |                                         ^ Error: expect(locator).toBeVisible() failed
  477 | 
  478 |   await page.getByRole("link", { name: /Open notifications/ }).click();
  479 |   await expect(page).toHaveURL(/\/notifications(\?event=.*)?$/);
  480 |   await expect(page.getByRole("heading", { name: "Notifications" })).toBeVisible();
  481 | });
  482 | 
  483 | test("session expiry redirects to session-expired with return path", async ({
  484 |   page,
  485 |   context,
  486 | }) => {
  487 |   await context.addCookies(
  488 |     localOrigins.flatMap((url) => [
  489 |       {
  490 |         name: "wuxia_access_token",
  491 |         value: "expired-access-token",
  492 |         url,
  493 |       },
  494 |       {
  495 |         name: "wuxia_csrf_token",
  496 |         value: "csrf-expired-token",
  497 |         url,
  498 |       },
  499 |     ])
  500 |   );
  501 | 
  502 |   await page.route("**/api/backend/api/v1/player", async (route) => {
  503 |     await route.fulfill({
  504 |       status: 401,
  505 |       contentType: "application/json",
  506 |       body: JSON.stringify({ detail: "token expired" }),
  507 |     });
  508 |   });
  509 | 
  510 |   await page.goto("/");
  511 |   await expect(page).toHaveURL(/\/session-expired\?next=%2F$/);
  512 |   await expect(page.getByText("Your session expired. Sign in again to return to your sect.")).toBeVisible();
  513 | 
  514 |   const loginLink = page.getByRole("link", { name: "Sign in" });
  515 |   await expect(loginLink).toHaveAttribute("href", /\/login\?next=%2F$/);
  516 | });
  517 | 
```
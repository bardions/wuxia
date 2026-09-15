# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: routes.spec.ts >> Alpha route smoke >> Today exposes the chronicle entry point
- Location: tests/e2e/routes.spec.ts:4:7

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByRole('link', { name: /Read full chronicle/i })
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" getByRole('link', { name: /Read full chronicle/i }) with timeout 5000ms
  - waiting for getByRole('link', { name: /Read full chronicle/i })

```

```yaml
- complementary:
  - img
  - paragraph: Chronicles
  - paragraph: Living Sect
  - text: Momentum 0%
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
    - link "Notifications":
      - /url: /notifications
      - img
      - text: Notifications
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
  - paragraph: The Living Sect
  - paragraph: The Grand Sanctum • Morning Dispatch
  - link "0% Momentum":
    - /url: /decisions
  - link "Notifications":
    - /url: /notifications
    - img
  - button "Switch to Dark Mode":
    - img
- main:
  - img
  - text: Keeper's Orientation 3-Step Daily Loop
  - heading "Welcome to your Cultivation Sect" [level=2]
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
  - text: 0% Attention Available Expedition Crossing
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
  1  | import { expect, test } from "@playwright/test";
  2  | 
  3  | test.describe("Alpha route smoke", () => {
  4  |   test("Today exposes the chronicle entry point", async ({ page }) => {
  5  |     await page.goto("/");
> 6  |     await expect(page.getByRole("link", { name: /Read full chronicle/i })).toBeVisible();
     |                                                                            ^ Error: expect(locator).toBeVisible() failed
  7  |   });
  8  | 
  9  |   test("Daily Decisions exposes supported and review-only actions", async ({ page }) => {
  10 |     await page.goto("/decisions");
  11 |     await expect(page.getByRole("heading", { name: "Daily Decisions" })).toBeVisible();
  12 |     await expect(page.getByText("Fund Sword Hall")).toBeVisible();
  13 |     await expect(page.getByText("Specialized preview required").first()).toBeVisible();
  14 |   });
  15 | 
  16 |   test("protected route redirects without a session", async ({ page }) => {
  17 |     await page.goto("/notifications");
  18 |     await expect(page).toHaveURL(/\/login\?next=%2Fnotifications/);
  19 |   });
  20 | });
  21 | 
  22 | test.describe("Alpha accessibility contract", () => {
  23 |   test("login has labelled controls and a primary action", async ({ page }) => {
  24 |     await page.goto("/login");
  25 |     await expect(page.getByLabel("Email")).toBeVisible();
  26 |     await expect(page.getByLabel("Password")).toBeVisible();
  27 |     await expect(page.getByRole("button", { name: "Continue" })).toBeVisible();
  28 |   });
  29 | });
```
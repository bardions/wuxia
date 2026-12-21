import { defineConfig, devices } from "@playwright/test";

const playwrightPort = Number(process.env.PLAYWRIGHT_PORT ?? "3000");
if (!Number.isInteger(playwrightPort) || playwrightPort < 1024 || playwrightPort > 65535) {
  throw new Error("PLAYWRIGHT_PORT must be an integer between 1024 and 65535.");
}

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 2 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: `http://localhost:${playwrightPort}`,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: `npm run dev -- --port ${playwrightPort}`,
    url: `http://localhost:${playwrightPort}`,
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
    env: {
      FASTAPI_INTERNAL_URL: "http://127.0.0.1:18000",
      ADMIN_API_KEY: "test-admin-key",
      OPERATIONS_PLAYER_IDS: "player-1",
      NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED: "true",
      NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED:
        process.env.NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED ?? "false",
      NEXT_PUBLIC_SURVIVAL_RETREAT_ENABLED:
        process.env.NEXT_PUBLIC_SURVIVAL_RETREAT_ENABLED ?? "false",
      NEXT_PUBLIC_PHYSICAL_CHALLENGES_ENABLED:
        process.env.NEXT_PUBLIC_PHYSICAL_CHALLENGES_ENABLED ?? "false",
      NEXT_PUBLIC_STORY_ISSUES_ENABLED: process.env.NEXT_PUBLIC_STORY_ISSUES_ENABLED ?? "true",
      NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED: process.env.NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED ?? "false",
    },
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});

import { defineConfig, devices } from "@playwright/test";

const baseURL = "http://127.0.0.1:3100";

export default defineConfig({
  testDir: "./tests/visual",
  fullyParallel: false,
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  reporter: process.env.CI ? "github" : "list",
  snapshotPathTemplate: "{testDir}/{testFileName}-snapshots/{arg}{ext}",
  expect: {
    toHaveScreenshot: {
      animations: "disabled",
      caret: "hide",
      scale: "css",
      maxDiffPixelRatio: 0.005,
    },
  },
  use: {
    ...devices["Desktop Chrome"],
    baseURL,
    locale: "en-US",
    timezoneId: "UTC",
    colorScheme: "light",
    serviceWorkers: "block",
    trace: "retain-on-failure",
  },
  webServer: {
    command: "node scripts/start-visual-server.mjs",
    url: baseURL,
    reuseExistingServer: false,
    timeout: 30_000,
    env: {
      FASTAPI_INTERNAL_URL: "https://frontend-build.invalid",
      ADMIN_API_KEY: "test-admin-key",
      NEXT_PUBLIC_DEMO_MODE: "false",
      NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED: "true",
      NEXT_PUBLIC_STORY_ISSUES_ENABLED: process.env.NEXT_PUBLIC_STORY_ISSUES_ENABLED ?? "true",
    },
  },
  projects: [{ name: "chromium-visual", use: { ...devices["Desktop Chrome"] } }],
});

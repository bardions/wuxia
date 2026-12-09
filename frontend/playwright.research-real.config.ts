import { defineConfig } from "@playwright/test";

const backendUrl = process.env.SPRINT18_REAL_BACKEND_URL;
const frontendPort = Number(process.env.SPRINT18_REAL_FRONTEND_PORT);
const focusEnabled = process.env.NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED;

if (
  !backendUrl ||
  !/^http:\/\/127\.0\.0\.1:\d+$/.test(backendUrl) ||
  !Number.isInteger(frontendPort) ||
  frontendPort < 1024 ||
  frontendPort > 65535 ||
  !process.env.SPRINT18_REAL_CONTROL_TOKEN ||
  !process.env.NEXT_DIST_DIR ||
  (focusEnabled !== "false" && focusEnabled !== "true")
) {
  throw new Error("Run this suite through the Sprint 18 real-browser pytest harness.");
}

export default defineConfig({
  testDir: "./tests/real",
  testMatch: "research-response-loss.spec.ts",
  workers: 1,
  retries: 0,
  maxFailures: 1,
  timeout: 120_000,
  expect: { timeout: 30_000 },
  reporter: "list",
  outputDir: process.env.SPRINT18_REAL_OUTPUT_DIR,
  use: {
    actionTimeout: 30_000,
    baseURL: `http://127.0.0.1:${frontendPort}`,
    trace: "off",
    screenshot: "off",
    video: "off",
  },
  webServer: {
    command: `npm run dev -- --hostname 127.0.0.1 --port ${frontendPort}`,
    url: `http://127.0.0.1:${frontendPort}/login`,
    reuseExistingServer: false,
    timeout: 120_000,
    env: {
      FASTAPI_INTERNAL_URL: backendUrl,
      NEXT_PUBLIC_DEMO_MODE: "false",
      NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED: focusEnabled,
      NEXT_PUBLIC_STORY_ISSUES_ENABLED: "false",
      NEXT_TELEMETRY_DISABLED: "1",
    },
  },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
});

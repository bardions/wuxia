import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { expect, test } from "@playwright/test";

const localOrigins = [
  "http://127.0.0.1:3000",
  "http://localhost:3000",
  "http://127.0.0.1:13000",
  "http://localhost:13000",
];
const backendHost = "127.0.0.1";
const backendPort = 18000;

let backendServer: Server | undefined;
let lastAuthHeader: string | undefined;
let lastAdminHeader: string | undefined;

function writeJson(response: ServerResponse<IncomingMessage>, status: number, payload: unknown) {
  response.writeHead(status, { "content-type": "application/json" });
  response.end(JSON.stringify(payload));
}

test.describe("admin operational dashboard authorization", () => {
  test.describe.configure({ mode: "serial" });

  test.beforeAll(async () => {
    backendServer = createServer((request, response) => {
      if (!request.url?.startsWith("/api/v1/admin/events/metrics/operational-dashboard")) {
        writeJson(response, 404, { error: { code: "NOT_FOUND" } });
        return;
      }

      lastAuthHeader = request.headers.authorization;
      lastAdminHeader = request.headers["x-admin-key"] as string | undefined;

      if (!lastAuthHeader || !lastAdminHeader) {
        writeJson(response, 403, { error: { code: "AUTH_FORBIDDEN" } });
        return;
      }

      writeJson(response, 200, {
        metric_date: "2026-09-08",
        queue_pending: 0,
        queue_processing: 0,
        queue_failed: 0,
        queue_dead_letter: 0,
        queue_published: 0,
        queue_oldest_pending_age_seconds: 0,
        chronicle_success_rate: 1,
        simulation_failures: 0,
        avg_chronicle_latency_seconds: 0,
        p95_chronicle_latency_seconds: 0,
        chronicle_open_rate: 1,
        notification_interaction_rate: 1,
        daily_return_rate: 1,
        thresholds: {
          outbox_lag_seconds: 60,
          outbox_failed_messages: 5,
          outbox_dead_letter_messages: 0,
          max_chronicle_failure_rate: 0.1,
          max_chronicle_latency_seconds: 900,
          min_chronicle_open_rate: 0.2,
          min_notification_interaction_rate: 0.2,
          min_daily_return_rate: 0.2,
        },
        alerts: [],
      });
    });

    await new Promise<void>((resolve, reject) => {
      backendServer?.once("error", reject);
      backendServer?.listen(backendPort, backendHost, () => resolve());
    });
  });

  test.afterAll(async () => {
    await new Promise<void>((resolve) => {
      if (!backendServer) {
        resolve();
        return;
      }
      backendServer.close(() => resolve());
    });
    backendServer = undefined;
  });

  test("rejects BFF admin route without session cookie", async ({ page }) => {
    await page.goto("/login");

    const result = await page.evaluate(async () => {
      const response = await fetch("/api/admin/operational-dashboard?metric_date=2026-09-08", {
        credentials: "include",
      });
      const body = await response.json();
      return { status: response.status, body };
    });

    expect(result.status).toBe(401);
    expect(result.body.error.code).toBe("AUTH_MISSING_TOKEN");
  });

  test("allows BFF admin route for approved principal path", async ({ page, context }) => {
    await context.addCookies(
      localOrigins.map((url) => ({
        name: "wuxia_access_token",
        value: "access-token",
        url,
      }))
    );

    await page.goto("/operations");

    const result = await page.evaluate(async () => {
      const response = await fetch("/api/admin/operational-dashboard?metric_date=2026-09-08", {
        credentials: "include",
      });
      const body = await response.json();
      return { status: response.status, body };
    });

    expect(result.status).toBe(200);
    expect(result.body.metric_date).toBe("2026-09-08");
    expect(lastAuthHeader).toBe("Bearer access-token");
    expect(lastAdminHeader).toBe("test-admin-key");
  });
});

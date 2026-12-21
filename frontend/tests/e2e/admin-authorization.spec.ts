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
let playerAuthHeaders: string[] = [];
let refreshCalls = 0;

function writeJson(
  response: ServerResponse<IncomingMessage>,
  status: number,
  payload: unknown,
  headers: Record<string, string> = {},
) {
  response.writeHead(status, { "content-type": "application/json", ...headers });
  response.end(JSON.stringify(payload));
}

test.describe("admin operational dashboard authorization and BFF server contracts", () => {
  test.describe.configure({ mode: "serial" });

  test.beforeAll(async () => {
    refreshCalls = 0;
    playerAuthHeaders = [];
    backendServer = createServer(async (request, response) => {
      if (request.url === "/api/v1/auth/logout") {
        let body = "";
        for await (const chunk of request) body += chunk;
        if (body.includes("rejected-refresh-token")) {
          writeJson(response, 503, { error: "Revocation unavailable." });
        } else {
          response.writeHead(204);
          response.end();
        }
        return;
      }
      if (request.url === "/api/v1/auth/refresh") {
        refreshCalls += 1;
        await new Promise((resolve) => setTimeout(resolve, 80));
        writeJson(response, 200, {
          access_token: "rotated-access-token-99",
          refresh_token: "rotated-refresh-token-99",
        });
        return;
      }

      if (request.url?.startsWith("/api/v1/player")) {
        const auth = request.headers.authorization;
        playerAuthHeaders.push(auth || "");
        if (auth === "Bearer unavailable-token" || auth === "Bearer malformed-token") {
          writeJson(response, auth === "Bearer unavailable-token" ? 503 : 200, { error: "Unavailable" });
          return;
        }
        if (auth === "Bearer ordinary-token") {
          writeJson(response, 200, { id: "ordinary-player", username: "ordinary", sects: [] });
          return;
        }
        if (auth === "Bearer access-token") {
          writeJson(response, 200, {
            id: "player-1",
            username: "keeper",
            email: "keeper@example.com",
            sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "sky", sect_age: 20, momentum_current: 72, momentum_cap: 100 }],
          });
          return;
        }
        if (auth === "Bearer expired-token") {
          writeJson(response, 401, { error: { code: "AUTH_EXPIRED_TOKEN" } });
          return;
        }
        if (auth === "Bearer rotated-access-token-99") {
          writeJson(response, 200, {
            id: "player-1",
            username: "keeper",
            email: "keeper@example.com",
            sects: [{ id: "sect-1", name: "Cloud Peak Sect", tier: "sky", momentum_current: 72, momentum_cap: 100 }],
          });
          return;
        }
        writeJson(response, 401, { error: { code: "AUTH_INVALID_TOKEN" } });
        return;
      }

      if (request.url?.startsWith("/api/v1/agents/agent-cache-")) {
        const unavailable = request.url.includes("unavailable");
        writeJson(
          response,
          unavailable ? 503 : 200,
          { wisdom: { status: "not_started", value: null } },
          { "cache-control": "private, no-store" },
        );
        return;
      }

      if (request.url?.startsWith("/api/v1/events")) {
        writeJson(response, 200, Array.from({ length: 6 }, (_, index) => ({
          id: `founding-event-${index + 1}`,
          sect_id: "sect-1",
          event_type: "training",
          severity: 0.5,
          context: { system: "founding_era", resolution_mode: "immediate", chapter: index + 1 },
          occurred_at: `2026-09-${String(index + 1).padStart(2, "0")}T08:00:00Z`,
          participants: [],
        })));
        return;
      }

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
        decision_completed_players: 2,
        return_after_consequence_players: 1,
        registration_players: 8,
        onboarding_completed_players: 7,
        daily_runs_enqueued_players: 6,
        action_submitted_players: 5,
        historical_sites_viewed_players: 4,
        expeditions_submitted_players: 3,
        expedition_results_viewed_players: 2,
        storyteller_fallbacks: 1,
        storyteller_failures: 1,
        worker_failure_ticks: 1,
        worker_failures: 2,
        daily_return_rate: 1,
        d1_return_rate: 1,
        d7_return_rate: 1,
        thresholds: {
          outbox_lag_seconds: 60,
          outbox_failed_messages: 5,
          outbox_dead_letter_messages: 0,
          max_chronicle_failure_rate: 0.1,
          max_chronicle_latency_seconds: 900,
          min_chronicle_open_rate: 0.2,
          min_notification_interaction_rate: 0.2,
          min_daily_return_rate: 0.2,
          min_d1_return_rate: 0.15,
          min_d7_return_rate: 0.08,
        },
        alerts: [],
      });
    });

    await new Promise<void>((resolve, reject) => {
      backendServer?.once("error", reject);
      backendServer?.listen(backendPort, backendHost, () => resolve());
    });
  });

  test("Sprint 33 eligibility is authenticated, allowlisted and private", async ({ request }) => {
    for (const [token, status, eligible] of [
      ["", 401, undefined], ["ordinary-token", 200, false],
      ["access-token", 200, true], ["expired-token", 401, undefined],
      ["unavailable-token", 503, undefined], ["malformed-token", 502, undefined],
    ] as const) {
      const response = await request.get("/api/auth/operator-eligibility", {
        headers: { cookie: token ? `wuxia_access_token=${token}` : "" },
      });
      expect(response.status()).toBe(status);
      expect(response.headers()["cache-control"]).toBe("private, no-store");
      expect((await response.json()).eligible).toBe(eligible);
    }
  });

  test("Sprint 33 eligibility refreshes expired access before hiding an approved operator", async ({ page, context }) => {
    refreshCalls = 0;
    await context.addCookies(localOrigins.flatMap((url) => [
      { name: "wuxia_access_token", value: "expired-token", url },
      { name: "wuxia_refresh_token", value: "eligibility-refresh-token", url },
    ]));
    await page.goto("/settings");
    await expect(page.getByRole("link", { name: "Operations Gate", exact: true })).toBeVisible();
    expect(refreshCalls).toBe(1);
    expect(playerAuthHeaders).toContain("Bearer rotated-access-token-99");
  });

  test("Sprint 33 logout preserves retry cookies on backend failure and clears them on success", async ({ request }) => {
    for (const [refresh, status] of [["rejected-refresh-token", 503], ["valid-refresh-token", 204]] as const) {
      const response = await request.post("/api/auth/logout", {
        headers: {
          cookie: `wuxia_access_token=access-token; wuxia_refresh_token=${refresh}; wuxia_csrf_token=csrf-test-token`,
          "x-csrf-token": "csrf-test-token", "sec-fetch-site": "same-origin",
        },
      });
      expect(response.status()).toBe(status);
      const cookies = response.headers()["set-cookie"] || "";
      if (status === 204) {
        expect(cookies).toContain("wuxia_access_token=;");
        expect(cookies).toContain("wuxia_refresh_token=;");
        expect(cookies).toContain("wuxia_csrf_token=;");
      } else {
        expect(cookies).not.toContain("Max-Age=0");
        expect((await response.json()).error).toContain("could not be confirmed");
      }
    }
  });

  test("Sprint 33 missing refresh cookie clears local cookies but does not claim server revocation", async ({ request }) => {
    for (const cookie of [
      "wuxia_access_token=access-token; wuxia_csrf_token=csrf-test-token",
      "wuxia_csrf_token=csrf-test-token",
    ]) {
      const response = await request.post("/api/auth/logout", {
        headers: {
          cookie,
          "x-csrf-token": "csrf-test-token",
          "sec-fetch-site": "same-origin",
        },
      });
      expect(response.status()).toBe(409);
      expect((await response.json()).error.code).toBe("AUTH_REFRESH_TOKEN_MISSING");
      const cookies = response.headers()["set-cookie"] || "";
      expect(cookies).toContain("wuxia_access_token=;");
      expect(cookies).toContain("wuxia_refresh_token=;");
      expect(cookies).toContain("wuxia_csrf_token=;");
    }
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

  test("BFF preserves private no-store headers on development success and failure", async ({
    request,
  }) => {
    const success = await request.get(
      "/api/backend/api/v1/agents/agent-cache-success/development",
    );
    const failure = await request.get(
      "/api/backend/api/v1/agents/agent-cache-unavailable/development",
    );

    expect(success.status()).toBe(200);
    expect(success.headers()["cache-control"]).toBe("private, no-store");
    expect(failure.status()).toBe(503);
    expect(failure.headers()["cache-control"]).toBe("private, no-store");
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

  test("concurrent requests with expired access token trigger single-flight refresh and rotate cleanly", async ({
    page,
    context,
  }) => {
    refreshCalls = 0;
    await context.addCookies(
      localOrigins.map((url) => ({
        name: "wuxia_access_token",
        value: "expired-token",
        url,
      }))
    );
    await context.addCookies(
      localOrigins.map((url) => ({
        name: "wuxia_refresh_token",
        value: "valid-refresh-token",
        url,
      }))
    );

    await page.goto("/login");

    const results = await page.evaluate(async () => {
      const promises = Array.from({ length: 5 }, () =>
        fetch("/api/backend/api/v1/player", {
          credentials: "include",
        }).then(async (res) => ({
          status: res.status,
          body: await res.json(),
        }))
      );
      return Promise.all(promises);
    });

    expect(results).toHaveLength(5);
    for (const res of results) {
      expect(res.status).toBe(200);
      expect(res.body.id).toBe("player-1");
      expect(res.body.username).toBe("keeper");
    }

    // Verify single-flight refresh coordination: only 1 call to /auth/refresh despite 5 concurrent 401s
    expect(refreshCalls).toBe(1);
  });
});

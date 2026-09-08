import { NextResponse } from "next/server";
import { cookies } from "next/headers";

const backendUrl = process.env.FASTAPI_INTERNAL_URL || "http://localhost:8000";
const ADMIN_KEY_HEADER = "x-admin-key";

function jsonError(status: number, code: string, message: string) {
  return NextResponse.json({ error: { code, message } }, { status });
}

export async function GET(request: Request) {
  const url = new URL(request.url);
  const metricDate = url.searchParams.get("metric_date") || new Date().toISOString().slice(0, 10);
  const accessToken = (await cookies()).get("wuxia_access_token")?.value;
  if (!accessToken) {
    return jsonError(401, "AUTH_MISSING_TOKEN", "Missing bearer token.");
  }

  const adminApiKey = process.env.ADMIN_API_KEY;
  if (!adminApiKey) {
    return jsonError(503, "ADMIN_NOT_CONFIGURED", "Admin API key is not configured.");
  }

  const response = await fetch(`${backendUrl}/api/v1/admin/events/metrics/operational-dashboard?metric_date=${encodeURIComponent(metricDate)}`, {
    headers: {
      authorization: `Bearer ${accessToken}`,
      [ADMIN_KEY_HEADER]: adminApiKey,
    },
    cache: "no-store",
  });
  const body = await response.text();
  return new NextResponse(body, {
    status: response.status,
    headers: { "content-type": response.headers.get("content-type") || "application/json" },
  });
}

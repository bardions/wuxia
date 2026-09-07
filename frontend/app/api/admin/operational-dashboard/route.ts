import { NextResponse } from "next/server";
import { cookies } from "next/headers";

const backendUrl = process.env.FASTAPI_INTERNAL_URL || "http://localhost:8000";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const metricDate = url.searchParams.get("metric_date") || new Date().toISOString().slice(0, 10);
  const accessToken = (await cookies()).get("wuxia_access_token")?.value;
  const adminApiKey = process.env.ADMIN_API_KEY;
  const response = await fetch(`${backendUrl}/api/v1/admin/events/metrics/operational-dashboard?metric_date=${encodeURIComponent(metricDate)}`, {
    headers: {
      authorization: accessToken ? `Bearer ${accessToken}` : "",
      ...(adminApiKey ? { "x-admin-key": adminApiKey } : {}),
    },
    cache: "no-store",
  });
  const body = await response.text();
  return new NextResponse(body, {
    status: response.status,
    headers: { "content-type": response.headers.get("content-type") || "application/json" },
  });
}

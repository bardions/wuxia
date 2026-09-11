import { NextResponse } from "next/server";
import { setCsrfCookie, validateMutationCsrf } from "@/lib/server-csrf";

const backendUrl = process.env.FASTAPI_INTERNAL_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function POST(request: Request) {
  const csrfFailure = await validateMutationCsrf(request, { requireSession: false });
  if (csrfFailure) {
    return csrfFailure;
  }

  const response = await fetch(`${backendUrl}/api/v1/auth/login`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: await request.text(),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) return NextResponse.json(payload, { status: response.status });

  const nextResponse = NextResponse.json({ authenticated: true });
  const tokens = payload as { access_token?: string; refresh_token?: string };
  if (tokens.access_token) nextResponse.cookies.set("wuxia_access_token", tokens.access_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/" });
  if (tokens.refresh_token) nextResponse.cookies.set("wuxia_refresh_token", tokens.refresh_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/" });
  if (tokens.access_token || tokens.refresh_token) setCsrfCookie(nextResponse);
  return nextResponse;
}

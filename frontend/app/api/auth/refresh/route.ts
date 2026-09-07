import { NextResponse } from "next/server";
import { backendRequest, refreshToken } from "@/lib/server-api";
import { setCsrfCookie, validateMutationCsrf } from "@/lib/server-csrf";

export async function POST(request: Request) {
  const csrfFailure = await validateMutationCsrf(request);
  if (csrfFailure) {
    return csrfFailure;
  }

  const token = await refreshToken();
  if (!token) return NextResponse.json({ authenticated: false }, { status: 401 });
  const response = await backendRequest("/api/v1/auth/refresh", { method: "POST", body: JSON.stringify({ refresh_token: token }) });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) return NextResponse.json(payload, { status: response.status });
  const nextResponse = NextResponse.json({ authenticated: true });
  if (payload.access_token) nextResponse.cookies.set("wuxia_access_token", payload.access_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/" });
  if (payload.refresh_token) nextResponse.cookies.set("wuxia_refresh_token", payload.refresh_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/" });
  if (payload.access_token || payload.refresh_token) setCsrfCookie(nextResponse);
  return nextResponse;
}
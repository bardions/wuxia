import { NextResponse } from "next/server";
import { backendRequest, refreshToken } from "@/lib/server-api";
import { validateMutationCsrf } from "@/lib/server-csrf";

export async function POST(request: Request) {
  const csrfFailure = await validateMutationCsrf(request);
  if (csrfFailure) {
    return csrfFailure;
  }

  const token = await refreshToken();
  if (!token) {
    const response = NextResponse.json({
      error: {
        code: "AUTH_REFRESH_TOKEN_MISSING",
        message: "Local sign-out completed, but server session revocation could not be confirmed.",
      },
    }, { status: 409, headers: { "cache-control": "private, no-store" } });
    response.cookies.delete("wuxia_access_token");
    response.cookies.delete("wuxia_refresh_token");
    response.cookies.delete("wuxia_csrf_token");
    return response;
  }
  if (token) {
    const backend = await backendRequest("/api/v1/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: token }),
    });
    if (!backend.ok) {
      return NextResponse.json({ error: "Server sign-out could not be confirmed. Retry sign-out." }, {
        status: backend.status, headers: { "cache-control": "private, no-store" },
      });
    }
  }
  const response = new NextResponse(null, { status: 204 });
  response.cookies.delete("wuxia_access_token");
  response.cookies.delete("wuxia_refresh_token");
  response.cookies.delete("wuxia_csrf_token");
  return response;
}

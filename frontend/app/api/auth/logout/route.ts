import { NextResponse } from "next/server";
import { backendRequest, refreshToken } from "@/lib/server-api";
import { validateMutationCsrf } from "@/lib/server-csrf";

export async function POST(request: Request) {
  const csrfFailure = await validateMutationCsrf(request);
  if (csrfFailure) {
    return csrfFailure;
  }

  const token = await refreshToken();
  if (token) {
    await backendRequest("/api/v1/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: token }),
    });
  }
  const response = new NextResponse(null, { status: 204 });
  response.cookies.delete("wuxia_access_token");
  response.cookies.delete("wuxia_refresh_token");
  response.cookies.delete("wuxia_csrf_token");
  return response;
}

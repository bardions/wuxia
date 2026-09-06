import { NextResponse } from "next/server";
import { backendRequest, refreshToken } from "@/lib/server-api";

export async function POST() {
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
  return response;
}

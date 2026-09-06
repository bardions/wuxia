import { NextResponse } from "next/server";
import { backendRequest } from "@/lib/server-api";

export async function GET() {
  const response = await backendRequest("/api/v1/player");
  if (!response.ok) return NextResponse.json({ authenticated: false }, { status: response.status });
  return NextResponse.json({ authenticated: true, player: await response.json() });
}

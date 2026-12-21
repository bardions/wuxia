import { NextResponse } from "next/server";
import { backendRequest } from "@/lib/server-api";
import { cookies } from "next/headers";

export async function GET() {
  const headers = { "cache-control": "private, no-store" };
  if (!(await cookies()).get("wuxia_access_token")?.value) {
    return NextResponse.json({ error: "Missing session token." }, { status: 401, headers });
  }
  let response: Response;
  try {
    response = await backendRequest("/api/v1/player");
  } catch (error) {
    console.error("Operator eligibility could not reach the player service.", error);
    return NextResponse.json({ error: "Operator eligibility could not be verified." }, { status: 503, headers });
  }
  if (!response.ok) {
    return NextResponse.json({ error: "Operator eligibility could not be verified." }, {
      status: response.status, headers,
    });
  }
  let player: unknown;
  try {
    player = await response.json();
  } catch (error) {
    console.error("Operator eligibility received invalid player JSON.", error);
    return NextResponse.json({ error: "Invalid player response." }, { status: 502, headers });
  }
  if (!player || typeof player !== "object" || !("id" in player) || typeof player.id !== "string") {
    return NextResponse.json({ error: "Invalid player response." }, { status: 502, headers });
  }
  const approvedIds = (process.env.OPERATIONS_PLAYER_IDS || "").split(",").map((id) => id.trim()).filter(Boolean);
  return NextResponse.json({ eligible: Boolean(process.env.ADMIN_API_KEY) && approvedIds.includes(player.id) }, { headers });
}

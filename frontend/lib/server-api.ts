import { cookies } from "next/headers";

const backendUrl = process.env.FASTAPI_INTERNAL_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function backendRequest(path: string, init: RequestInit = {}) {
  const cookieStore = await cookies();
  const accessToken = cookieStore.get("wuxia_access_token")?.value;
  return fetch(`${backendUrl}${path}`, {
    ...init,
    headers: {
      ...init.headers,
      ...(accessToken ? { authorization: `Bearer ${accessToken}` } : {}),
      "content-type": "application/json",
    },
    cache: "no-store",
  });
}

export async function refreshToken() {
  return (await cookies()).get("wuxia_refresh_token")?.value;
}

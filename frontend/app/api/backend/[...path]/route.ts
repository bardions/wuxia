import { NextResponse } from "next/server";
import { cookies } from "next/headers";
import { setCsrfCookie, validateMutationCsrf } from "@/lib/server-csrf";

const backendUrl = process.env.FASTAPI_INTERNAL_URL || "http://localhost:8000";

declare global {
  var __wuxia_refresh_in_flight: Map<string, Promise<{ access_token: string; refresh_token: string } | undefined>> | undefined;
}

const refreshMap = globalThis.__wuxia_refresh_in_flight || (globalThis.__wuxia_refresh_in_flight = new Map());

async function callBackend(
  path: string,
  method: string,
  body: string | undefined,
  accessToken?: string,
  passthroughHeaders?: Record<string, string>,
) {
  return fetch(`${backendUrl}/${path}`, {
    method,
    body: method === "GET" || method === "HEAD" ? undefined : body,
    headers: {
      ...(body ? { "content-type": "application/json" } : {}),
      ...(accessToken ? { authorization: `Bearer ${accessToken}` } : {}),
      ...(passthroughHeaders || {}),
    },
    cache: "no-store",
  });
}

async function refreshAccessToken(refreshToken: string) {
  const existing = refreshMap.get(refreshToken);
  if (existing) {
    return existing;
  }
  const promise = (async () => {
    const response = await callBackend("api/v1/auth/refresh", "POST", JSON.stringify({ refresh_token: refreshToken }));
    if (!response.ok) return undefined;
    return response.json() as Promise<{ access_token: string; refresh_token: string }>;
  })();
  refreshMap.set(refreshToken, promise);
  try {
    return await promise;
  } finally {
    setTimeout(() => {
      if (refreshMap.get(refreshToken) === promise) {
        refreshMap.delete(refreshToken);
      }
    }, 5000);
  }
}

async function handler(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const csrfFailure = await validateMutationCsrf(request);
  if (csrfFailure) {
    return csrfFailure;
  }

  const { path } = await context.params;
  const requestUrl = new URL(request.url);
  const queryString = requestUrl.search;
  const targetPath = `${path.join("/")}${queryString}`;
  const body = request.method === "GET" || request.method === "HEAD" ? undefined : await request.text();
  const idempotencyKey = request.headers.get("idempotency-key");
  const passthroughHeaders: Record<string, string> = {};
  if (idempotencyKey) {
    passthroughHeaders["Idempotency-Key"] = idempotencyKey;
  }
  const cookieStore = await cookies();
  let accessToken = cookieStore.get("wuxia_access_token")?.value;
  const refreshToken = cookieStore.get("wuxia_refresh_token")?.value;
  let response = await callBackend(targetPath, request.method, body, accessToken, passthroughHeaders);
  let rotated: { access_token: string; refresh_token: string } | undefined;

  if (response.status === 401 && refreshToken) {
    rotated = await refreshAccessToken(refreshToken);
    if (rotated) {
      response = await callBackend(targetPath, request.method, body, rotated.access_token, passthroughHeaders);
    }
  }

  const responseBody = await response.text();
  const responseHeaders = new Headers({
    "content-type": response.headers.get("content-type") || "application/json",
  });
  const cacheControl = response.headers.get("cache-control");
  if (cacheControl) {
    responseHeaders.set("cache-control", cacheControl);
  }
  const nextResponse = new NextResponse(responseBody, {
    status: response.status,
    headers: responseHeaders,
  });
  if (rotated) {
    const options = { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax" as const, path: "/" };
    nextResponse.cookies.set("wuxia_access_token", rotated.access_token, options);
    nextResponse.cookies.set("wuxia_refresh_token", rotated.refresh_token, options);
    setCsrfCookie(nextResponse);
  }
  if (response.status === 401) {
    nextResponse.cookies.delete("wuxia_access_token");
    nextResponse.cookies.delete("wuxia_refresh_token");
    nextResponse.cookies.delete("wuxia_csrf_token");
  }
  return nextResponse;
}

export const GET = handler;
export const POST = handler;
export const PUT = handler;
export const PATCH = handler;
export const DELETE = handler;
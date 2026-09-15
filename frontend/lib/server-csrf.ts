import { randomUUID, timingSafeEqual } from "node:crypto";
import { cookies } from "next/headers";
import { NextResponse } from "next/server";

const ACCESS_COOKIE = "wuxia_access_token";
const REFRESH_COOKIE = "wuxia_refresh_token";
const CSRF_COOKIE = "wuxia_csrf_token";
const CSRF_HEADER = "x-csrf-token";

const MUTATION_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

function normalizeHost(hostname: string): string {
  const value = hostname.toLowerCase();
  if (
    value === "localhost" ||
    value === "127.0.0.1" ||
    value === "0.0.0.0" ||
    value === "::1" ||
    value === "[::1]"
  ) {
    return "127.0.0.1";
  }
  return value;
}

function normalizeOrigin(value: string | null): string | null {
  if (!value) {
    return null;
  }

  try {
    const parsed = new URL(value);
    const normalizedHost = normalizeHost(parsed.hostname);
    const port = parsed.port && !["80", "443"].includes(parsed.port) ? `:${parsed.port}` : "";
    return `${parsed.protocol}//${normalizedHost}${port}`.toLowerCase();
  } catch {
    return null;
  }
}

function getExpectedOrigin(request: Request): string | null {
  const host = request.headers.get("x-forwarded-host") || request.headers.get("host");
  if (host) {
    const proto = request.headers.get("x-forwarded-proto") || (request.url.startsWith("https") ? "https" : "http");
    const parsedProto = proto.includes("https") ? "https:" : "http:";
    const [h, p] = host.split(":");
    const normalizedH = normalizeHost(h);
    const port = p && !["80", "443"].includes(p) ? `:${p}` : "";
    return `${parsedProto}//${normalizedH}${port}`.toLowerCase();
  }
  return normalizeOrigin(request.url);
}

function isSafeOrigin(request: Request): boolean {
  const expectedOrigin = getExpectedOrigin(request);
  const origin = normalizeOrigin(request.headers.get("origin"));
  const referer = request.headers.get("referer");
  const fetchSite = request.headers.get("sec-fetch-site");

  if (origin && expectedOrigin) {
    return origin === expectedOrigin;
  }

  if (referer && expectedOrigin) {
    const refererOrigin = normalizeOrigin(referer);
    if (refererOrigin) {
      return refererOrigin === expectedOrigin;
    }
    return referer === expectedOrigin || referer.startsWith(`${expectedOrigin}/`);
  }

  // Some same-origin browser requests omit Origin/Referer; keep CSRF strict by
  // only accepting explicit same-origin fetch-site signals.
  if (fetchSite) {
    return fetchSite === "same-origin";
  }

  // Production mutations require an explicit browser same-origin signal. Local
  // development keeps the compatibility fallback for non-browser test clients.
  return process.env.NODE_ENV !== "production";
}

function secureEquals(left: string, right: string): boolean {
  const leftBytes = Buffer.from(left);
  const rightBytes = Buffer.from(right);
  if (leftBytes.length !== rightBytes.length) {
    return false;
  }
  return timingSafeEqual(leftBytes, rightBytes);
}

export function setCsrfCookie(response: NextResponse, token?: string): string {
  const csrfToken = token || randomUUID();
  response.cookies.set(CSRF_COOKIE, csrfToken, {
    httpOnly: false,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
  });
  return csrfToken;
}

export async function validateMutationCsrf(
  request: Request,
  options?: { requireSession?: boolean }
): Promise<NextResponse | undefined> {
  if (!MUTATION_METHODS.has(request.method.toUpperCase())) {
    return undefined;
  }

  if (!isSafeOrigin(request)) {
    return NextResponse.json(
      {
        code: "CSRF_ORIGIN_INVALID",
        message: "Mutation origin is not allowed.",
      },
      { status: 403 }
    );
  }

  if (options?.requireSession === false) {
    return undefined;
  }

  const cookieStore = await cookies();
  const hasSession = Boolean(cookieStore.get(ACCESS_COOKIE)?.value || cookieStore.get(REFRESH_COOKIE)?.value);
  if (!hasSession) {
    return undefined;
  }

  const cookieToken = cookieStore.get(CSRF_COOKIE)?.value;
  const headerToken = request.headers.get(CSRF_HEADER);
  if (!cookieToken || !headerToken || !secureEquals(cookieToken, headerToken)) {
    return NextResponse.json(
      {
        code: "CSRF_TOKEN_INVALID",
        message: "Missing or invalid CSRF token.",
      },
      { status: 403 }
    );
  }

  return undefined;
}

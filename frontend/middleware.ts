import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { isAuthenticatedRoute } from "@/lib/route-access";

export function middleware(request: NextRequest) {
  if (isAuthenticatedRoute(request.nextUrl.pathname) && !request.cookies.has("wuxia_access_token")) {
    const login = new URL("/login", request.url);
    login.searchParams.set("next", request.nextUrl.pathname);
    return NextResponse.redirect(login);
  }
  return NextResponse.next();
}

export const config = {
  matcher: [
    "/",
    "/archive/:path*",
    "/chronicles/:path*",
    "/decisions/:path*",
    "/diplomacy/:path*",
    "/historical-sites/:path*",
    "/sect/:path*",
    "/agents/:path*",
    "/relationships/:path*",
    "/story-chains/:path*",
    "/settings/:path*",
    "/gossip/:path*",
    "/notifications/:path*",
    "/operations/:path*",
  ],
};

import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  const isProtected = request.nextUrl.pathname.startsWith("/chronicles") || request.nextUrl.pathname.startsWith("/sect") || request.nextUrl.pathname.startsWith("/agents") || request.nextUrl.pathname.startsWith("/relationships") || request.nextUrl.pathname.startsWith("/story-chains") || request.nextUrl.pathname.startsWith("/settings") || request.nextUrl.pathname.startsWith("/decisions") || request.nextUrl.pathname.startsWith("/gossip") || request.nextUrl.pathname.startsWith("/notifications") || request.nextUrl.pathname.startsWith("/operations");
  if (isProtected && !request.cookies.has("wuxia_access_token")) {
    const login = new URL("/login", request.url);
    login.searchParams.set("next", request.nextUrl.pathname);
    return NextResponse.redirect(login);
  }
  return NextResponse.next();
}

export const config = { matcher: ["/chronicles/:path*", "/sect/:path*", "/agents/:path*", "/relationships/:path*", "/story-chains/:path*", "/settings/:path*", "/decisions/:path*", "/gossip/:path*", "/notifications/:path*", "/operations/:path*"] };

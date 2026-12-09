export const routeGuardMatrix = [
  { prefix: "/", paths: ["/"] },
  { prefix: "/archive", paths: ["/archive"] },
  { prefix: "/chronicles", paths: ["/chronicles"] },
  { prefix: "/decisions", paths: ["/decisions"] },
  { prefix: "/diplomacy", paths: ["/diplomacy"] },
  { prefix: "/historical-sites", paths: ["/historical-sites"] },
  { prefix: "/sect", paths: ["/sect", "/sect/evolution"] },
  { prefix: "/agents", paths: ["/agents", "/agents/route-guard-agent"] },
  { prefix: "/relationships", paths: ["/relationships"] },
  { prefix: "/story-chains", paths: ["/story-chains", "/story-chains/route-guard-event"] },
  { prefix: "/settings", paths: ["/settings"] },
  { prefix: "/gossip", paths: ["/gossip"] },
  { prefix: "/notifications", paths: ["/notifications"] },
  { prefix: "/operations", paths: ["/operations"] },
] as const;

export const guestAccessibleRouteMatrix = [
  { path: "/login", heading: "Enter your sect" },
  { path: "/register", heading: "Begin your chronicle" },
  { path: "/forgot-password", heading: "Password recovery unavailable" },
  { path: "/session-expired", heading: "The gate closed" },
] as const;

export function isAuthenticatedRoute(pathname: string): boolean {
  return routeGuardMatrix.some(({ prefix }) =>
    prefix === "/" ? pathname === "/" : pathname === prefix || pathname.startsWith(`${prefix}/`),
  );
}
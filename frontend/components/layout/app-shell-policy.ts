import { canReveal, evaluateMilestones, getSectDay } from "@/lib/early-game";
import type { Event, RelationshipHistoryEntry, Sect } from "@/lib/types";

export interface LockedRouteRule {
  route: string;
  isUnlocked: boolean;
  requirement: string;
}

export function getAppShellPolicy({
  pathname,
  sect,
  events,
  relationships,
}: {
  pathname: string;
  sect?: Sect;
  events: Event[];
  relationships: RelationshipHistoryEntry[];
}) {
  const sectDay = getSectDay(sect);
  const milestoneState = evaluateMilestones({ sect, events, relationships });
  const momentumPercentage =
    sect && sect.momentum_cap > 0
      ? Math.round((sect.momentum_current / sect.momentum_cap) * 100)
      : 0;

  const lockedRouteRules: LockedRouteRule[] = [
    {
      route: "/archive",
      isUnlocked: milestoneState.hasAnnalsUnlocked,
      requirement: "First seasonal snapshot or 10 days of chronicles",
    },
    {
      route: "/decisions",
      isUnlocked: milestoneState.hasDecisionsUnlocked,
      requirement: "Completion of Founding Chapter 6 or explicit daily decision event",
    },
    {
      route: "/diplomacy",
      isUnlocked: milestoneState.hasRealmUnlocked,
      requirement: "Sealing the Founding Charter and achieving Provincial Renown",
    },
    {
      route: "/gossip",
      isUnlocked: milestoneState.hasFirstRelationship,
      requirement: "First interpersonal bond or discord event between cultivators",
    },
    {
      route: "/operations",
      isUnlocked: milestoneState.isFoundingComplete,
      requirement: "Sealing the Founding Charter",
    },
    {
      route: "/sect",
      isUnlocked: milestoneState.isFoundingComplete,
      requirement: "Completion of the 6 Founding Chapters",
    },
    {
      route: "/historical-sites",
      isUnlocked: milestoneState.isFoundingComplete,
      requirement: "Completion of the Founding Chapters",
    },
    {
      route: "/story-chains",
      isUnlocked: milestoneState.isFoundingComplete || /^\/story-chains\/[^/]+$/.test(pathname),
      requirement: "Completion of the Founding Era or active story thread",
    },
  ];

  const currentLockedRule = lockedRouteRules.find(
    (rule) => !rule.isUnlocked && (pathname === rule.route || pathname.startsWith(`${rule.route}/`)),
  );

  return {
    milestoneState,
    momentumPercentage,
    currentLockedRule,
    showRealmSection: milestoneState.hasAnnalsUnlocked || canReveal(sectDay, 10),
  };
}

export function isAppShellRouteActive(pathname: string, href: string): boolean {
  if (href === "/") {
    return pathname === "/";
  }
  if (href === "/sect" && (pathname === "/sect/evolution" || pathname.startsWith("/sect/evolution/"))) {
    return false;
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}
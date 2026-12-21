import { expect, test } from "@playwright/test";
import { getCoreNavigationItems, getMobileNavigationItems } from "../../components/layout/app-shell-navigation";
import { getAppShellPolicy, isAppShellRouteActive } from "../../components/layout/app-shell-policy";
import { evaluateMilestones } from "../../lib/early-game";
import type { Event, Sect } from "../../lib/types";

test("Sprint 33 navigation selects the specific route without matching unrelated prefixes", () => {
  expect(isAppShellRouteActive("/sect/evolution", "/sect")).toBe(false);
  expect(isAppShellRouteActive("/sect/evolution/details", "/sect/evolution")).toBe(true);
  expect(isAppShellRouteActive("/sect", "/sect")).toBe(true);
  expect(isAppShellRouteActive("/agents/agent-1", "/agents")).toBe(true);
  expect(isAppShellRouteActive("/agents-extra", "/agents")).toBe(false);
  expect(isAppShellRouteActive("/story-chains/event-1", "/story-chains")).toBe(true);
});

test("Sprint 30 durable founding count survives missing recent history across destinations", () => {
  const sect: Sect = {
    id: "sect-1", name: "Cloud Peak", tier: "mortal", sect_age: 3,
    momentum_current: 70, momentum_cap: 100, founding_responses_completed: 6,
  };
  for (const pathname of ["/decisions", "/sect", "/sect/evolution", "/historical-sites", "/archive", "/story-chains"]) {
    const policy = getAppShellPolicy({ pathname, sect, events: [], relationships: [] });
    expect(policy.milestoneState.isFoundingComplete).toBe(true);
    expect(policy.currentLockedRule, pathname).toBeUndefined();
  }
  expect(evaluateMilestones({ sect }).completedFoundingCount).toBe(6);
});

test("Sprint 30 authoritative zero overrides recent-history estimates and Momentum is not prestige", () => {
  const sect: Sect = {
    id: "sect-1", name: "Cloud Peak", tier: "mortal", sect_age: 1,
    momentum_current: 70, momentum_cap: 100, founding_responses_completed: 0, prestige: 0,
  };
  const events: Event[] = Array.from({ length: 6 }, (_, index) => ({
    id: `event-${index}`, sect_id: sect.id, event_type: "training", severity: 0,
    occurred_at: "2026-09-01T00:00:00Z", context: { system: "founding_era", resolution_mode: "immediate" },
    participants: [],
  }));
  const legacySect = { ...sect, momentum_lifetime_total: 1000 };
  const milestones = evaluateMilestones({ sect: legacySect, events });
  expect(milestones.completedFoundingCount).toBe(0);
  expect(milestones.isFoundingComplete).toBe(false);
  expect(milestones.hasRealmUnlocked).toBe(false);
  expect(evaluateMilestones({ sect: { ...sect, founding_responses_completed: undefined }, events }).isFoundingComplete).toBe(true);
});

test("early-game policy keeps gated routes and navigation restricted", () => {
  const policy = getAppShellPolicy({
    pathname: "/decisions",
    events: [],
    relationships: [],
  });

  expect(policy.currentLockedRule?.requirement).toBe("Completion of Founding Chapter 6 or explicit daily decision event");
  expect(policy.showRealmSection).toBe(false);
  expect(getCoreNavigationItems(policy.milestoneState, 0).map((item) => item.href)).toEqual([
    "/",
    "/agents",
  ]);
  expect(getMobileNavigationItems(policy.milestoneState).map((item) => item.href)).toEqual([
    "/",
    "/agents",
  ]);
});

test("completed-founding navigation retains full links and unread badge", () => {
  const policy = getAppShellPolicy({
    pathname: "/",
    events: [],
    relationships: [],
  });
  const completedState = {
    ...policy.milestoneState,
    isFoundingComplete: true,
    hasAnnalsUnlocked: true,
    hasDecisionsUnlocked: true,
  };

  const desktopItems = getCoreNavigationItems(completedState, 2);
  const mobileItems = getMobileNavigationItems(completedState);

  expect(desktopItems.map((item) => item.href)).toContain("/chronicles");
  expect(desktopItems.find((item) => item.href === "/notifications")?.badge).toBe(2);
  expect(mobileItems.map((item) => item.href)).toEqual(["/", "/chronicles", "/decisions", "/agents"]);
  expect(isAppShellRouteActive("/", "/")).toBe(true);
  expect(isAppShellRouteActive("/agents/agent-1", "/agents")).toBe(true);
  expect(isAppShellRouteActive("/agents", "/")).toBe(false);
});

test("Sprint 31 mobile Decisions follows explicit eligibility before founding completion", () => {
  const policy = getAppShellPolicy({
    pathname: "/decisions",
    events: [{ id: "decision-1", sect_id: "sect-1", event_type: "decision", severity: 0,
      occurred_at: "2026-12-30T00:00:00Z", context: {}, participants: [] }],
    relationships: [],
  });
  expect(policy.milestoneState.isFoundingComplete).toBe(false);
  expect(policy.currentLockedRule).toBeUndefined();
  expect(getMobileNavigationItems(policy.milestoneState).map((item) => item.href)).toContain("/decisions");
});
import { expect, test } from "@playwright/test";
import { getCoreNavigationItems, getMobileNavigationItems } from "../../components/layout/app-shell-navigation";
import { getAppShellPolicy, isAppShellRouteActive } from "../../components/layout/app-shell-policy";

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
  expect(mobileItems.map((item) => item.href)).toContain("/archive");
  expect(isAppShellRouteActive("/", "/")).toBe(true);
  expect(isAppShellRouteActive("/agents/agent-1", "/agents")).toBe(true);
  expect(isAppShellRouteActive("/agents", "/")).toBe(false);
});
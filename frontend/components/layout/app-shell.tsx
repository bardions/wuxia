"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bell,
  BookOpen,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  Compass,
  EyeOff,
  Handshake,
  History,
  Home,
  Lock,
  MessageSquare,
  Mountain,
  ScrollText,
  Settings,
  ShieldAlert,
  Sparkles,
  Sun,
  Swords,
  Users,
} from "lucide-react";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { useEvents, useNotificationSummary, useNotifications, usePlayer, useRelationshipHistory } from "@/lib/hooks";
import { canReveal, evaluateMilestones, getSectDay } from "@/lib/early-game";

const historyLayerEnabled = process.env.NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED === "true";

function useIsOffline() {
  const [isOffline, setIsOffline] = useState(false);

  React.useEffect(() => {
    if (typeof window === "undefined") return;
    setIsOffline(!window.navigator.onLine);

    const handleOnline = () => setIsOffline(false);
    const handleOffline = () => setIsOffline(true);

    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  return isOffline;
}

interface AppShellProps {
  children: React.ReactNode;
  headerTitle?: string;
  headerSubtitle?: string;
  action?: React.ReactNode;
}

interface NavItemConfig {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: number | string;
  highlight?: boolean;
}

export function AppShell({
  children,
  headerTitle,
  headerSubtitle,
  action,
}: AppShellProps) {
  const pathname = usePathname();
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const sectDay = getSectDay(sect);
  const notifications = useNotifications();
  const notificationSummary = useNotificationSummary();
  const events = useEvents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);

  const milestoneState = evaluateMilestones({
    sect,
    events: events.data || [],
    relationships: relationships.data || [],
  });

  const unreadCount =
    notificationSummary.data?.unread_count ??
    notifications.data?.filter((n) => n.unread).length ??
    0;

  const momentumPercentage =
    sect && sect.momentum_cap > 0
      ? Math.round((sect.momentum_current / sect.momentum_cap) * 100)
      : 0;

  const isFoundingComplete = milestoneState.isFoundingComplete;
  const isRealmUnlocked = milestoneState.hasRealmUnlocked;
  const [fogExpanded, setFogExpanded] = useState(false);

  const fullCoreNavItems: NavItemConfig[] = [
    { href: "/", label: "Today", icon: Home },
    { href: "/chronicles", label: "Chronicles", icon: BookOpen },
    { href: "/decisions", label: "Decisions", icon: Swords, highlight: true },
    { href: "/sect", label: "Sect & Traditions", icon: Mountain },
    { href: "/sect/evolution", label: "Mastery Evolution", icon: Sparkles },
    { href: "/agents", label: "Disciples & Elders", icon: Users },
    ...(historyLayerEnabled ? [{ href: "/historical-sites", label: "Historical Sites", icon: Compass }] : []),
    { href: "/story-chains", label: "Story Threads", icon: Compass },
    { href: "/gossip", label: "Social & Gossip", icon: MessageSquare },
    {
      href: "/notifications",
      label: "Notifications",
      icon: Bell,
      badge: unreadCount > 0 ? unreadCount : undefined,
    },
  ];

  const coreNavItems: NavItemConfig[] = isFoundingComplete
    ? fullCoreNavItems
    : [
        { href: "/", label: "Today", icon: Home },
        { href: "/agents", label: "People", icon: Users },
        ...(milestoneState.hasAnnalsUnlocked ? [{ href: "/archive", label: "Annals", icon: History }] : []),
        ...(milestoneState.hasDecisionsUnlocked ? [{ href: "/decisions", label: "Decisions", icon: Swords, highlight: true }] : []),
      ];

  const realmNavItems: NavItemConfig[] = [
    { href: "/diplomacy", label: "Diplomacy & Treaties", icon: Handshake },
    { href: "/archive", label: "Realm Archive", icon: History },
  ];

  const mobileBottomNavItems = isFoundingComplete
    ? [
        { href: "/", label: "Today", icon: Home },
        { href: "/chronicles", label: "Chronicle", icon: BookOpen },
        { href: "/sect", label: "Sect", icon: Mountain },
        { href: "/agents", label: "People", icon: Users },
        ...(historyLayerEnabled ? [{ href: "/historical-sites", label: "Sites", icon: Compass }] : []),
        ...(milestoneState.hasAnnalsUnlocked ? [{ href: "/archive", label: "Annals", icon: History }] : []),
      ]
    : [
        { href: "/", label: "Today", icon: Home },
        { href: "/agents", label: "People", icon: Users },
        ...(milestoneState.hasAnnalsUnlocked ? [{ href: "/archive", label: "Annals", icon: History }] : []),
      ];

  const isRouteActive = (href: string) => {
    if (href === "/") {
      return pathname === "/";
    }
    return pathname.startsWith(href);
  };

  const lockedRouteRules: { route: string; isUnlocked: boolean; requirement: string }[] = [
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
    (rule) => !rule.isUnlocked && (pathname === rule.route || pathname.startsWith(`${rule.route}/`))
  );

  const visibleContent = currentLockedRule ? (
    <section className="mx-auto max-w-xl border-l-2 border-[var(--border-subtle)] py-8 pl-5 sm:pl-7 space-y-5">
      <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Milestone Gated</p>
      <h1 className="mt-1 font-serif text-2xl font-bold">That chapter has not arrived.</h1>
      <p className="text-sm leading-6 text-[var(--text-secondary)]">
        The sect is still learning the names and voices beneath its first roof. Stay with Today and People for now.
      </p>

      <div className="rounded-xl border border-[var(--border-strong)] bg-[var(--surface-raised)] p-4 space-y-2 text-xs">
        <p className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--cinnabar)]">
          Required Milestone
        </p>
        <p className="font-semibold text-[var(--text-primary)]">{currentLockedRule.requirement}</p>
        <p className="text-[var(--text-muted)] pt-1">
          <span className="text-[var(--gold)] font-medium">Next Action:</span> {milestoneState.currentActionLabel}
        </p>
      </div>

      <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4 space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--gold)] font-bold">
            Founding Progress Rail
          </span>
          <span className="text-[10px] font-mono text-[var(--jade)] font-semibold">
            {milestoneState.isFoundingComplete
              ? "Founding Complete"
              : `Chapter ${milestoneState.foundingChapter} of 6`}
          </span>
        </div>
        <ul className="space-y-1.5 text-xs text-[var(--text-secondary)]">
          {milestoneState.milestoneSummaries.map((m, idx) => (
            <li key={idx} className="flex items-center gap-2">
              <span
                className={`grid h-4 w-4 place-items-center rounded-full text-[9px] font-bold ${
                  m.completed
                    ? "bg-[var(--jade)] text-white"
                    : "border border-[var(--border-strong)] text-[var(--text-muted)]"
                }`}
              >
                {m.completed ? "✓" : idx + 1}
              </span>
              <span className={m.completed ? "text-[var(--text-primary)]" : "text-[var(--text-muted)]"}>
                {m.label}
              </span>
            </li>
          ))}
        </ul>
      </div>

      <div>
        <Link href="/" className="inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-[var(--jade)] hover:underline">
          <span>Return to Today</span>
          <ChevronRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </section>
  ) : children;

  const isOffline = useIsOffline();

  return (
    <div className="min-h-screen bg-[var(--background)] text-[var(--text-primary)]">
      {/* Offline Mode Banner */}
      {isOffline && (
        <div
          role="status"
          aria-live="polite"
          className="sticky top-0 z-50 flex items-center justify-center gap-2 border-b border-[var(--gold)] bg-[linear-gradient(90deg,rgba(28,24,18,0.98),rgba(36,28,16,0.98))] px-4 py-1.5 text-center text-xs text-[var(--gold)] backdrop-blur-md"
        >
          <Sparkles className="h-3.5 w-3.5 animate-pulse" />
          <span className="font-serif italic font-medium">
            Reading from Ancestral Memory — You are offline. Cached chronicles and dossiers remain available for reflection.
          </span>
        </div>
      )}

      {/* Desktop Sidebar (lg and up) */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-[var(--border-subtle)] bg-[var(--surface)] lg:flex">
        {/* Brand Header */}
        <div className="flex h-20 items-center gap-3 border-b border-[var(--border-subtle)] px-6">
          <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface-selected)] text-[var(--gold)] shadow-sm">
            <Mountain className="h-5 w-5" />
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate font-serif text-sm font-medium text-[var(--text-primary)]">
              Chronicles
            </p>
            <p className="truncate text-[10px] uppercase tracking-[0.2em] text-[var(--gold)]">
              {sect?.name || "Living Sect"}
            </p>
          </div>
        </div>

        {/* Founding Era Progress Rail or Momentum Meter */}
        {milestoneState.isFoundingComplete ? (
          <div className="border-b border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
            <div className="flex items-center justify-between text-xs">
              <span className="font-mono text-[11px] uppercase tracking-wider text-[var(--text-muted)]">Momentum</span>
              <span className="font-mono font-semibold text-[var(--jade)]">{momentumPercentage}%</span>
            </div>
            <div className="mt-2 meter-track h-1.5 w-full">
              <div className="meter-fill" style={{ width: `${Math.min(100, Math.max(0, momentumPercentage))}%` }} />
            </div>
          </div>
        ) : (
          <div className="border-b border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4 space-y-2.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-mono text-[10px] uppercase tracking-wider text-[var(--gold)] font-bold">
                Founding Progress
              </span>
              <span className="rounded bg-[rgba(118,170,152,0.15)] px-1.5 py-0.5 text-[9px] font-mono font-bold text-[var(--jade)]">
                Ch. {milestoneState.foundingChapter}/6
              </span>
            </div>
            <div className="meter-track h-1.5 w-full">
              <div
                className="meter-fill"
                style={{ width: `${Math.round((milestoneState.completedFoundingCount / 6) * 100)}%` }}
              />
            </div>
            <p className="text-[10px] text-[var(--text-muted)] leading-tight">
              <span className="text-[var(--jade)] font-semibold">Next Unlock:</span> {milestoneState.nextUnlockLabel}
            </p>
          </div>
        )}

        {/* Nav Links */}
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {coreNavItems.map((item) => {
            const active = isRouteActive(item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href as never}
                aria-current={active ? "page" : undefined}
                className={`group flex items-center justify-between rounded-md px-3 py-2 text-xs font-medium transition-colors ${
                  active
                    ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] shadow-inner"
                    : "text-[var(--text-secondary)] hover:bg-[var(--surface-selected)] hover:text-[var(--text-primary)]"
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon
                    className={`h-4 w-4 shrink-0 transition-colors ${
                      active
                        ? "text-[var(--jade)]"
                        : "text-[var(--text-muted)] group-hover:text-[var(--text-primary)]"
                    }`}
                  />
                  <span>{item.label}</span>
                </div>
                {item.badge !== undefined && (
                  <span className="grid h-5 min-w-5 place-items-center rounded-full bg-[var(--cinnabar)] px-1.5 font-mono text-[10px] font-bold text-white">
                    {item.badge}
                  </span>
                )}
              </Link>
            );
          })}

          {/* Later-era systems stay absent until their story has earned a place in the world. */}
          {(milestoneState.hasAnnalsUnlocked || canReveal(sectDay, 10)) && (
            <div className="pt-3">
              <div className="border-t border-[var(--border-subtle)] pt-3 pb-1 px-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)] flex items-center gap-1.5">
                    <Compass className="h-3 w-3" />
                    <span>Provincial Realm</span>
                  </span>
                  {!isRealmUnlocked && (
                    <button
                      type="button"
                      onClick={() => setFogExpanded(!fogExpanded)}
                      className="flex items-center gap-1 rounded bg-[rgba(217,160,91,0.1)] px-1.5 py-0.5 text-[9px] font-mono font-medium text-[var(--gold)] hover:bg-[rgba(217,160,91,0.2)]"
                    >
                      <span>Fog of War</span>
                      {fogExpanded ? <ChevronDown className="h-2.5 w-2.5" /> : <ChevronRight className="h-2.5 w-2.5" />}
                    </button>
                  )}
                </div>
                {!isRealmUnlocked && !fogExpanded && (
                  <p className="text-[10px] text-[var(--text-muted)] mt-1">
                    Unlocks as renown spreads (&gt;100 Prestige or Chapter 6)
                  </p>
                )}
              </div>

              {(isRealmUnlocked || fogExpanded) && (
                <div className="space-y-1 mt-1">
                  {realmNavItems.map((item) => {
                    const active = isRouteActive(item.href);
                    const Icon = item.icon;
                    return (
                      <Link
                        key={item.href}
                        href={item.href as never}
                        className={`group flex items-center justify-between rounded-md px-3 py-2 text-xs font-medium transition-colors ${
                          active
                            ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] shadow-inner"
                            : "text-[var(--text-secondary)] hover:bg-[var(--surface-selected)] hover:text-[var(--text-primary)]"
                        }`}
                      >
                        <div className="flex items-center gap-3">
                          <Icon
                            className={`h-4 w-4 shrink-0 transition-colors ${
                              active
                                ? "text-[var(--gold)]"
                                : "text-[var(--text-muted)] group-hover:text-[var(--text-primary)]"
                            }`}
                          />
                          <span>{item.label}</span>
                        </div>
                        {!isRealmUnlocked && (
                          <span className="rounded bg-[var(--surface-raised)] px-1.5 py-0.5 text-[9px] font-mono text-[var(--text-muted)]">
                            Mist
                          </span>
                        )}
                      </Link>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </nav>

        {/* Sidebar Footer */}
        <div className="border-t border-[var(--border-subtle)] p-3 space-y-1">
          <Link
            href={"/settings" as never}
            className={`flex items-center gap-3 rounded-md px-3 py-2 text-xs font-medium transition-colors ${
              pathname === "/settings"
                ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)]"
                : "text-[var(--text-muted)] hover:bg-[var(--surface-selected)] hover:text-[var(--text-primary)]"
            }`}
          >
            <Settings className="h-4 w-4" />
            <span>Settings</span>
          </Link>
          {milestoneState.isFoundingComplete && (
            <Link
              href={"/operations" as never}
              className={`flex items-center gap-3 rounded-md px-3 py-2 text-xs font-medium transition-colors ${
                pathname === "/operations"
                  ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)]"
                  : "text-[var(--text-muted)] hover:bg-[var(--surface-selected)] hover:text-[var(--text-primary)]"
              }`}
            >
              <ShieldAlert className="h-4 w-4" />
              <span>Operations Gate</span>
            </Link>
          )}
        </div>
      </aside>

      {/* Main Column Wrapper */}
      <div className="flex flex-1 flex-col lg:pl-64">
        {/* Sticky Top Header */}
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-[var(--border-subtle)] bg-[var(--header-bg)] px-4 backdrop-blur-md sm:px-6 lg:px-8">
          <div className="flex items-center gap-3 min-w-0">
            <Link
              href={"/" as never}
              className="grid h-9 w-9 shrink-0 place-items-center rounded-full border border-[var(--gold)] text-[var(--gold)] lg:hidden active:scale-95 transition-transform"
              aria-label="Home"
            >
              <Mountain className="h-4 w-4" />
            </Link>
            <div className="min-w-0">
              <p className="truncate font-serif text-base font-semibold text-[var(--text-primary)] sm:text-lg">
                {headerTitle || sect?.name || "Chronicles of the Unknown"}
              </p>
              {headerSubtitle && (
                <p className="truncate text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
                  {headerSubtitle}
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Momentum Indicator Pill (Mobile & Desktop) */}
            {milestoneState.isFoundingComplete ? (
              <Link
                href={"/decisions" as never}
                className="flex items-center gap-2 rounded-full border border-[rgba(118,170,152,0.3)] bg-[rgba(118,170,152,0.08)] px-3 py-1.5 text-xs text-[var(--jade)] transition-colors hover:border-[var(--jade)] hover:bg-[rgba(118,170,152,0.15)]"
                title="Daily Sect Momentum"
              >
                <span className="font-mono font-medium">{momentumPercentage}%</span>
                <span className="hidden sm:inline text-[10px] uppercase tracking-wider opacity-80">
                  Momentum
                </span>
              </Link>
            ) : (
              <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2.5 py-1 text-[10px] font-mono text-[var(--gold)]">
                Chapter {milestoneState.foundingChapter}/6
              </span>
            )}

            {/* Notification Bell */}
            <Link
              href={"/notifications" as never}
              className="relative grid h-10 w-10 place-items-center rounded-full text-[var(--text-secondary)] transition-colors hover:bg-[var(--surface-selected)] hover:text-[var(--text-primary)]"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute top-2 right-2 flex h-2.5 w-2.5">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[var(--cinnabar)] opacity-75" />
                  <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-[var(--cinnabar)]" />
                </span>
              )}
            </Link>

            {/* Light / Dark Mode Toggle */}
            <ThemeToggle />

            {/* Custom Screen Action */}
            {action}
          </div>
        </header>

        {/* Content Area */}
        <main className="flex-1 px-4 py-6 pb-28 sm:px-6 sm:py-8 lg:px-8 lg:pb-12">
          <div className="mx-auto max-w-5xl">{visibleContent}</div>
        </main>
      </div>

      {/* Mobile Bottom Navigation Bar (below lg) */}
      <nav
        aria-label="Mobile Navigation"
        className="fixed inset-x-0 bottom-0 z-40 flex h-16 items-center justify-around border-t border-[var(--border-subtle)] bg-[rgba(20,26,28,0.96)] px-2 backdrop-blur-lg lg:hidden"
        style={{ paddingBottom: "env(safe-area-inset-bottom, 0px)" }}
      >
        {mobileBottomNavItems.map((item) => {
          const active = isRouteActive(item.href);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href as never}
              aria-current={active ? "page" : undefined}
              className={`flex flex-col items-center justify-center gap-1 px-3 py-1.5 text-[10px] font-medium transition-colors active:scale-95 ${
                active
                  ? "text-[var(--jade)]"
                  : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              }`}
            >
              <div className="relative">
                <Icon className={`h-5 w-5 ${active ? "text-[var(--jade)]" : ""}`} />
                {item.href === "/sect" && unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 h-2 w-2 rounded-full bg-[var(--cinnabar)]" />
                )}
              </div>
              <span className="truncate">{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

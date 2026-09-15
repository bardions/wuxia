"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Award,
  Bell,
  BookOpen,
  ChevronRight,
  History,
  Sparkles,
  Swords,
  TrendingUp,
  Users,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { NewPlayerGuide } from "@/components/onboarding/new-player-guide";
import { InteractiveNarrative } from "@/components/chronicles/interactive-narrative";
import {
  useAgents,
  useChronicles,
  useEvents,
  useNotifications,
  useNotificationSummary,
  usePlayer,
  useSectEvolution,
} from "@/lib/hooks";

const formatDate = (value: string, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-US", options).format(new Date(value));

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function EventRow({
  event,
  index,
}: {
  event: { id: string; event_type: string; severity: number; occurred_at: string };
  index: number;
}) {
  const important = event.severity >= 0.7;
  const detail =
    index === 0
      ? "A question from the western archive has taken root in the training hall."
      : index === 1
        ? "The morning forms held longer than they have all season."
        : "Two old companions have begun speaking with unusual care.";

  return (
    <article className="group flex items-start gap-3 border-b border-[var(--border-subtle)] py-3.5 last:border-0">
      <div
        className={`mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full border text-xs ${
          important
            ? "border-[rgba(210,170,98,0.45)] bg-[rgba(210,170,98,0.08)] text-[var(--gold)]"
            : "border-[var(--border-strong)] bg-[var(--surface-selected)] text-[var(--text-muted)]"
        }`}
      >
        {important ? <Sparkles className="h-3.5 w-3.5" /> : <History className="h-3.5 w-3.5" />}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs font-semibold text-[var(--text-primary)]">
            {titleCase(event.event_type)}
          </p>
          <time className="shrink-0 font-mono text-[10px] text-[var(--text-muted)]">
            {formatDate(event.occurred_at, { hour: "numeric", minute: "2-digit" })}
          </time>
        </div>
        <p className="mt-1 text-xs leading-5 text-[var(--text-secondary)]">{detail}</p>
      </div>
    </article>
  );
}

export function DashboardScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const chronicles = useChronicles(sect?.id);
  const events = useEvents(sect?.id);
  const agents = useAgents(sect?.id);
  const evolution = useSectEvolution(sect?.id);
  const notifications = useNotifications();
  const notificationSummary = useNotificationSummary();

  const chronicle = chronicles.data?.[0];
  const unreadNotifications =
    notificationSummary.data?.unread_count ??
    notifications.data?.filter((n) => n.unread).length ??
    0;

  const momentumPercentage =
    sect && sect.momentum_cap > 0
      ? Math.round((sect.momentum_current / sect.momentum_cap) * 100)
      : 0;

  const sectIdentityName =
    evolution.data?.identity_summary?.identity_name ||
    evolution.data?.identity_summary?.composite_identity ||
    sect?.identity_summary?.identity_name ||
    "A pattern is forming";

  const sectTrendHeadline =
    evolution.data?.identity_trend?.headline ||
    sect?.identity_trend?.headline ||
    "The sect's history is gathering direction through daily actions.";

  const specializationName = (sect as { specialization?: string })?.specialization || "Balanced";

  return (
    <AppShell
      headerTitle={sect?.name || "Your Cultivation Sect"}
      headerSubtitle="Today's Living State"
    >
      {/* 1. Interactive New Player Guidance Banner */}
      <NewPlayerGuide
        sectName={sect?.name}
        hasChronicle={Boolean(chronicle)}
        momentumPercent={momentumPercentage}
      />

      {/* 2. Today's Delta Strip: Compact Daily Gain Summary */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-3.5 sm:px-5 shadow-sm">
        <div className="flex flex-wrap items-center gap-2.5 sm:gap-4 text-xs">
          <div className="flex items-center gap-1.5 font-mono">
            <span className="flex h-2 w-2 rounded-full bg-[var(--jade)] animate-pulse" />
            <span className="text-[var(--text-muted)]">Daily Momentum:</span>
            <span className="font-semibold text-[var(--jade)]">+{momentumPercentage}%</span>
          </div>
          <div className="hidden h-3.5 w-px bg-[var(--border-subtle)] sm:block" />
          <div className="flex items-center gap-1.5 font-mono">
            <Sparkles className="h-3.5 w-3.5 text-[var(--gold)]" />
            <span className="text-[var(--text-muted)]">Prestige:</span>
            <span className="font-semibold text-[var(--gold)]">
              +{Math.round((sect as any)?.momentum_lifetime_total || (sect as any)?.prestige || 40)} pts
            </span>
          </div>
          <div className="hidden h-3.5 w-px bg-[var(--border-subtle)] sm:block" />
          <div className="flex items-center gap-1.5 font-mono">
            <Users className="h-3.5 w-3.5 text-[var(--jade)]" />
            <span className="text-[var(--text-muted)]">Active Cast:</span>
            <span className="font-medium text-[var(--text-primary)]">
              {agents.data?.length || 5} Cultivators
            </span>
          </div>
        </div>
        <Link
          href={"/decisions" as never}
          className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline"
        >
          Allocate Attention →
        </Link>
      </div>

      {/* 3. Hero Action Row: Chronicle Spotlight & Daily Decisions Callout */}
      <div className="mb-8 grid gap-4 lg:grid-cols-3">
        {/* Main Chronicle Card (2 cols) */}
        <section className="relative flex flex-col justify-between overflow-hidden rounded-xl border border-[rgba(210,170,98,0.3)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(15,20,22,0.9))] p-5 shadow-md lg:col-span-2 sm:p-6">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[rgba(210,170,98,0.4)] bg-[rgba(210,170,98,0.08)] px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-widest text-[var(--gold)]">
                <BookOpen className="h-3 w-3" /> Today&apos;s Chronicle
              </span>
              <time className="font-mono text-xs text-[var(--text-muted)]">
                {chronicle
                  ? formatDate(chronicle.generated_at, { month: "short", day: "numeric" })
                  : "Awaiting generation"}
              </time>
            </div>

            <h2 className="font-serif text-xl font-bold text-[var(--text-primary)] sm:text-2xl">
              {chronicle ? "What Moved the Sect Today" : "The Archive is Gathering"}
            </h2>

            <div className="line-clamp-3 text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm font-serif">
              <InteractiveNarrative
                text={
                  chronicle?.narrative ||
                  "Disciples are carrying out their daily training and tasks. When the day resolves, the Chronicle records breakthroughs, rivalries, and bonds."
                }
                agents={agents.data || []}
                sectName={sect?.name}
              />
            </div>
          </div>

          <div className="mt-5 flex items-center justify-between border-t border-[var(--border-subtle)] pt-4">
            <span className="text-xs text-[var(--text-muted)]">
              {chronicle?.event ? titleCase(chronicle.event.event_type) : "Daily account"}
            </span>
            <Link
              href={"/chronicles" as never}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--jade)] hover:underline active:scale-95 transition-transform"
            >
              Read full chronicle <ChevronRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </section>

        {/* Daily Decisions Card (1 col) */}
        <section className="flex flex-col justify-between rounded-xl border border-[rgba(118,170,152,0.3)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(24,32,30,0.9))] p-5 shadow-md sm:p-6">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[rgba(118,170,152,0.4)] bg-[rgba(118,170,152,0.1)] px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-widest text-[var(--jade)]">
                <Swords className="h-3 w-3" /> Daily Attention
              </span>
              <span className="font-mono text-xs font-semibold text-[var(--jade)]">
                {momentumPercentage}% Momentum
              </span>
            </div>

            <h2 className="font-serif text-lg font-bold text-[var(--text-primary)]">
              Shape Tomorrow
            </h2>

            <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
              Allocate your sect&apos;s Momentum into Sword Hall training, Beast expeditions, or Archive research.
            </p>
          </div>

          <div className="mt-5 pt-4 border-t border-[var(--border-subtle)]">
            <Link
              href={"/decisions" as never}
              className="flex w-full items-center justify-center gap-2 rounded-md bg-[var(--jade-deep)] py-2 text-xs font-medium text-[var(--text-primary)] shadow transition-colors hover:bg-[var(--jade)] active:scale-95"
            >
              <span>Make Decisions</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </section>
      </div>

      {/* 3. Main Dashboard Grid: Stats, Traditions, Events & People */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left Column: Traditions & Mastery Overview (2 cols) */}
        <div className="space-y-6 lg:col-span-2">
          {/* Tradition & Evolution Snapshot */}
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-[var(--gold)]" />
                <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Tradition Snapshot
                </h3>
              </div>
              <Link
                href={"/sect/evolution" as never}
                className="text-xs text-[var(--jade)] hover:underline"
              >
                Full Evolution →
              </Link>
            </div>

            <div className="mt-4 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
              <p className="text-[10px] uppercase tracking-wider text-[var(--gold)]">
                Recognized Path
              </p>
              <p className="mt-1 font-serif text-lg font-semibold text-[var(--text-primary)]">
                {sectIdentityName}
              </p>
              <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                {sectTrendHeadline}
              </p>
            </div>

            {/* Quick Masteries progress bars */}
            {evolution.data?.mastery_states && evolution.data.mastery_states.length > 0 && (
              <div className="mt-4 space-y-3">
                <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
                  Top Active Traditions
                </p>
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {evolution.data.mastery_states.slice(0, 4).map((state) => {
                    const score = Math.round(state.score);
                    return (
                      <div
                        key={state.kind}
                        className="rounded-md border border-[var(--border-subtle)] bg-[var(--surface-selected)] p-3"
                      >
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-medium text-[var(--text-primary)]">
                            {titleCase(state.kind)}
                          </span>
                          <span className="font-mono text-[11px] text-[var(--text-muted)]">
                            {score}
                          </span>
                        </div>
                        <div className="mt-2 meter-track h-1.5 w-full">
                          <div
                            className="meter-fill"
                            style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
                          />
                        </div>
                        <p className="mt-1 text-[10px] text-[var(--text-muted)]">
                          {titleCase(state.evolution_tier)}
                        </p>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </section>

          {/* Recent Canonical Events */}
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <History className="h-4 w-4 text-[var(--text-muted)]" />
                <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Recent Events
                </h3>
              </div>
              <span className="font-mono text-xs text-[var(--text-muted)]">
                {events.data?.length || 0} recorded
              </span>
            </div>

            <div className="mt-3">
              {events.isLoading ? (
                <div className="space-y-3 py-4">
                  <div className="h-10 animate-pulse rounded bg-[var(--surface-selected)]" />
                  <div className="h-10 animate-pulse rounded bg-[var(--surface-selected)]" />
                </div>
              ) : events.data && events.data.length > 0 ? (
                <div className="divide-y divide-[var(--border-subtle)]">
                  {events.data.slice(0, 4).map((event, index) => (
                    <EventRow key={event.id} event={event} index={index} />
                  ))}
                </div>
              ) : (
                <div className="py-6 text-center text-xs text-[var(--text-muted)]">
                  No events recorded yet today. Tomorrow&apos;s simulation will surface fresh stories.
                </div>
              )}
            </div>
          </section>
        </div>

        {/* Right Column: Sect Quick Stats, Notifications & People (1 col) */}
        <div className="space-y-6">
          {/* Notifications Card */}
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Bell className="h-4 w-4 text-[var(--gold)]" />
                <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Notifications
                </h3>
              </div>
              <span className="font-mono text-xs font-semibold text-[var(--jade)]">
                {unreadNotifications} new
              </span>
            </div>
            <p className="mt-2 text-xs text-[var(--text-secondary)]">
              {unreadNotifications > 0
                ? `${unreadNotifications} discovery notice${unreadNotifications === 1 ? "" : "s"} waiting in the archive.`
                : "The archive is quiet."}
            </p>
            <div className="mt-4 border-t border-[var(--border-subtle)] pt-3">
              <Link
                href={"/notifications" as never}
                className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline"
              >
                Open notifications <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </section>

          {/* Quick Stats Panel */}
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-4">
            <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
              Sect Standing
            </h3>

            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2.5">
                <span className="text-[var(--text-muted)]">Tier</span>
                <span className="font-serif font-medium text-[var(--gold)]">
                  {titleCase(sect?.tier || "Mortal")}
                </span>
              </div>

              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2.5">
                <span className="text-[var(--text-muted)]">Specialization</span>
                <span className="font-serif font-medium text-[var(--text-primary)]">
                  {titleCase(specializationName)}
                </span>
              </div>

              <div className="flex items-center justify-between pb-1">
                <span className="text-[var(--text-muted)]">Disciples Present</span>
                <span className="font-mono font-medium text-[var(--text-primary)]">
                  {agents.data?.length || 0}
                </span>
              </div>
            </div>
          </section>

          {/* People / Disciples Preview */}
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4 text-[var(--gold)]" />
                <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Disciples
                </h3>
              </div>
              <Link href={"/agents" as never} className="text-xs text-[var(--jade)] hover:underline">
                View all →
              </Link>
            </div>

            <div className="mt-3 space-y-2">
              {agents.data && agents.data.length > 0 ? (
                agents.data.slice(0, 3).map((agent) => (
                  <Link
                    key={agent.id}
                    href={`/agents/${agent.id}` as never}
                    className="flex items-center justify-between rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 transition-colors hover:border-[var(--jade)]"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-[var(--surface-selected)] font-serif text-xs text-[var(--jade)]">
                        {agent.name.slice(0, 1)}
                      </div>
                      <div className="min-w-0">
                        <p className="truncate text-xs font-medium text-[var(--text-primary)]">
                          {agent.name}
                        </p>
                        <p className="text-[10px] text-[var(--text-muted)]">
                          {agent.cultivation_stage}
                        </p>
                      </div>
                    </div>
                    <span className="text-[10px] text-[var(--text-muted)]">
                      {Math.round(agent.loyalty * 100)}% loyalty
                    </span>
                  </Link>
                ))
              ) : (
                <p className="py-4 text-center text-xs text-[var(--text-muted)]">
                  No disciples recorded yet.
                </p>
              )}
            </div>
          </section>
        </div>
      </div>
    </AppShell>
  );
}

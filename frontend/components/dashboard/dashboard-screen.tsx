"use client";

import Link from "next/link";
import {
  ArrowRight,
  Award,
  Bell,
  BookOpen,
  ChevronRight,
  Clock,
  Compass,
  Crown,
  Flame,
  History,
  Mountain,
  Scroll,
  Shield,
  Sparkles,
  Swords,
  TrendingUp,
  UserCheck,
  Users,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { CultureVoiceNote, PendingSectActions, TodayContainer } from "@/components/dashboard/today-container";
import { FoundingRecapPanel } from "@/components/dashboard/founding-recap-panel";
import { StoryIssuePanel } from "@/components/dashboard/story-issue-panel";
import { NewPlayerGuide } from "@/components/onboarding/new-player-guide";
import { InteractiveNarrative } from "@/components/chronicles/interactive-narrative";
import { ChronicleSection } from "@/components/chronicles/chronicle-section";
import { StoryStatus } from "@/components/chronicles/story-status";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { estimateReadingTime } from "@/lib/reading-time";
import {
  useAgents,
  useChronicles,
  useEvents,
  useNotifications,
  useNotificationSummary,
  usePlayer,
  useRelationshipHistory,
  useSectEvolution,
  useStoryIssue,
} from "@/lib/hooks";
import type { Agent } from "@/lib/types";
import { evaluateMilestones } from "@/lib/early-game";
import { deriveKeyRole, getFoundingRecapViewModel, titleCase } from "@/components/dashboard/today-view-model";
import { useOnlineStatus } from "@/lib/use-online-status";

const storyIssuesEnabled = process.env.NEXT_PUBLIC_STORY_ISSUES_ENABLED === "true";

const formatDate = (value: string, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-US", options).format(new Date(value));

function getReputationTier(prestige?: number | null): { title: string; subtitle: string; stars: number } {
  if (prestige == null) return { title: "Standing unavailable", subtitle: "No authoritative prestige value is recorded.", stars: 0 };
  if (prestige > 500) {
    return { title: "Legendary Immortal Sanctuary", subtitle: "Derived from recorded prestige", stars: 5 };
  }
  if (prestige > 250) {
    return { title: "Renowned Regional Sect", subtitle: "Derived from recorded prestige", stars: 4 };
  }
  if (prestige > 100) {
    return { title: "Established Provincial Power", subtitle: "Derived from recorded prestige", stars: 3 };
  }
  if (prestige > 30) {
    return { title: "Emerging Local Sect", subtitle: "Derived from recorded prestige", stars: 2 };
  }
  return { title: "Unknown Grotto", subtitle: "Derived from recorded prestige", stars: 1 };
}

export function DashboardScreen() {
  const isOnline = useOnlineStatus();
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const chronicles = useChronicles(sect?.id);
  const events = useEvents(sect?.id);
  const agents = useAgents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);
  const notifications = useNotifications();
  const notificationSummary = useNotificationSummary();
  const milestones = evaluateMilestones({ sect, events: events.data, relationships: relationships.data });
  const evolution = useSectEvolution(milestones.isFoundingComplete ? sect?.id : undefined);

  const foundingRecap = getFoundingRecapViewModel({
    agents: agents.data || [],
    events: events.data || [],
    relationships: relationships.data || [],
  });
  const { latestCanonicalEvent } = foundingRecap;
  const completedFoundingActions = milestones.completedFoundingCount;
  const storyIssue = useStoryIssue(
    !storyIssuesEnabled || !milestones.isFoundingComplete ? undefined : sect?.id,
  );
  if (!milestones.isFoundingComplete) {
    return <TodayContainer sect={sect} milestoneState={milestones} agents={agents.data || []} chronicle={chronicles.data?.[0]} chronicleHasData={chronicles.data !== undefined} events={events.data || []} arrivalLetterCompletedAt={player.data?.arrival_letter_completed_at} chronicleLoading={chronicles.isPending && !chronicles.data} chronicleError={chronicles.isError} onRetryChronicle={() => void chronicles.refetch()} />;
  }
  const chronicle = chronicles.data?.[0];
  const chronicleRecordedAt = chronicle?.generated_at || latestCanonicalEvent?.occurred_at;
  const allAgents = agents.data || [];
  const unreadCount =
    notificationSummary.data?.unread_count ??
    notifications.data?.filter((notification) => notification.unread).length ??
    0;
  const reputation = getReputationTier(sect?.prestige);
  const momentumPercentage = sect && sect.momentum_cap > 0
    ? Math.round((sect.momentum_current / sect.momentum_cap) * 100)
    : 0;
  const sectIdentityName =
    evolution.data?.identity_summary?.identity_name ||
    evolution.data?.identity_summary?.composite_identity ||
    sect?.identity_summary?.identity_name;
  const masterAgent = allAgents.find((agent) => deriveKeyRole(agent).isMaster) || allAgents[0];
  const elderAgents = allAgents.filter((agent) => deriveKeyRole(agent).isElder && agent.id !== masterAgent?.id);
  const keyDisciples = allAgents.filter((agent) => !deriveKeyRole(agent).isElder).slice(0, 3);

  return (
    <AppShell headerTitle={sect?.name || "The Living Sect"} headerSubtitle="Morning Dispatch">
      <NewPlayerGuide sectName={sect?.name} hasChronicle={Boolean(chronicle)} momentumPercent={momentumPercentage} milestoneState={milestones} />
      <CultureVoiceNote sectId={sect?.id} />
      <PendingSectActions sectId={sect?.id} />
      {completedFoundingActions >= 6 && (
        <FoundingRecapPanel
          recap={{ ...foundingRecap, completedFoundingActions }}
          agentsLoading={agents.isPending}
          agentsError={agents.isError}
          agentsHasData={agents.data !== undefined}
          onRetryAgents={() => void agents.refetch()}
          relationshipsLoading={relationships.isPending}
          relationshipsError={relationships.isError}
          relationshipsHasData={relationships.data !== undefined}
          onRetryRelationships={() => void relationships.refetch()}
          isOnline={isOnline}
        />
      )}

      {storyIssuesEnabled && <StoryIssuePanel
        sectId={sect?.id}
        issue={storyIssue.data}
        agents={allAgents}
        isPending={storyIssue.isPending}
        isError={storyIssue.isError}
        isOnline={isOnline}
        onRetry={() => void storyIssue.refetch()}
      />}

      {unreadCount > 0 && (
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--gold)] bg-[rgba(217,160,91,0.1)] p-4 text-xs">
          <div className="flex items-center gap-2">
            <Bell className="h-4 w-4 text-[var(--gold)]" />
            <span className="font-semibold text-[var(--text-primary)]">
              {unreadCount} new {unreadCount === 1 ? "dispatch" : "dispatches"} requiring your witness
            </span>
          </div>
          <Link
            href="/notifications"
            className="inline-flex min-h-11 items-center gap-1 font-semibold text-[var(--gold)] hover:underline"
          >
            <span>Open notifications</span>
            <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}

      {/* 2. TOP HERO: THE MORNING CHRONICLE DISPATCH */}
      <section data-testid="today-chronicle" className="mb-8 overflow-hidden border-y border-[var(--border-strong)] bg-[var(--surface)] px-5 py-7 sm:px-8 sm:py-10 shadow-sm">
        <div className="flex flex-col gap-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 border-b border-[var(--gold)] px-1 pb-1 text-[10px] font-mono font-bold uppercase tracking-[0.2em] text-[var(--gold)]">
                <BookOpen className="h-3.5 w-3.5" />
                <span>Today&apos;s Chronicle Record</span>
              </span>
              <span className="text-xs font-mono text-[var(--text-muted)]">
                {chronicleRecordedAt
                  ? formatDate(chronicleRecordedAt, { month: "long", day: "numeric", year: "numeric" })
                  : "No recorded date"}
              </span>
              <span className="hidden sm:inline-flex rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2 py-0.5 text-[10px] font-mono text-[var(--gold)]">
                {estimateReadingTime(chronicle?.narrative)}
              </span>
            </div>

            <div className="flex items-center gap-2">
              <Link
                href="/chronicles"
                className="inline-flex min-h-11 items-center gap-1.5 border-b border-[var(--border-strong)] px-1 text-xs font-semibold text-[var(--text-secondary)] hover:border-[var(--gold)] hover:text-[var(--gold)] transition-all"
              >
                <Scroll className="h-3.5 w-3.5" />
                <span>Open Reading Room</span>
                <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>

          {/* Chronicle Story Narrative */}
          <div className="space-y-4">
            {chronicles.isPending && !chronicles.data && <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading Chronicle record…" : "Chronicle records may be unavailable offline unless already cached."} />}
            {chronicles.isError && <AsyncStateNotice kind={chronicles.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={chronicles.data !== undefined ? "Chronicle refresh failed; cached results are unchanged." : isOnline ? "Chronicle prose could not be loaded." : "Chronicle prose is not available offline."} onRetry={isOnline ? () => void chronicles.refetch() : undefined} retryLabel="Retry Chronicle" />}
            <h1 className="font-serif text-3xl font-bold leading-tight sm:text-4xl lg:text-5xl text-[var(--text-primary)]">
              {chronicle ? "What Moved the Sect in the Living Mountains" : chronicles.isPending && !chronicles.data ? "Loading Chronicle record" : chronicles.isError && !chronicles.data ? "Chronicle unavailable" : "No Chronicle prose recorded"}
            </h1>

            <div className="border-y border-[var(--border-subtle)] py-5 text-sm sm:text-base leading-relaxed text-[var(--text-primary)] font-serif">
              <InteractiveNarrative
                text={chronicle?.narrative || (chronicles.isPending && !chronicles.data
                  ? "Loading Chronicle prose…"
                  : chronicles.isError && !chronicles.data
                    ? "Chronicle prose could not be loaded."
                    : events.data?.length
                      ? "Events are recorded, but no Chronicle prose is available for this entry."
                      : "No Chronicle prose is recorded yet.")}
                agents={allAgents}
                sectName={sect?.name}
                className="leading-relaxed"
              />
            </div>

            {(() => {
              const latestEvent = latestCanonicalEvent;
              const eventCtx = (latestEvent?.context || {}) as Record<string, unknown>;
              const futureHook = typeof eventCtx.future_hook === "string" ? eventCtx.future_hook : undefined;
              const nextQuestion = typeof eventCtx.next_question === "string" ? eventCtx.next_question : undefined;
              const pressure = futureHook || nextQuestion;
              if (!pressure) return null;
              return (
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-xl border border-[var(--gold)] bg-[rgba(217,160,91,0.08)] p-4 text-xs">
                  <div className="space-y-1">
                    <span className="font-mono text-[10px] uppercase tracking-wider text-[var(--gold)] font-bold">
                      Recorded follow-up
                    </span>
                    <p className="text-[var(--text-primary)] font-serif italic">
                      &ldquo;{pressure}&rdquo;
                    </p>
                  </div>
                </div>
              );
            })()}
          </div>

          {/* Quick Delta Human Pulse Footer */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border-subtle)] pt-4 text-xs font-mono">
            <div className="flex flex-wrap items-center gap-4 text-[var(--text-secondary)]">
              <span className="flex items-center gap-1.5">
                <Users className="h-3.5 w-3.5 text-[var(--jade)]" />
                <span>{allAgents.length} Cultivators Recorded</span>
              </span>
              <span className="flex items-center gap-1.5">
                <Crown className="h-3.5 w-3.5 text-[var(--gold)]" />
                <span>Social Standing: <strong className="text-[var(--text-primary)]">{reputation.title}</strong></span>
              </span>
            </div>

            <Link
              href="/story-chains"
              className="text-[var(--jade)] hover:underline font-semibold flex items-center gap-1"
            >
              <span>Inspect Underlying Story Threads</span>
              <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>
      </section>

      {/* 3. MAIN 2-COLUMN HUB: CURRENT OPPORTUNITIES (LEFT) vs KEY PEOPLE (RIGHT) */}
      <div className="grid gap-8 lg:grid-cols-[1fr_360px]">
        {/* LEFT: THE SECT MANDATE & OPPORTUNITIES */}
        <div className="space-y-6">
          {/* Section Heading */}
          <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
            <div className="flex items-center gap-2">
              <Swords className="h-4 w-4 text-[var(--gold)]" />
              <h2 className="font-serif text-lg font-bold uppercase tracking-wider text-[var(--text-primary)]">
                The Sect Mandate &amp; Opportunities
              </h2>
            </div>
            <span className="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              Choose one direction
            </span>
          </div>

          {evolution.data && (
            <section className="flex flex-col gap-3 border-l-2 border-[var(--jade)] bg-[var(--surface)] px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <p className="flex items-center gap-1.5 text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--jade)]">
                  <Sparkles className="h-3.5 w-3.5" />
                  {sectIdentityName ? "Pattern in the record" : "Not yet formed"}
                </p>
                <p className="mt-1 font-serif text-sm font-semibold text-[var(--text-primary)]">
                  {sectIdentityName || "No tradition has formed yet."}
                </p>
                <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                  {evolution.data.identity_trend?.headline || "The sect&apos;s shared history is still taking shape."}
                </p>
              </div>
              <Link href="/sect/evolution" className="inline-flex min-h-10 shrink-0 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline">
                <span>Read the history</span>
                <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </section>
          )}

          {process.env.NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED === "true" && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="flex flex-col justify-between rounded-xl border-2 border-[var(--jade)] bg-[rgba(118,170,152,0.08)] p-5 transition-all hover:border-[var(--jade)] shadow-sm">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--cinnabar)]">Field Records</span>
                    <div className="flex items-center gap-1.5">
                      <span className="inline-flex items-center gap-1 rounded-full border border-[rgba(194,59,34,0.3)] bg-[rgba(194,59,34,0.08)] px-2 py-0.5 text-[9px] font-mono text-[var(--cinnabar)]"><Clock className="h-2.5 w-2.5" />Sect expeditions</span>
                      <Compass className="h-4 w-4 text-[var(--cinnabar)]" />
                    </div>
                  </div>
                  <h4 className="font-serif text-base font-bold text-[var(--text-primary)]">Historical Sites</h4>
                  <p className="text-xs leading-relaxed text-[var(--text-secondary)]">Review recorded sites and send a selected disciple roster to expedition-ready ruins. Complete a sect expedition from Decisions to survey new ground.</p>
                </div>
                <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
                  <span className="text-[10px] font-mono text-[var(--text-muted)]">Owner-visible records</span>
                  <Link href="/historical-sites" className="inline-flex min-h-10 items-center gap-1.5 rounded-lg bg-[var(--jade)] px-3 py-2 text-xs font-bold text-white shadow-sm transition-colors hover:bg-[#5f8f80]"><span>Review sites</span><ChevronRight className="h-3 w-3" /></Link>
                </div>
              </div>
              <div className="hidden flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-all hover:border-[var(--border-strong)] shadow-sm sm:flex">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--gold)]">Martial Guidance</span>
                    <div className="flex items-center gap-1.5">
                      <span className="inline-flex items-center gap-1 rounded-full border border-[rgba(217,160,91,0.3)] bg-[rgba(217,160,91,0.08)] px-2 py-0.5 text-[9px] font-mono text-[var(--gold)]"><Clock className="h-2.5 w-2.5" />Next Dawn Return</span>
                      <Swords className="h-4 w-4 text-[var(--gold)]" />
                    </div>
                  </div>
                  <h4 className="font-serif text-base font-bold text-[var(--text-primary)]">Inner Hall Forms</h4>
                  <p className="text-xs leading-relaxed text-[var(--text-secondary)]">Direct the disciples toward intensive blade sparring or contemplative scripture research to shape emerging masteries.</p>
                </div>
                <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
                  <span className="text-[10px] font-mono text-[var(--text-muted)]">Expected: Tomorrow 06:00</span>
                  <Link href="/decisions" className="inline-flex min-h-10 items-center gap-1.5 text-xs font-semibold text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:underline"><span>Inspect this option</span><ChevronRight className="h-3 w-3" /></Link>
                </div>
              </div>
            </div>
          )}

          {/* Bottom Section: Living Continuity & Sect Memory */}
          <div className="hidden rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 space-y-4 shadow-sm sm:block">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-3">
              <div>
                <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
                  Living Continuity
                </span>
                <h3 className="font-serif text-lg font-bold text-[var(--text-primary)]">
                  {reputation.title}
                </h3>
                <p className="text-xs text-[var(--text-muted)]">{reputation.subtitle}</p>
              </div>

              <div className="flex items-center gap-1 text-[var(--gold)]">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Sparkles
                    key={i}
                    className={`h-4 w-4 ${i < reputation.stars ? "text-[var(--gold)] fill-[var(--gold)]" : "text-[var(--border-strong)]"}`}
                  />
                ))}
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 text-xs">
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3">
                <span className="text-[10px] font-mono uppercase text-[var(--text-muted)] block">Living Identity</span>
                <p className="font-serif font-bold text-sm text-[var(--text-primary)] mt-1">{sectIdentityName || "No tradition has formed yet."}</p>
                <p className="text-[11px] text-[var(--text-secondary)] mt-0.5 leading-snug">
                  The manner of the sect as it is remembered and repeated in the living world.
                </p>
              </div>

              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 flex flex-col justify-between">
                <div>
                  <span className="text-[10px] font-mono uppercase text-[var(--text-muted)] block">Historical Context</span>
                  <p className="font-mono text-sm font-bold text-[var(--jade)] mt-1">Tier: {titleCase(sect?.tier || "Mortal")}</p>
                </div>
                <Link
                  href="/sect/evolution"
                  className="text-[11px] text-[var(--gold)] hover:underline font-semibold mt-2 inline-block"
                >
                  Review remembered traditions →
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* RIGHT: KEY FIGURES REQUIRING GUIDANCE */}
        <aside className="space-y-6">
          <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-4 shadow-sm">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4 text-[var(--gold)]" />
                <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Key Figures of the Hall
                </h3>
              </div>
              <Link href="/agents" className="text-xs text-[var(--jade)] hover:underline">
                All ({allAgents.length})
              </Link>
            </div>

            {/* Master & Elders */}
            {masterAgent && (
              <Link
                href={`/agents/${masterAgent.id}`}
                className="ink-surface group flex items-start gap-3 rounded-xl border border-[rgba(217,160,91,0.4)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-3.5 transition-all hover:border-[var(--gold)] shadow-sm"
              >
                <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] font-serif font-bold text-sm text-[var(--gold)]">
                  {masterAgent.name.slice(0, 1)}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between">
                    <p className="font-serif text-sm font-bold text-[var(--text-primary)] group-hover:text-[var(--gold)] truncate">
                      {masterAgent.name}
                    </p>
                    <span className="rounded bg-[rgba(217,160,91,0.2)] px-1.5 py-0.2 text-[9px] font-mono font-bold uppercase text-[var(--gold)]">
                      Patriarch
                    </span>
                  </div>
                  <p className="text-[11px] font-mono text-[var(--jade)] mt-0.5">
                    {masterAgent.cultivation_stage}
                  </p>
                  <p className="text-[11px] text-[var(--text-muted)] truncate mt-1">
                    Loyalty {Math.round(masterAgent.loyalty * 100)}% • Qi {Math.round(masterAgent.qi_affinity * 100)}%
                  </p>
                </div>
              </Link>
            )}

            {/* Disciples in Need of Guidance */}
            <div className="space-y-2.5 pt-2">
              <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)] block">
                Disciples &amp; Aspirants
              </span>
              {keyDisciples.map((disciple) => (
                <Link
                  key={disciple.id}
                  href={`/agents/${disciple.id}`}
                  className="group flex items-center justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 transition-all hover:border-[var(--jade)]"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className="grid h-8 w-8 shrink-0 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] font-serif text-xs font-semibold text-[var(--text-primary)]">
                      {disciple.name.slice(0, 1)}
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-[var(--text-primary)] group-hover:text-[var(--jade)]">
                        {disciple.name}
                      </p>
                      <p className="text-[10px] font-mono text-[var(--text-muted)] truncate">
                        {disciple.cultivation_stage}
                      </p>
                    </div>
                  </div>
                  <ChevronRight className="h-3.5 w-3.5 text-[var(--text-muted)] group-hover:text-[var(--jade)] transition-transform group-hover:translate-x-0.5 shrink-0" />
                </Link>
              ))}
            </div>

            <div className="pt-2 border-t border-[var(--border-subtle)] text-center">
              <Link
                href="/agents"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--gold)] hover:underline"
              >
                <span>Inspect Lineage Map</span>
                <ChevronRight className="h-3 w-3" />
              </Link>
            </div>
          </div>
        </aside>
      </div>
    </AppShell>
  );
}

"use client";

import Link from "next/link";
import {
  BookOpen,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  Users,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { useAgents, useEvents, usePlayer, useRelationshipHistory } from "@/lib/hooks";
import type { Agent, Event } from "@/lib/types";
import { AgentMemories } from "@/components/agents/agent-memories";
import { CharacterDevelopmentPanel } from "@/components/agents/character-development-panel";
import { AgentEventTimeline, AgentRelationships } from "@/components/agents/agent-history";
import { getAgentProfileViewModel, type ProfileRecentMomentViewModel } from "@/components/agents/people-view-model";
import { deriveAgentVignette } from "@/lib/agent-identity";
import { useOnlineStatus } from "@/lib/use-online-status";
import { EventSourceLink } from "@/components/events/consequence-timeline";
import { formatSimulationDate } from "@/lib/event-chronology";

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

const formatDate = (value: string) =>
  new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(
    new Date(value)
  );

function SectionHeading({ eyebrow, title, icon: Icon }: { eyebrow: string; title: string; icon?: any }) {
  return (
    <div className="mb-4 flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
      <div>
        <p className="text-[10px] font-mono uppercase tracking-widest text-[var(--gold)]">{eyebrow}</p>
        <h2 className="mt-0.5 font-serif text-lg font-bold text-[var(--text-primary)] flex items-center gap-2">
          {Icon && <Icon className="h-4 w-4 text-[var(--gold)]" />}
          <span>{title}</span>
        </h2>
      </div>
    </div>
  );
}

function RecentEventContextPanel({ events }: { events: Event[] }) {
  const latest = events[0];
  const consequence = latest?.context?.consequence;
  const question = latest?.context?.next_question;
  const scene = latest?.context?.scene;
  const whatChanged = typeof latest?.context?.what_changed === "string" ? latest.context.what_changed : undefined;
  const actorReaction = typeof latest?.context?.actor_reaction === "string" ? latest.context.actor_reaction : undefined;
  const witnessReaction = typeof latest?.context?.witness_reaction === "string" ? latest.context.witness_reaction : undefined;
  const socialPressure = typeof latest?.context?.social_pressure === "string" ? latest.context.social_pressure : undefined;
  const futureHook = typeof latest?.context?.future_hook === "string" ? latest.context.future_hook : undefined;
  return (
    <section className="border-t border-[var(--border-subtle)] pt-7">
      <SectionHeading eyebrow="From the event record" title="Recorded Context" icon={BookOpen} />
      {latest ? (
        <div className="space-y-4 border-l-2 border-[var(--gold)] pl-4">
          {typeof scene === "string" && <p className="font-serif text-sm leading-6 text-[var(--text-primary)]">{scene}</p>}
          {typeof whatChanged === "string" && <p className="text-sm leading-6 text-[var(--text-secondary)]">{whatChanged}</p>}
          {typeof consequence === "string" && <p className="text-sm leading-6 text-[var(--text-secondary)]">{consequence}</p>}
          {typeof actorReaction === "string" && (
            <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
              <span className="font-semibold text-[var(--jade)]">Actor reaction:</span> {actorReaction}
            </p>
          )}
          {typeof witnessReaction === "string" && (
            <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
              <span className="font-semibold text-[var(--gold)]">Witness reaction:</span> {witnessReaction}
            </p>
          )}
          {typeof socialPressure === "string" && (
            <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
              <span className="font-semibold text-[var(--gold)]">Social pressure:</span> {socialPressure}
            </p>
          )}
          {typeof futureHook === "string" && (
            <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
              <span className="font-semibold text-[var(--jade)]">Unresolved future pressure:</span> {futureHook}
            </p>
          )}
          {typeof question === "string" && <p className="font-serif text-sm italic leading-6 text-[var(--gold)]">{question}</p>}
          <div className="pt-2">
            <Link
              href={`/story-chains/${latest.id}`}
              className="inline-flex min-h-11 items-center gap-1.5 text-xs font-semibold text-[var(--jade)] hover:underline"
            >
              <span>Open linked story record</span>
              <ChevronRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      ) : (
        <p className="text-xs text-[var(--text-secondary)] italic">No participant-linked event appears in this recent record.</p>
      )}
    </section>
  );
}

function CharacterVignetteCard({ agent }: { agent: Agent }) {
  const vignette = deriveAgentVignette(agent);
  const recordedDetails = [
    vignette.dilemma,
    vignette.fear,
    vignette.ambition,
    vignette.relationshipStake,
    vignette.behaviorCue,
    vignette.openingLine,
  ].some(Boolean);

  return (
    <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 shadow-sm space-y-5">
      <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
        <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">
          Character Dossier & Stakes
        </p>
        {vignette.title && <span className="text-[11px] font-medium text-[var(--jade)]">{vignette.title}</span>}
      </div>

      {!recordedDetails && (
        <p className="text-sm italic leading-6 text-[var(--text-secondary)]">
          No personal details are recorded in this profile yet.
        </p>
      )}

      {vignette.openingLine && (
        <blockquote className="rounded-xl border border-[var(--jade)] bg-[rgba(118,170,152,0.08)] p-4 font-serif text-sm italic leading-6 text-[var(--text-primary)]">
          &ldquo;{vignette.openingLine}&rdquo;
        </blockquote>
      )}

      {recordedDetails && (
        <div className="grid gap-4 sm:grid-cols-2">
          {vignette.dilemma && <IdentityDetail label="Personal Dilemma" tone="gold" value={vignette.dilemma} />}
          {vignette.fear && <IdentityDetail label="Fear & Pressure" tone="cinnabar" value={vignette.fear} />}
          {vignette.ambition && <IdentityDetail label="Ambition" tone="jade" value={vignette.ambition} />}
          {vignette.relationshipStake && <IdentityDetail label="Social Stake" tone="gold" value={vignette.relationshipStake} />}
        </div>
      )}

      {vignette.behaviorCue && (
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-4 py-2.5 text-xs text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--text-primary)]">Manner & Speech:</span> {vignette.behaviorCue}
        </div>
      )}
    </section>
  );
}

function IdentityDetail({ label, tone, value }: { label: string; tone: "gold" | "cinnabar" | "jade"; value: string }) {
  const toneClass = tone === "cinnabar" ? "text-[var(--cinnabar)]" : tone === "jade" ? "text-[var(--jade)]" : "text-[var(--gold)]";
  return (
    <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4 space-y-1">
      <p className={`text-[10px] font-mono uppercase tracking-wider ${toneClass}`}>{label}</p>
      <p className="text-xs leading-5 text-[var(--text-secondary)]">{value}</p>
    </div>
  );
}

function RecentMomentPanel({ summary }: { summary?: ProfileRecentMomentViewModel }) {
  if (!summary) {
    return (
      <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm">
        <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Recent Recorded Moment</p>
        <h2 className="mt-2 font-serif text-xl font-bold text-[var(--text-primary)]">No participant-linked event in this record</h2>
        <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
          This view uses the recent sect event feed and may not include a person&apos;s full history.
        </p>
      </section>
    );
  }

  return (
    <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm">
      <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Recent Recorded Moment</p>
      <h2 className="mt-2 font-serif text-xl font-bold text-[var(--text-primary)]">
        {titleCase(summary.event.event_type)}
      </h2>
      <p className="mt-1 text-xs text-[var(--text-muted)]">
        {formatSimulationDate(summary.event.simulation_date)} · {summary.participantRole ? titleCase(summary.participantRole) : "Participant role not recorded"}
      </p>
      <p className="mt-3 text-sm leading-7 text-[var(--text-secondary)]">
        {summary.headline || "No additional account is recorded for this event."}
      </p>
      {summary.whyItMatters && (
        <p className="mt-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--jade)]">Why it matters:</span> {summary.whyItMatters}
        </p>
      )}
      {summary.futureHook && (
        <p className="mt-3 border-l-2 border-[var(--jade)] pl-3 font-serif text-sm italic leading-6 text-[var(--gold)]">
          {summary.futureHook}
        </p>
      )}
      {summary.nextQuestion && (
        <p className="mt-3 border-l-2 border-[var(--jade)] pl-3 font-serif text-sm italic leading-6 text-[var(--gold)]">
          {summary.nextQuestion}
        </p>
      )}
      <div className="mt-3 border-t border-[var(--border-subtle)] pt-2">
        <EventSourceLink eventId={summary.event.id}>Open source event</EventSourceLink>
      </div>
    </section>
  );
}

export function AgentProfileScreen({ agentId }: { agentId: string }) {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const agentsQuery = useAgents(sect?.id);
  const eventsQuery = useEvents(sect?.id);
  const isOnline = useOnlineStatus();
  const relationshipsQuery = useRelationshipHistory(sect?.id);

  const profile = getAgentProfileViewModel(agentId, agentsQuery.data || [], eventsQuery.data || [], relationshipsQuery.data || []);
  const { agent, events, role } = profile;

  if (player.isPending && !player.data) {
    return (
      <AppShell headerTitle="Character Dossier" headerSubtitle="Person">
        <h1 className="sr-only">Character Dossier</h1>
        <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading the current sect…" : "The current sect is not available offline."} />
      </AppShell>
    );
  }

  if (player.isError && !player.data) {
    return (
      <AppShell headerTitle="Character Dossier" headerSubtitle="Person">
        <h1 className="sr-only">Character Dossier</h1>
        <AsyncStateNotice
          kind={isOnline ? "error" : "offline"}
          message={isOnline ? "The current sect could not be loaded." : "The current sect is not available offline."}
          onRetry={isOnline ? () => void player.refetch() : undefined}
        />
      </AppShell>
    );
  }

  if (!sect) {
    return (
      <AppShell headerTitle="Character Dossier" headerSubtitle="Person">
        {player.isError && player.data && (
          <AsyncStateNotice
            kind="stale"
            message="The current sect could not be refreshed. The available player record has no sect."
            onRetry={isOnline ? () => void player.refetch() : undefined}
          />
        )}
        <div className="py-16 text-center">
          <CircleHelp className="mx-auto h-8 w-8 text-[var(--gold)]" />
          <h1 className="mt-4 font-serif text-2xl">
            {player.isError && player.data ? "No Active Sect in Available Record" : "No Active Sect"}
          </h1>
          <p className="mt-2 text-xs text-[var(--text-secondary)]">
            {player.isError && player.data
              ? "The last available player record contains no sect; its current state could not be confirmed."
              : "A character roster is not available without an active sect."}
          </p>
        </div>
      </AppShell>
    );
  }

  if (agentsQuery.isPending && !agentsQuery.data) {
    return (
      <AppShell headerTitle="Character Dossier" headerSubtitle="Person">
        <h1 className="sr-only">Character Dossier</h1>
        <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading the sect roster…" : "The sect roster is not available offline."} />
      </AppShell>
    );
  }

  if (agentsQuery.isError && !agentsQuery.data) {
    return (
      <AppShell headerTitle="Character Dossier" headerSubtitle="Person">
        <h1 className="sr-only">Character Dossier</h1>
        <AsyncStateNotice
          kind={isOnline ? "error" : "offline"}
          message={isOnline ? "The sect roster could not be loaded." : "The sect roster is not available offline."}
          onRetry={isOnline ? () => void agentsQuery.refetch() : undefined}
        />
      </AppShell>
    );
  }

  if (!agent || !role) {
    return (
      <AppShell headerTitle="Character Dossier" headerSubtitle="Person">
        {player.isError && player.data && (
          <AsyncStateNotice kind="stale" message="The sect could not be refreshed. The available roster may be out of date." onRetry={isOnline ? () => void player.refetch() : undefined} />
        )}
        {agentsQuery.isError && agentsQuery.data && (
          <AsyncStateNotice kind="stale" message="The roster could not be refreshed. The available list may be out of date." onRetry={isOnline ? () => void agentsQuery.refetch() : undefined} />
        )}
        <div className="py-16 text-center">
          <CircleHelp className="mx-auto h-8 w-8 text-[var(--gold)]" />
          <h1 className="mt-4 font-serif text-2xl">Person Not In Available Roster</h1>
          <p className="mt-2 text-xs text-[var(--text-secondary)]">
            The requested person is not in the roster currently available to this profile.
          </p>
          <Link className="mt-5 inline-flex text-xs font-semibold text-[var(--jade)]" href="/agents">
            Return to Lineage Roster
          </Link>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell headerTitle={agent.name} headerSubtitle={`Dossier • ${agent.cultivation_stage}`}>
      {player.isError && player.data && (
        <AsyncStateNotice kind="stale" message="The sect could not be refreshed. The available profile is preserved." onRetry={isOnline ? () => void player.refetch() : undefined} />
      )}
      {agentsQuery.isError && agentsQuery.data && (
        <AsyncStateNotice kind="stale" message="The roster could not be refreshed. The available profile is preserved." onRetry={isOnline ? () => void agentsQuery.refetch() : undefined} />
      )}
      <Link
        href="/agents"
        className="mb-6 inline-flex min-h-11 items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Lineage Roster
      </Link>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_340px]">
        {/* Main Dossier Column */}
        <div className="space-y-8">
          {/* Hero Profile Banner */}
          <header className="ink-surface overflow-hidden rounded-2xl border-2 border-[rgba(217,160,91,0.3)] bg-[linear-gradient(135deg,rgba(26,22,18,0.95),rgba(18,22,24,0.95))] p-6 shadow-xl">
            <div className="flex flex-col gap-6 sm:flex-row sm:items-start sm:justify-between">
              <div className="flex items-start gap-4">
                <div
                  className={`grid h-16 w-16 shrink-0 place-items-center rounded-full border font-serif text-2xl font-bold shadow-md ${
                    role.isMaster
                      ? "border-[var(--gold)] bg-[rgba(217,160,91,0.15)] text-[var(--gold)]"
                      : "border-[var(--jade)] bg-[rgba(118,170,152,0.15)] text-[var(--jade)]"
                  }`}
                >
                  {agent.name.slice(0, 1)}
                </div>

                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
                      {agent.cultivation_stage}
                    </span>
                    <span className="rounded-full border border-[var(--border-strong)] px-2.5 py-0.5 text-[10px] font-mono uppercase tracking-wider text-[var(--text-secondary)]">
                      {role.label}
                    </span>
                  </div>

                  <h1 className="mt-2 font-serif text-2xl font-bold sm:text-3xl text-[var(--text-primary)]">
                    {agent.name}
                  </h1>
                  <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                    {role.isMaster
                      ? "Founding leader, as recorded in the cast."
                      : role.isElder
                      ? "Founding elder, as recorded in the cast."
                      : "Sect member, as recorded in the cast."}
                  </p>
                </div>
              </div>

            </div>
          </header>

          <CharacterVignetteCard agent={agent} />
          <CharacterDevelopmentPanel agentId={agent.id} />
          {eventsQuery.isPending && !eventsQuery.data && <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading recorded deeds…" : "Recorded deeds are not available offline."} />}
          {eventsQuery.isError && <AsyncStateNotice kind={eventsQuery.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={eventsQuery.data !== undefined ? "Event history could not be refreshed. Available recorded deeds are preserved below." : isOnline ? "Event history could not be loaded." : "Recorded deeds are not available offline."} onRetry={isOnline ? () => void eventsQuery.refetch() : undefined} />}
          {eventsQuery.data !== undefined && !eventsQuery.isPending && (
            <>
              <RecentMomentPanel summary={profile.recentMoment} />
              <RecentEventContextPanel events={events} />
              <AgentEventTimeline events={events} />
            </>
          )}
        </div>

        {/* Sidebar Dossier Panels: Temperament, Aspirations & Social Ties */}
        <aside className="space-y-6">
          <AgentMemories agentId={agentId} />

          {/* Social Relationships */}
          {relationshipsQuery.isPending && !relationshipsQuery.data ? (
            <section className="space-y-3">
              <SectionHeading eyebrow="Between Cultivators" title="Social Bonds" icon={Users} />
              <AsyncStateNotice
                kind={isOnline ? "loading" : "offline"}
                message={isOnline ? "Loading relationship record…" : "Relationship history is not available offline."}
              />
            </section>
          ) : relationshipsQuery.isError ? (
            <section className="space-y-3">
              <SectionHeading eyebrow="Between Cultivators" title="Social Bonds" icon={Users} />
              <AsyncStateNotice
                kind={relationshipsQuery.data !== undefined ? "stale" : isOnline ? "error" : "offline"}
                message={relationshipsQuery.data !== undefined
                  ? "Relationship history could not be refreshed. No conclusion can be drawn from this read failure."
                  : isOnline
                    ? "Relationship history could not be loaded."
                    : "Relationship history is not available offline."}
                onRetry={isOnline ? () => void relationshipsQuery.refetch() : undefined}
              />
              {relationshipsQuery.data?.length ? (
                <AgentRelationships agent={agent} agents={agentsQuery.data || []} relationships={profile.relationships} />
              ) : null}
            </section>
          ) : (
            <AgentRelationships
              agent={agent}
              agents={agentsQuery.data || []}
              relationships={profile.relationships}
            />
          )}
        </aside>
      </div>
    </AppShell>
  );
}


"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  Award,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  Compass,
  Crown,
  Flame,
  GitFork,
  Heart,
  History,
  Link2,
  Medal,
  Mountain,
  RefreshCw,
  Shield,
  Sparkles,
  Swords,
  Users,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { StoryStatus } from "@/components/chronicles/story-status";
import { useAgents, useEvents, usePlayer, useRelationshipHistory } from "@/lib/hooks";
import type { Agent, Event, RelationshipHistoryEntry } from "@/lib/types";
import { AgentMemories } from "@/components/agents/agent-memories";
import { RelationshipReason } from "@/components/events/consequence-timeline";
import { evaluateMilestones, getSectDay } from "@/lib/early-game";
import { dedupeRelationshipHistory, deriveAgentRole, deriveAgentVignette, deriveRelationshipMeaning } from "@/lib/agent-identity";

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

function EventTimeline({ events }: { events: Event[] }) {
  return (
    <section>
      <SectionHeading eyebrow="Recorded Deeds" title="Chronicle Timeline" icon={History} />
      <div className="relative ml-3 border-l border-[var(--border-strong)] pl-7 space-y-6">
        {events.length ? (
          events.map((event) => (
            <article className="relative" key={event.id}>
              <span className="absolute -left-[2.1rem] top-0 grid h-7 w-7 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--gold)] shadow-sm">
                {event.event_type === "discovery" ? (
                  <Sparkles className="h-3.5 w-3.5" />
                ) : event.event_type.includes("expedition") ? (
                  <Compass className="h-3.5 w-3.5 text-[var(--cinnabar)]" />
                ) : (
                  <Swords className="h-3.5 w-3.5 text-[var(--jade)]" />
                )}
              </span>
              <div className="flex items-center justify-between gap-2">
                <p className="font-mono text-[10px] text-[var(--text-muted)]">
                  {formatDate(event.occurred_at)}
                </p>
                <Link
                  href={`/story-chains/${event.id}`}
                  className="inline-flex min-h-11 items-center gap-1 text-[11px] font-semibold text-[var(--gold)] hover:underline"
                >
                  <span>Read story chain</span>
                  <ChevronRight className="h-3 w-3" />
                </Link>
              </div>
              <h3 className="mt-0.5 text-sm font-bold text-[var(--text-primary)]">
                {titleCase(event.event_type)}
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                {typeof event.context?.consequence === "string"
                  ? event.context.consequence
                  : typeof event.context?.story_hook === "string"
                  ? event.context.story_hook
                  : "No account of this deed has been written yet."}
              </p>
            </article>
          ))
        ) : (
          <p className="text-xs text-[var(--text-secondary)] italic">
            No event naming this person as a participant is available in this record.
          </p>
        )}
      </div>
    </section>
  );
}

function CurrentThreadPanel({ events }: { events: Event[] }) {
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
      <SectionHeading eyebrow="What is still unfolding" title="Current Thread" icon={BookOpen} />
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
              <span>Follow this story thread</span>
              <ChevronRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      ) : (
        <p className="text-xs text-[var(--text-secondary)] italic">This person&apos;s next turn has not yet entered the record.</p>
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
          No personal history has entered the record yet.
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

function RelationshipsPanel({
  agent,
  agents,
  relationships,
}: {
  agent: Agent;
  agents: Agent[];
  relationships: RelationshipHistoryEntry[];
}) {
  const related = dedupeRelationshipHistory(
    relationships.filter((item) => item.source_agent_id === agent.id || item.target_agent_id === agent.id),
    agent.id,
  );

  return (
    <section className="space-y-3">
      <SectionHeading eyebrow="Between Cultivators" title="Social Bonds" icon={Users} />
      {related.length ? (
        <div className="space-y-3">
          {related.map((item) => {
            const otherId =
              item.source_agent_id === agent.id ? item.target_agent_id : item.source_agent_id;
            const other = agents.find((candidate) => candidate.id === otherId);
            const eventId = item.relationship_event_id;
            const meaning = deriveRelationshipMeaning(item);
            return (
              <article
                className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4 space-y-2"
                key={item.id}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <Link
                      href={`/agents/${other?.id || otherId}`}
                      className="inline-flex min-h-11 items-center text-xs font-bold text-[var(--text-primary)] hover:text-[var(--jade)] transition-colors"
                    >
                      {other?.name || "Fellow Cultivator"}
                    </Link>
                    <div className="mt-1 flex flex-wrap items-center gap-2">
                      <StoryStatus
                        label={meaning.directionLabel}
                        tone={meaning.directionTone === "negative" ? "caution" : meaning.directionTone}
                      />
                      <span className="text-[11px] text-[var(--text-secondary)]">
                        {titleCase(item.old_type)} to {titleCase(item.new_type)}
                      </span>
                    </div>
                  </div>
                  {eventId && (
                    <Link
                      href={`/story-chains/${eventId}`}
                      className="inline-flex min-h-11 items-center gap-1 text-[10px] font-mono font-medium text-[var(--gold)] hover:underline"
                      title="View cause in story thread"
                    >
                      <span>View cause</span>
                      <ChevronRight className="h-3 w-3" />
                    </Link>
                  )}
                </div>

                <RelationshipReason change={item} />

                <p className="text-xs leading-relaxed text-[var(--text-secondary)] font-serif italic">
                  &ldquo;{meaning.meaningText}&rdquo;
                </p>

                <div className="flex items-center justify-end border-t border-[var(--border-subtle)] pt-2 text-[10px] font-mono text-[var(--text-muted)]">
                  <span>{formatDate(item.occurred_at)}</span>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <p className="text-xs text-[var(--text-secondary)] italic">
          No relationship change involving this person is recorded here. This history does not establish whether a bond exists.
        </p>
      )}
    </section>
  );
}

function MilestoneSummary({ agent, events }: { agent: Agent; events: Event[] }) {
  const latest = events[0];
  if (!latest) {
    return (
      <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm">
        <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Milestone Summary</p>
        <h2 className="mt-2 font-serif text-xl font-bold text-[var(--text-primary)]">No milestone is recorded yet</h2>
        <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
          {agent.name} has not yet entered a major turning point in the sect’s record.
        </p>
      </section>
    );
  }

  const headline =
    typeof latest.context?.what_changed === "string"
      ? latest.context.what_changed
      : typeof latest.context?.summary === "string"
        ? latest.context.summary
        : typeof latest.context?.consequence === "string"
          ? latest.context.consequence
          : typeof latest.context?.scene === "string"
            ? latest.context.scene
            : "No account of this milestone has been written yet.";

  return (
    <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm">
      <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Milestone Summary</p>
      <h2 className="mt-2 font-serif text-xl font-bold text-[var(--text-primary)]">
        {titleCase(latest.event_type)}
      </h2>
      <p className="mt-3 text-sm leading-7 text-[var(--text-secondary)]">{headline}</p>
      {typeof latest.context?.why_it_matters === "string" && (
        <p className="mt-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--jade)]">Why it matters:</span> {latest.context.why_it_matters}
        </p>
      )}
      {typeof latest.context?.future_hook === "string" && (
        <p className="mt-3 border-l-2 border-[var(--jade)] pl-3 font-serif text-sm italic leading-6 text-[var(--gold)]">
          {latest.context.future_hook}
        </p>
      )}
      {typeof latest.context?.next_question === "string" && (
        <p className="mt-3 border-l-2 border-[var(--jade)] pl-3 font-serif text-sm italic leading-6 text-[var(--gold)]">
          {latest.context.next_question}
        </p>
      )}
    </section>
  );
}

export function AgentProfileScreen({ agentId }: { agentId: string }) {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const agentsQuery = useAgents(sect?.id);
  const eventsQuery = useEvents(sect?.id);
  const relationshipsQuery = useRelationshipHistory(sect?.id);
  const sectDay = getSectDay(sect);

  const agent = agentsQuery.data?.find((candidate) => candidate.id === agentId);
  const events = (eventsQuery.data || []).filter((event) =>
    event.participants?.some((participant) => participant.agent_id === agentId)
  );

  const milestoneState = evaluateMilestones({
    sect,
    events: eventsQuery.data || [],
    relationships: relationshipsQuery.data || [],
  });

  if (!agent) {
    return (
      <AppShell headerTitle="Cultivator Dossier" headerSubtitle="Person">
        <div className="py-16 text-center">
          <CircleHelp className="mx-auto h-8 w-8 text-[var(--gold)]" />
          <h1 className="mt-4 font-serif text-2xl">Cultivator Not Found</h1>
          <p className="mt-2 text-xs text-[var(--text-secondary)]">
            The requested disciple is not part of the active sect roster.
          </p>
          <Link className="mt-5 inline-flex text-xs font-semibold text-[var(--jade)]" href="/agents">
            Return to Lineage Roster
          </Link>
        </div>
      </AppShell>
    );
  }

  const role = deriveAgentRole(agent);

  return (
    <AppShell headerTitle={agent.name} headerSubtitle={`Dossier • ${agent.cultivation_stage}`}>
      <Link
        href="/agents"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Lineage Roster
      </Link>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_340px]">
        {/* Main Dossier Column */}
        <div className="space-y-8">
          {/* Hero Profile Banner */}
          <header className="overflow-hidden rounded-2xl border-2 border-[rgba(217,160,91,0.3)] bg-[linear-gradient(135deg,rgba(26,22,18,0.95),rgba(18,22,24,0.95))] p-6 shadow-xl">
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
          {eventsQuery.isPending && !eventsQuery.data && (
            <p role="status" className="text-sm text-[var(--text-secondary)]">Loading recorded deeds…</p>
          )}
          {eventsQuery.isError && (
            <div role="alert" className="rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
              <p>Event history could not be refreshed. Available recorded deeds are preserved below.</p>
              <button type="button" onClick={() => void eventsQuery.refetch()} className="mt-2 inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">
                <RefreshCw className="h-4 w-4" /> Retry
              </button>
            </div>
          )}
          {(!eventsQuery.isError || events.length > 0) && !eventsQuery.isPending && (
            <>
              <MilestoneSummary agent={agent} events={events} />
              <EventTimeline events={events} />
              <CurrentThreadPanel events={events} />
            </>
          )}
        </div>

        {/* Sidebar Dossier Panels: Temperament, Aspirations & Social Ties */}
        <aside className="space-y-6">
          {/* Canonical continuity note */}
          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-3 shadow-sm">
            <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
              What the record knows
            </h3>
            <div className="space-y-2">
              {eventsQuery.isPending && !eventsQuery.data ? (
                <p role="status" className="text-xs text-[var(--text-secondary)]">Loading event context…</p>
              ) : eventsQuery.isError && !events.length ? (
                <p className="text-xs text-[var(--text-secondary)]">Event context is unavailable until the record can be read.</p>
              ) : events.length ? (
                <>
                  <div className="flex items-start gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-xs text-[var(--text-secondary)] font-serif">
                    <Sparkles className="h-3.5 w-3.5 text-[var(--gold)] shrink-0 mt-0.5" />
                    <span>
                      {typeof events[0].context?.scene === "string"
                        ? events[0].context.scene
                        : "This person is present in a current chronicle thread."}
                    </span>
                  </div>
                  {events[0].context?.next_question && (
                    <div className="flex items-start gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-xs text-[var(--text-secondary)] font-serif italic">
                      <BookOpen className="h-3.5 w-3.5 text-[var(--jade)] shrink-0 mt-0.5" />
                      <span>{String(events[0].context.next_question)}</span>
                    </div>
                  )}
                </>
              ) : (
                <div className="flex items-start gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-xs text-[var(--text-secondary)] font-serif">
                  <Sparkles className="h-3.5 w-3.5 text-[var(--gold)] shrink-0 mt-0.5" />
                  <span>There is not yet enough written history to name a private ambition or temperament.</span>
                </div>
              )}
            </div>
          </section>

          <AgentMemories agentId={agentId} />

          {/* Social Relationships */}
          {relationshipsQuery.isPending && !relationshipsQuery.data ? (
            <section className="space-y-3">
              <SectionHeading eyebrow="Between Cultivators" title="Social Bonds" icon={Users} />
              <p role="status" className="text-xs text-[var(--text-secondary)]">Loading relationship record…</p>
            </section>
          ) : relationshipsQuery.isError ? (
            <section className="space-y-3">
              <SectionHeading eyebrow="Between Cultivators" title="Social Bonds" icon={Users} />
              <div role="alert" className="text-xs text-[var(--text-secondary)]">
                <p>Relationship history could not be refreshed. No conclusion can be drawn from this read failure.</p>
                <button type="button" onClick={() => void relationshipsQuery.refetch()} className="mt-2 inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">
                  <RefreshCw className="h-4 w-4" /> Retry
                </button>
              </div>
              {relationshipsQuery.data?.length ? (
                <RelationshipsPanel agent={agent} agents={agentsQuery.data || []} relationships={relationshipsQuery.data} />
              ) : null}
            </section>
          ) : milestoneState.hasFirstRelationship ? (
            <RelationshipsPanel
              agent={agent}
              agents={agentsQuery.data || []}
              relationships={relationshipsQuery.data || []}
            />
          ) : (
            <section className="space-y-3">
              <SectionHeading eyebrow="Between Cultivators" title="Bonds" icon={Users} />
              <p className="text-xs leading-5 text-[var(--text-secondary)] italic">The first bonds have not yet entered the record.</p>
            </section>
          )}
        </aside>
      </div>
    </AppShell>
  );
}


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
  Shield,
  Sparkles,
  Swords,
  Users,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAgents, useChronicles, useEvents, usePlayer, useRelationshipHistory } from "@/lib/hooks";
import type { Agent, Event, RelationshipHistoryEntry } from "@/lib/types";
import { canReveal, getSectDay } from "@/lib/early-game";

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
                  : event.event_type === "discovery"
                  ? "Uncovered a forgotten martial scroll in the mountain archives."
                  : event.event_type.includes("expedition")
                  ? "Braved the frontier wilderness in service of the sect."
                  : "No account of this deed has been written yet."}
              </p>
            </article>
          ))
        ) : (
          <p className="text-xs text-[var(--text-secondary)] italic">
            No events involving this disciple have surfaced yet. The next dawn may bring a new turn in their story.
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
  return (
    <section className="border-t border-[var(--border-subtle)] pt-7">
      <SectionHeading eyebrow="What is still unfolding" title="Current Thread" icon={BookOpen} />
      {latest ? (
        <div className="space-y-3 border-l-2 border-[var(--gold)] pl-4">
          {typeof scene === "string" && <p className="font-serif text-sm leading-6 text-[var(--text-primary)]">{scene}</p>}
          {typeof consequence === "string" && <p className="text-sm leading-6 text-[var(--text-secondary)]">{consequence}</p>}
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

function RelationshipsPanel({
  agent,
  agents,
  relationships,
}: {
  agent: Agent;
  agents: Agent[];
  relationships: RelationshipHistoryEntry[];
}) {
  const related = relationships.filter(
    (item) => item.source_agent_id === agent.id || item.target_agent_id === agent.id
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
            return (
              <article
                className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4"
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
                    <p className="mt-0.5 text-xs text-[var(--jade)] font-medium">
                      {titleCase(item.new_type)} · <ArrowUpRight className="inline h-3 w-3" /> changing
                    </p>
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
                <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)] font-serif italic">
                  &ldquo;{item.story_hook}&rdquo;
                </p>
                <div className="mt-2 flex items-center justify-between text-[10px] font-mono text-[var(--text-muted)]">
                  <span>{formatDate(item.occurred_at)}</span>
                  {eventId && (
                    <Link
                      href={`/story-chains/${eventId}`}
                      className="inline-flex min-h-11 items-center text-[var(--jade)] hover:underline"
                    >
                      Thread #{eventId.slice(0, 8)} →
                    </Link>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <p className="text-xs text-[var(--text-secondary)] italic">
          This relationship has not entered the story yet.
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
    typeof latest.context?.summary === "string"
      ? latest.context.summary
      : typeof latest.context?.consequence === "string"
        ? latest.context.consequence
        : typeof latest.context?.scene === "string"
          ? latest.context.scene
          : `${agent.name} entered a new chapter of the sect’s living story.`;

  return (
    <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm">
      <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Milestone Summary</p>
      <h2 className="mt-2 font-serif text-xl font-bold text-[var(--text-primary)]">
        {titleCase(latest.event_type)}
      </h2>
      <p className="mt-3 text-sm leading-7 text-[var(--text-secondary)]">{headline}</p>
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
  const chroniclesQuery = useChronicles(sect?.id);
  const relationshipsQuery = useRelationshipHistory(sect?.id);
  const sectDay = getSectDay(sect);

  const agent = agentsQuery.data?.find((candidate) => candidate.id === agentId);
  const events = (eventsQuery.data || []).filter((event) =>
    event.participants?.some((participant) => participant.agent_id === agentId)
  );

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

  const isMaster = agent.name.toLowerCase().includes("master");
  const isElder = agent.name.toLowerCase().includes("elder") || isMaster;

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
                    isMaster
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
                  </div>

                  <h1 className="mt-2 font-serif text-2xl font-bold sm:text-3xl text-[var(--text-primary)]">
                    {agent.name}
                  </h1>
                  <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                    {isMaster
                      ? "Patriarch and guiding spirit of the living sect."
                      : isElder
                      ? "Founding Pillar carrying deep authority and mentorship."
                      : "A dedicated practitioner whose actions and memories actively shape the lineage."}
                  </p>
                </div>
              </div>

            </div>
          </header>

          <MilestoneSummary agent={agent} events={events} />
          <EventTimeline events={events} />
          <CurrentThreadPanel events={events} />
        </div>

        {/* Sidebar Dossier Panels: Temperament, Aspirations & Social Ties */}
        <aside className="space-y-6">
          {/* Canonical continuity note */}
          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-3 shadow-sm">
            <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
              What the record knows
            </h3>
            <div className="space-y-2">
              {events.length ? (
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

          {/* Social Relationships */}
          {canReveal(sectDay, 3) ? (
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


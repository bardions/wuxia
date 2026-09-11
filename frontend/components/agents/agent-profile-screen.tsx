"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  Heart,
  History,
  Link2,
  Sparkles,
  Users,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAgents, useChronicles, useEvents, usePlayer, useRelationshipHistory } from "@/lib/hooks";
import type { Agent, Event, RelationshipHistoryEntry } from "@/lib/types";

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

const formatDate = (value: string) =>
  new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(
    new Date(value)
  );

function SectionHeading({ eyebrow, title }: { eyebrow: string; title: string }) {
  return (
    <div className="mb-4">
      <p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">{eyebrow}</p>
      <h2 className="mt-1 font-serif text-xl text-[var(--text-primary)]">{title}</h2>
    </div>
  );
}

function EventTimeline({ events }: { events: Event[] }) {
  return (
    <section>
      <SectionHeading eyebrow="A life in motion" title="Timeline" />
      <div className="relative ml-3 border-l border-[var(--border-strong)] pl-7">
        {events.length ? (
          events.map((event) => (
            <article className="relative pb-7 last:pb-0" key={event.id}>
              <span className="absolute -left-[2.02rem] top-0 grid h-7 w-7 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--background)] text-[var(--gold)]">
                {event.event_type === "discovery" ? (
                  <Sparkles className="h-3.5 w-3.5" />
                ) : (
                  <History className="h-3.5 w-3.5" />
                )}
              </span>
              <p className="font-mono text-[11px] text-[var(--text-muted)]">
                {formatDate(event.occurred_at)}
              </p>
              <h3 className="mt-1 text-sm font-medium text-[var(--text-primary)]">
                {titleCase(event.event_type)}
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                {event.event_type === "discovery"
                  ? "The western archive opened, and an old teaching entered the present."
                  : event.event_type === "training"
                    ? "The morning forms held longer than they have all season."
                    : "A recorded exchange changed the shape of a bond."}
              </p>
              <Link
                href={`/chronicles#${event.id}`}
                className="mt-2 inline-flex items-center gap-1 text-xs text-[var(--jade)] hover:underline"
              >
                Read in Chronicle <ChevronRight className="h-3 w-3" />
              </Link>
            </article>
          ))
        ) : (
          <p className="text-xs text-[var(--text-secondary)]">
            No events involving this disciple have surfaced yet.
          </p>
        )}
      </div>
    </section>
  );
}

function MemoryPanel() {
  return (
    <section className="border-t border-[var(--border-subtle)] pt-7">
      <SectionHeading eyebrow="Remembered" title="Memories" />
      <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-5">
        <p className="font-serif text-base text-[var(--text-primary)]">
          No memories have surfaced yet.
        </p>
        <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
          Persisted memory history will appear here as the disciple engages in significant story events.
        </p>
      </div>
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
    <section className="border-t border-[var(--border-subtle)] pt-7">
      <SectionHeading eyebrow="Between people" title="Relationships" />
      {related.length ? (
        <div className="space-y-3">
          {related.map((item) => {
            const otherId =
              item.source_agent_id === agent.id ? item.target_agent_id : item.source_agent_id;
            const other = agents.find((candidate) => candidate.id === otherId);
            return (
              <article
                className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4"
                key={item.id}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-xs font-semibold text-[var(--text-primary)]">
                      {other?.name || "Another disciple"}
                    </p>
                    <p className="mt-1 text-xs text-[var(--jade)]">
                      {titleCase(item.new_type)} ·{" "}
                      <ArrowUpRight className="inline h-3 w-3" /> strengthening
                    </p>
                  </div>
                  <span className="font-mono text-xs text-[var(--text-muted)]">
                    {item.delta > 0 ? "+" : ""}
                    {item.delta}
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
                  {item.story_hook}
                </p>
                <p className="mt-2 text-[10px] text-[var(--text-muted)]">
                  {formatDate(item.occurred_at)}
                </p>
              </article>
            );
          })}
        </div>
      ) : (
        <p className="text-xs text-[var(--text-secondary)]">
          No meaningful bonds have been recorded yet. Shared events will reveal who draws closer and who pulls away.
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

  const agent = agentsQuery.data?.find((candidate) => candidate.id === agentId);
  const events = (eventsQuery.data || []).filter((event) =>
    event.participants?.some((participant) => participant.agent_id === agentId)
  );
  const chronicle = chroniclesQuery.data?.[0];
  const traits = agent?.traits || [];
  const goals = agent?.goals || [];

  if (!agent) {
    return (
      <AppShell headerTitle="Disciple Profile" headerSubtitle="Person">
        <div className="py-16 text-center">
          <CircleHelp className="mx-auto h-8 w-8 text-[var(--gold)]" />
          <h1 className="mt-4 font-serif text-2xl">This person has not surfaced</h1>
          <p className="mt-2 text-xs text-[var(--text-secondary)]">
            The requested disciple is not part of the current sect record.
          </p>
          <Link className="mt-5 inline-flex text-xs font-semibold text-[var(--jade)]" href="/agents">
            Return to Disciples
          </Link>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell headerTitle={agent.name} headerSubtitle={agent.cultivation_stage}>
      <Link
        href="/agents"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Disciples
      </Link>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div>
          {/* Hero Profile Banner */}
          <header className="mb-8 flex items-start gap-4">
            <div className="grid h-16 w-16 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] font-serif text-2xl font-bold text-[var(--gold)] shadow-sm">
              {agent.name.slice(0, 1)}
            </div>
            <div>
              <span className="rounded-full border border-[rgba(210,170,98,0.4)] px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-widest text-[var(--gold)]">
                {agent.cultivation_stage}
              </span>
              <h1 className="mt-1 font-serif text-3xl font-bold">{agent.name}</h1>
              <p className="mt-1.5 max-w-xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
                A disciple whose memories, choices, and bonds are actively weaving into the sect&apos;s history.
              </p>
              <div className="mt-3 flex flex-wrap gap-2 text-xs">
                <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface)] px-3 py-1 text-[11px] text-[var(--text-secondary)]">
                  Loyalty {Math.round(agent.loyalty * 100)}%
                </span>
                <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface)] px-3 py-1 text-[11px] text-[var(--text-secondary)]">
                  Affinity {Math.round(agent.qi_affinity * 100)}%
                </span>
              </div>
            </div>
          </header>

          <EventTimeline events={events} />
          <MemoryPanel />
        </div>

        {/* Sidebar panels */}
        <div className="space-y-6">
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">Traits</h3>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {traits.length ? (
                traits.map((trait, index) => (
                  <span
                    key={index}
                    className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px] text-[var(--text-secondary)]"
                  >
                    {typeof trait === "string" ? trait : JSON.stringify(trait)}
                  </span>
                ))
              ) : (
                <p className="text-xs text-[var(--text-muted)]">No distinct traits manifested.</p>
              )}
            </div>
          </section>

          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">Aspirations</h3>
            <div className="mt-3 space-y-2">
              {goals.length ? (
                goals.map((goal, index) => (
                  <div
                    key={index}
                    className="rounded-md border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-xs text-[var(--text-secondary)]"
                  >
                    {typeof goal === "string" ? goal : JSON.stringify(goal)}
                  </div>
                ))
              ) : (
                <p className="text-xs text-[var(--text-muted)]">No active aspirations recorded.</p>
              )}
            </div>
          </section>

          <RelationshipsPanel
            agent={agent}
            agents={agentsQuery.data || []}
            relationships={relationshipsQuery.data || []}
          />
        </div>
      </div>
    </AppShell>
  );
}

"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowDownRight,
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  Filter,
  MessageSquare,
  Users,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAgents, useEvents, useRelationshipHistory, usePlayer } from "@/lib/hooks";
import type { Agent, RelationshipHistoryEntry } from "@/lib/types";
import { RelationshipReason } from "@/components/events/consequence-timeline";

type SocialFilter = "all" | "changing" | "friend" | "rival" | "mentor" | "disciple" | "ally" | "enemy";
type GossipFilter = "all" | "relationship_change" | "event_context";

interface GroundedGossipItem {
  id: string;
  category: "relationship_change" | "event_context";
  headline: string;
  summary: string;
  sourceEventId?: string;
  sourceEventType?: string;
  occurredAt: string;
  agentsInvolved: { id: string; name: string }[];
  storyHook?: string;
}

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric" }).format(new Date(value));
}

function titleCase(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function relationshipLabel(value: string): string {
  const lower = value.toLowerCase();
  if (lower.includes("friend")) return "friend";
  if (lower.includes("rival")) return "rival";
  if (lower.includes("mentor")) return "mentor";
  if (lower.includes("disciple")) return "disciple";
  if (lower.includes("ally")) return "ally";
  if (lower.includes("enemy")) return "enemy";
  return lower;
}

function FilterBar<T extends string>({
  values,
  selected,
  onChange,
}: {
  values: { value: T; label: string }[];
  selected: T;
  onChange: (value: T) => void;
}) {
  return (
    <div className="mb-6 flex gap-2 overflow-x-auto pb-1 no-scrollbar">
      <Filter className="mt-2 h-4 w-4 shrink-0 text-[var(--text-muted)]" />
      {values.map((item) => (
        <button
          type="button"
          key={item.value}
          onClick={() => onChange(item.value)}
          className={`min-h-11 min-w-11 shrink-0 rounded-full border px-3 text-xs transition-colors active:scale-95 ${
            selected === item.value
              ? "border-[var(--jade)] bg-[rgba(61,118,104,0.2)] text-[var(--jade)] font-medium"
              : "border-[var(--border-strong)] text-[var(--text-secondary)] hover:border-[var(--jade)]"
          }`}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}

function useSocialData() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const agents = useAgents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);
  const events = useEvents(sect?.id);

  return {
    agents: agents.data || [],
    relationships: relationships.data || [],
    events: events.data || [],
  };
}

function RelationshipCard({ item, agents }: { item: RelationshipHistoryEntry; agents: Agent[] }) {
  const source = agents.find((agent) => agent.id === item.source_agent_id)?.name || "Unknown disciple";
  const target = agents.find((agent) => agent.id === item.target_agent_id)?.name || "Unknown disciple";
  const direction = item.delta > 0 ? "strengthening" : item.delta < 0 ? "worsening" : "unchanged";

  return (
    <article className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-colors hover:border-[var(--border-strong)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-serif text-lg font-semibold text-[var(--text-primary)]">
          {source} <span className="text-[var(--text-muted)]">toward</span> {target}
        </p>
        <time className="font-mono text-[11px] text-[var(--text-muted)]">{formatDate(item.occurred_at)}</time>
      </div>
      <p className="mt-1 text-xs text-[var(--jade)] font-medium">
        {titleCase(relationshipLabel(item.new_type))} · {direction}
      </p>
      <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{item.story_hook}</p>
      <RelationshipReason change={item} />
      <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
        <span className="font-mono text-[11px] text-[var(--text-muted)]">
          {item.delta > 0 ? "+" : ""}
          {item.delta} recorded change
        </span>
        <Link
          href={`/story-chains/${item.relationship_event_id}`}
          className="inline-flex items-center gap-1 text-xs font-medium text-[var(--jade)] hover:underline"
        >
          Source event <ChevronRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </article>
  );
}

export function RelationshipsPage() {
  const { agents, relationships } = useSocialData();
  const [filter, setFilter] = useState<SocialFilter>("all");

  const filtered = useMemo(
    () =>
      relationships.filter((item) => {
        if (filter === "all") return true;
        if (filter === "changing") return item.delta !== 0;
        return relationshipLabel(item.new_type) === filter;
      }),
    [filter, relationships]
  );

  return (
    <AppShell headerTitle="Relationships" headerSubtitle="Bonds & Loyalties">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Today
      </Link>

      <div className="mb-8 flex items-start gap-4">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
          <Users className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Between Disciples</p>
          <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Sect Relationships</h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            Bonds changing inside the sect. Follow the canonical event that moved each relationship.
          </p>
        </div>
      </div>

      <FilterBar
        values={[
          { value: "all", label: "All" },
          { value: "changing", label: "Changing" },
          { value: "friend", label: "Friends" },
          { value: "rival", label: "Rivals" },
          { value: "mentor", label: "Mentors" },
          { value: "disciple", label: "Disciples" },
          { value: "ally", label: "Allies" },
          { value: "enemy", label: "Enemies" },
        ]}
        selected={filter}
        onChange={setFilter}
      />

      <div className="grid gap-4 md:grid-cols-2">
        {filtered.map((item) => (
          <RelationshipCard key={item.id} item={item} agents={agents} />
        ))}
      </div>

      {!filtered.length && (
        <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center">
          <CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" />
          <p className="mt-3 font-serif text-lg font-semibold">No bonds match this view</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">Try All to review the wider social record.</p>
        </div>
      )}
    </AppShell>
  );
}

function GossipCard({ item }: { item: GroundedGossipItem }) {
  const categoryStyles: Record<GroundedGossipItem["category"], { label: string; text: string; bg: string; border: string }> = {
    relationship_change: { label: "Recorded relationship change", text: "text-[var(--jade)]", bg: "bg-[rgba(118,170,152,0.15)]", border: "border-[rgba(118,170,152,0.3)]" },
    event_context: { label: "Recorded event context", text: "text-[var(--text-secondary)]", bg: "bg-[var(--surface-selected)]", border: "border-[var(--border-strong)]" },
  };

  const style = categoryStyles[item.category];

  return (
    <article className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-colors hover:border-[var(--border-strong)] flex flex-col justify-between">
      <div>
        <div className="flex items-center justify-between gap-3">
          <span
            className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider ${style.bg} ${style.text} ${style.border}`}
          >
            {style.label}
          </span>
          <time className="font-mono text-[11px] text-[var(--text-muted)]">{formatDate(item.occurredAt)}</time>
        </div>

        <h2 className="mt-2.5 font-serif text-base font-bold text-[var(--text-primary)]">
          {item.headline}
        </h2>

        <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)] font-serif italic">
          &ldquo;{item.summary}&rdquo;
        </p>

        {item.agentsInvolved.length > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-1.5 text-[11px]">
            <span className="text-[var(--text-muted)]">Involved:</span>
            {item.agentsInvolved.map((ag) => (
              <Link
                key={ag.id}
                href={`/agents/${ag.id}`}
                className="font-semibold text-[var(--jade)] hover:underline"
              >
                {ag.name}
              </Link>
            ))}
          </div>
        )}
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3">
        <span className="text-[10px] font-mono text-[var(--text-muted)]">
          {item.sourceEventType ? `Event: ${titleCase(item.sourceEventType)}` : "Canonical witness record"}
        </span>
        <div className="flex items-center gap-3">
          <Link
            href="/decisions"
            className="text-xs font-medium text-[var(--jade)] hover:underline"
          >
            Review Decisions →
          </Link>
          {item.sourceEventId ? (
            <Link
              href={`/story-chains/${item.sourceEventId}`}
              className="inline-flex items-center gap-1 text-xs font-medium text-[var(--gold)] hover:underline"
            >
              <span>Story chain</span>
              <ChevronRight className="h-3.5 w-3.5" />
            </Link>
          ) : (
            <Link
              href="/chronicles"
              className="inline-flex items-center gap-1 text-xs font-medium text-[var(--jade)] hover:underline"
            >
              <span>Chronicle</span>
              <ChevronRight className="h-3.5 w-3.5" />
            </Link>
          )}
        </div>
      </div>
    </article>
  );
}

export function GossipPage() {
  const { agents, relationships, events } = useSocialData();
  const [filter, setFilter] = useState<GossipFilter>("all");

  const groundedItems: GroundedGossipItem[] = useMemo(() => {
    const list: GroundedGossipItem[] = [];

    // 1. Convert real relationship changes into grounded gossip/tension records
    relationships.forEach((rel) => {
      const src = agents.find((a) => a.id === rel.source_agent_id);
      const tgt = agents.find((a) => a.id === rel.target_agent_id);

      const headline = `${src?.name || "Cultivator"} toward ${tgt?.name || "Cultivator"}: ${rel.delta > 0 ? "positive" : rel.delta < 0 ? "negative" : "unchanged"} recorded relationship change`;

      list.push({
        id: `gossip-rel-${rel.id}`,
        category: "relationship_change",
        headline,
        summary: rel.story_hook || "No additional explanation is recorded for this relationship change.",
        sourceEventId: rel.relationship_event_id,
        sourceEventType: rel.interaction_kind,
        occurredAt: rel.occurred_at,
        agentsInvolved: [
          ...(src ? [{ id: src.id, name: src.name }] : []),
          ...(tgt ? [{ id: tgt.id, name: tgt.name }] : []),
        ],
        storyHook: rel.story_hook,
      });
    });

    // 2. Convert recorded events with tension/next_question into rumors & whispers
    events.forEach((evt) => {
      const tension = evt.context?.tension as string | undefined;
      const nextQ = evt.context?.next_question as string | undefined;
      const scene = evt.context?.scene as string | undefined;

      if (!tension && !nextQ && !scene) return;

      const participantAgents = (evt.participants || []).map((p) => {
        const ag = agents.find((a) => a.id === p.agent_id);
        return ag ? { id: ag.id, name: ag.name } : { id: p.agent_id, name: "Disciple" };
      });

      const headline = `Recorded ${nextQ ? "question" : "context"} after ${titleCase(evt.event_type)}`;

      const summary = tension || nextQ || scene || "An event in the mountains has left disciples wondering what will follow.";

      // Avoid duplicating if we already added a relationship item for this exact event
      if (!list.some((item) => item.sourceEventId === evt.id)) {
        list.push({
          id: `gossip-evt-${evt.id}`,
          category: "event_context",
          headline,
          summary,
          sourceEventId: evt.id,
          sourceEventType: evt.event_type,
          occurredAt: evt.occurred_at,
          agentsInvolved: participantAgents,
        });
      }
    });

    return list.sort(
      (a, b) => new Date(b.occurredAt).getTime() - new Date(a.occurredAt).getTime()
    );
  }, [relationships, events, agents]);

  const items = useMemo(
    () =>
      groundedItems.filter((item) => {
        return filter === "all" || filter === item.category;
      }),
    [filter, groundedItems]
  );

  return (
    <AppShell headerTitle="Social & Gossip" headerSubtitle="Recorded social history">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Today
      </Link>

      <div className="mb-8 flex items-start gap-4">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
          <MessageSquare className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Recorded context</p>
          <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Social Records</h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            Review recorded relationship changes and event context. Groups follow the source record and do not imply factions, motives, or shared feelings.
          </p>
        </div>
      </div>

      <FilterBar
        values={[
          { value: "all", label: "All records" },
          { value: "relationship_change", label: "Relationship changes" },
          { value: "event_context", label: "Event context" },
        ]}
        selected={filter}
        onChange={setFilter}
      />

      <div className="grid gap-4 md:grid-cols-2">
        {items.map((item) => (
          <GossipCard key={item.id} item={item} />
        ))}
      </div>

      {!items.length && (
        <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center">
          <CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" />
          <p className="mt-3 font-serif text-lg font-semibold">No records match this view</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">There are no recorded relationship changes or event context in this grouping.</p>
        </div>
      )}
    </AppShell>
  );
}

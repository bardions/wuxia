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

type SocialFilter = "all" | "changing" | "friend" | "rival" | "mentor" | "disciple" | "ally" | "enemy";
type GossipFilter = "all" | "tension" | "admiration" | "suspicion" | "rumor" | "faction_conflict";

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
          className={`min-h-9 shrink-0 rounded-full border px-3 text-xs transition-colors active:scale-95 ${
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
  const improving = item.delta >= 0;

  return (
    <article className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-colors hover:border-[var(--border-strong)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-serif text-lg font-semibold text-[var(--text-primary)]">
          {source} <span className="text-[var(--text-muted)]">↔</span> {target}
        </p>
        <time className="font-mono text-[11px] text-[var(--text-muted)]">{formatDate(item.occurred_at)}</time>
      </div>
      <p className="mt-1 text-xs text-[var(--jade)] font-medium">
        {titleCase(relationshipLabel(item.new_type))} · {improving ? "strengthening" : "worsening"}
      </p>
      <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{item.story_hook}</p>
      <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
        <span className="font-mono text-[11px] text-[var(--text-muted)]">
          {item.delta > 0 ? "+" : ""}
          {item.delta} recorded change
        </span>
        <Link
          href={`/chronicles#${item.relationship_event_id}`}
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

function GossipCard({ item, agents }: { item: RelationshipHistoryEntry; agents: Agent[] }) {
  const source = agents.find((agent) => agent.id === item.source_agent_id)?.name || "Unknown disciple";
  const target = agents.find((agent) => agent.id === item.target_agent_id)?.name || "Unknown disciple";
  const positive = item.delta > 0;

  return (
    <article className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-colors hover:border-[var(--border-strong)]">
      <div className="flex items-center justify-between gap-3">
        <span
          className={`text-[10px] font-semibold uppercase tracking-widest ${
            positive ? "text-[var(--jade)]" : "text-[var(--cinnabar)]"
          }`}
        >
          {positive ? "Admiration" : "Tension"}
        </span>
        <time className="font-mono text-[11px] text-[var(--text-muted)]">{formatDate(item.occurred_at)}</time>
      </div>
      <h2 className="mt-2 font-serif text-lg font-semibold text-[var(--text-primary)]">
        {source} ↔ {target}
      </h2>
      <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">{item.story_hook}</p>
      <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
        <span className="text-[11px] text-[var(--text-muted)]">Recorded source event</span>
        <Link
          href={`/chronicles#${item.relationship_event_id}`}
          className="inline-flex items-center gap-1 text-xs font-medium text-[var(--jade)] hover:underline"
        >
          Read source <ChevronRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </article>
  );
}

export function GossipPage() {
  const { agents, relationships, events } = useSocialData();
  const [filter, setFilter] = useState<GossipFilter>("all");

  const items = useMemo(
    () =>
      relationships.filter((item) => {
        const category = item.delta > 0 ? "admiration" : "tension";
        return filter === "all" || filter === category;
      }),
    [filter, relationships]
  );

  return (
    <AppShell headerTitle="Social & Gossip" headerSubtitle="The Listening Room">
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
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">The listening room</p>
          <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Gossip & Whispers</h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            Quiet social pressure and unresolved threads from canonical relationship events.
          </p>
        </div>
      </div>

      <FilterBar
        values={[
          { value: "all", label: "All" },
          { value: "tension", label: "Tensions" },
          { value: "admiration", label: "Admiration" },
          { value: "suspicion", label: "Suspicion" },
          { value: "rumor", label: "Rumors" },
          { value: "faction_conflict", label: "Faction conflicts" },
        ]}
        selected={filter}
        onChange={setFilter}
      />

      <div className="grid gap-4 md:grid-cols-2">
        {items.map((item) => (
          <GossipCard key={item.id} item={item} agents={agents} />
        ))}
      </div>

      {!items.length && (
        <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center">
          <CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" />
          <p className="mt-3 font-serif text-lg font-semibold">No whispers surfaced</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">The halls are quiet for now.</p>
        </div>
      )}
    </AppShell>
  );
}

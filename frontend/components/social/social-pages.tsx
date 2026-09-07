"use client";

import { useMemo, useState } from "react";
import { ArrowDownRight, ArrowUpRight, ChevronLeft, ChevronRight, CircleHelp, Filter, Users } from "lucide-react";
import { useAgents, useEvents, useRelationshipHistory } from "@/lib/hooks";
import { usePlayer } from "@/lib/hooks";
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

function SocialHeader({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return (
    <div className="mb-8 flex items-start gap-4">
      <div className="grid h-12 w-12 place-items-center rounded-full border border-[var(--gold)] text-[var(--gold)]">
        <Users className="h-5 w-5" />
      </div>
      <div>
        <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">{eyebrow}</p>
        <h1 className="mt-2 font-serif text-3xl">{title}</h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">{description}</p>
      </div>
    </div>
  );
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
    <div className="mb-6 flex gap-2 overflow-x-auto pb-1">
      <Filter className="mt-2 h-4 w-4 shrink-0 text-[var(--text-muted)]" />
      {values.map((item) => (
        <button
          type="button"
          key={item.value}
          onClick={() => onChange(item.value)}
          className={`min-h-9 shrink-0 rounded-full border px-3 text-xs transition-colors ${
            selected === item.value
              ? "border-[var(--jade)] bg-[rgba(61,118,104,0.2)] text-[var(--jade)]"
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
  const source = agents.find((agent) => agent.id === item.source_agent_id)?.name || "Unknown agent";
  const target = agents.find((agent) => agent.id === item.target_agent_id)?.name || "Unknown agent";
  const improving = item.delta >= 0;

  return (
    <article className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-serif text-lg text-[var(--text-primary)]">
          {source} <span className="text-[var(--text-muted)]">↔</span> {target}
        </p>
        <time className="font-mono text-[11px] text-[var(--text-muted)]">{formatDate(item.occurred_at)}</time>
      </div>
      <p className="mt-1 text-xs text-[var(--jade)]">
        {titleCase(relationshipLabel(item.new_type))} · {improving ? "strengthening" : "worsening"}
      </p>
      <p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">{item.story_hook}</p>
      <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
        <span className="font-mono text-xs text-[var(--text-muted)]">
          {item.delta > 0 ? "+" : ""}
          {item.delta} recorded change
        </span>
        <a
          href={`/chronicles#${item.relationship_event_id}`}
          className="inline-flex items-center gap-1 text-xs text-[var(--jade)]"
        >
          Source event <ChevronRight className="h-3 w-3" />
        </a>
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
    <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12">
      <div className="mx-auto max-w-5xl">
        <a
          href="/"
          className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ChevronLeft className="h-4 w-4" /> Today
        </a>
        <SocialHeader
          eyebrow="Between people"
          title="Relationships"
          description="Bonds changing inside the sect. Follow the event that moved each relationship."
        />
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
          <div className="rounded-panel border border-dashed border-[var(--border-strong)] p-8 text-center">
            <CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" />
            <p className="mt-3 font-serif text-lg">No bonds match this view</p>
            <p className="mt-2 text-sm text-[var(--text-secondary)]">Try All to review the wider social record.</p>
          </div>
        )}
      </div>
    </main>
  );
}

function GossipCard({ item, agents }: { item: RelationshipHistoryEntry; agents: Agent[] }) {
  const source = agents.find((agent) => agent.id === item.source_agent_id)?.name || "Unknown agent";
  const target = agents.find((agent) => agent.id === item.target_agent_id)?.name || "Unknown agent";
  const positive = item.delta > 0;

  return (
    <article className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
      <div className="flex items-center justify-between gap-3">
        <span className={`text-xs uppercase tracking-[0.14em] ${positive ? "text-[var(--jade)]" : "text-[var(--cinnabar)]"}`}>
          {positive ? "Admiration" : "Tension"}
        </span>
        <time className="font-mono text-[11px] text-[var(--text-muted)]">{formatDate(item.occurred_at)}</time>
      </div>
      <h2 className="mt-3 font-serif text-xl">
        {source} ↔ {target}
      </h2>
      <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{item.story_hook}</p>
      <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
        <span className="text-xs text-[var(--text-muted)]">Recorded · source event</span>
        <a href={`/chronicles#${item.relationship_event_id}`} className="inline-flex items-center gap-1 text-xs text-[var(--jade)]">
          Read source <ChevronRight className="h-3 w-3" />
        </a>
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

  const hasConflict = events.some((event) => ["conflict", "espionage"].includes(event.event_type));

  return (
    <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12">
      <div className="mx-auto max-w-5xl">
        <a
          href="/"
          className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ChevronLeft className="h-4 w-4" /> Today
        </a>
        <SocialHeader
          eyebrow="The listening room"
          title="Gossip"
          description="Quiet social pressure and unresolved threads from canonical relationship events."
        />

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

        <section className="mb-8 rounded-panel border border-[rgba(210,170,98,0.3)] bg-[rgba(210,170,98,0.06)] p-5">
          <p className="text-xs uppercase tracking-[0.16em] text-[var(--gold)]">Featured thread</p>
          <h2 className="mt-2 font-serif text-xl">The archive question</h2>
          <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
            {hasConflict
              ? "A conflict thread is active and may reshape current alliances."
              : "No conflict threads are active, but social pressure is still building."}
          </p>
        </section>

        <div className="grid gap-4 md:grid-cols-2">
          {items.map((item) => (
            <GossipCard key={item.id} item={item} agents={agents} />
          ))}
        </div>

        {!items.length && (
          <div className="rounded-panel border border-dashed border-[var(--border-strong)] p-8 text-center">
            <CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" />
            <p className="mt-3 font-serif text-lg">Nothing is moving in this category</p>
            <p className="mt-2 text-sm text-[var(--text-secondary)]">No canonical social changes match this filter yet.</p>
          </div>
        )}
      </div>
    </main>
  );
}

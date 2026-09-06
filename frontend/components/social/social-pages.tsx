"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowDownRight, ArrowUpRight, ChevronLeft, ChevronRight, CircleHelp, Filter, Heart, Handshake, ShieldAlert, Sparkles, Swords, Users } from "lucide-react";
import { getAgents, getEvents, getPlayer, getRelationshipHistory } from "@/lib/api";
import type { Agent, Event, RelationshipHistoryEntry } from "@/lib/types";

type SocialFilter = "all" | "changing" | "friend" | "rival" | "mentor" | "disciple" | "ally" | "enemy";
type GossipFilter = "all" | "tension" | "admiration" | "suspicion" | "rumor" | "faction_conflict";

const titleCase = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
const formatDate = (value: string) => new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric" }).format(new Date(value));
const relationshipLabel = (value: string) => value.toLowerCase().includes("friend") ? "Friend" : value.toLowerCase().includes("rival") ? "Rival" : value.toLowerCase().includes("mentor") ? "Mentor" : value.toLowerCase().includes("disciple") ? "Disciple" : value.toLowerCase().includes("ally") ? "Ally" : value.toLowerCase().includes("enemy") ? "Enemy" : titleCase(value);
const relationshipIcon = (value: string) => { const label = relationshipLabel(value); return label === "Friend" ? Heart : label === "Rival" ? Swords : label === "Enemy" ? ShieldAlert : label === "Ally" ? Handshake : Users; };

function SocialHeader({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return <div className="mb-8 flex items-start gap-4"><div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] text-[var(--gold)]"><Users className="h-5 w-5" /></div><div><p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">{eyebrow}</p><h1 className="mt-2 font-serif text-3xl">{title}</h1><p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">{description}</p></div></div>;
+}
+
+function FilterBar<T extends string>({ values, selected, onChange }: { values: { value: T; label: string }[]; selected: T; onChange: (value: T) => void }) {
+  return <div className="mb-6 flex gap-2 overflow-x-auto pb-1"><Filter className="mt-2 h-4 w-4 shrink-0 text-[var(--text-muted)]" />{values.map((item) => <button key={item.value} onClick={() => onChange(item.value)} className={`min-h-9 shrink-0 rounded-full border px-3 text-xs transition-colors ${selected === item.value ? "border-[var(--jade)] bg-[rgba(61,118,104,0.2)] text-[var(--jade)]" : "border-[var(--border-strong)] text-[var(--text-secondary)] hover:border-[var(--jade)]"}`}>{item.label}</button>)}</div>;
+}
+
+function RelationshipCard({ item, agents }: { item: RelationshipHistoryEntry; agents: Agent[] }) {
+  const source = agents.find((agent) => agent.id === item.source_agent_id)?.name || "Unknown agent";
+  const target = agents.find((agent) => agent.id === item.target_agent_id)?.name || "Unknown agent";
+  const Icon = relationshipIcon(item.new_type);
+  const improving = item.delta >= 0;
+  return <article className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5"><div className="flex items-start gap-3"><div className="grid h-9 w-9 shrink-0 place-items-center rounded-full border border-[var(--border-strong)] text-[var(--jade)]"><Icon className="h-4 w-4" /></div><div className="min-w-0 flex-1"><div className="flex flex-wrap items-center justify-between gap-2"><p className="font-serif text-lg text-[var(--text-primary)]">{source} <span className="text-[var(--text-muted)]">↔</span> {target}</p><time className="font-mono text-[11px] text-[var(--text-muted)]">{formatDate(item.occurred_at)}</time></div><p className="mt-1 text-xs text-[var(--jade)]">{relationshipLabel(item.new_type)} · {improving ? <ArrowUpRight className="inline h-3 w-3" /> : <ArrowDownRight className="inline h-3 w-3" />} {improving ? "strengthening" : "worsening"}</p></div></div><p className="mt-4 text-sm leading-6 text-[var(--text-secondary)]">{item.story_hook}</p><div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3"><span className="font-mono text-xs text-[var(--text-muted)]">{item.delta > 0 ? "+" : ""}{item.delta} recorded change</span><a href={`/chronicles#${item.relationship_event_id}`} className="inline-flex items-center gap-1 text-xs text-[var(--jade)]">Source event <ChevronRight className="h-3 w-3" /></a></div></article>;
+}
+
+function SocialData() {
+  const player = useQuery({ queryKey: ["player"], queryFn: getPlayer });
+  const sect = player.data?.sects[0];
+  const agents = useQuery({ queryKey: ["agents", sect?.id], queryFn: () => getAgents(sect?.id), enabled: Boolean(sect) });
+  const relationships = useQuery({ queryKey: ["relationships", sect?.id], queryFn: () => getRelationshipHistory(sect?.id), enabled: Boolean(sect) });
+  const events = useQuery({ queryKey: ["events", sect?.id], queryFn: () => getEvents(sect?.id), enabled: Boolean(sect) });
+  return { agents: agents.data || [], relationships: relationships.data || [], events: events.data || [] };
+}
+
+export function RelationshipsPage() {
+  const { agents, relationships } = SocialData();
+  const [filter, setFilter] = useState<SocialFilter>("all");
+  const filtered = useMemo(() => relationships.filter((item) => filter === "all" || (filter === "changing" ? item.delta !== 0 : relationshipLabel(item.new_type).toLowerCase() === filter)), [filter, relationships]);
+  return <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12"><div className="mx-auto max-w-5xl"><a href="/" className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"><ChevronLeft className="h-4 w-4" /> Today</a><SocialHeader eyebrow="Between people" title="Relationships" description="Bonds changing inside the sect. Follow the event that moved each relationship, not just the number it left behind." /><FilterBar values={[{ value: "all", label: "All" }, { value: "changing", label: "Changing" }, { value: "friend", label: "Friends" }, { value: "rival", label: "Rivals" }, { value: "mentor", label: "Mentors" }, { value: "disciple", label: "Disciples" }, { value: "ally", label: "Allies" }, { value: "enemy", label: "Enemies" }]} selected={filter} onChange={setFilter} /><div className="grid gap-4 md:grid-cols-2">{filtered.map((item) => <RelationshipCard key={item.id} item={item} agents={agents} />)}</div>{!filtered.length && <div className="rounded-panel border border-dashed border-[var(--border-strong)] p-8 text-center"><CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" /><p className="mt-3 font-serif text-lg">No bonds match this view</p><p className="mt-2 text-sm text-[var(--text-secondary)]">Try All to review the wider social record.</p></div>}</div></main>;
+}
+
+function GossipCard({ item, agents }: { item: RelationshipHistoryEntry; agents: Agent[] }) {
+  const source = agents.find((agent) => agent.id === item.source_agent_id)?.name || "Unknown agent";
+  const target = agents.find((agent) => agent.id === item.target_agent_id)?.name || "Unknown agent";
+  const positive = item.delta > 0;
+  return <article className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5"><div className="flex items-center justify-between gap-3"><span className={`text-xs uppercase tracking-[0.14em] ${positive ? "text-[var(--jade)]" : "text-[var(--cinnabar)]"}`}>{positive ? "Admiration" : "Tension"} · Developing</span><time className="font-mono text-[11px] text-[var(--text-muted)]">{formatDate(item.occurred_at)}</time></div><h2 className="mt-3 font-serif text-xl">{source} ↔ {target}</h2><p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{item.story_hook}</p><div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3"><span className="text-xs text-[var(--text-muted)]">Recorded · source event</span><a href={`/chronicles#${item.relationship_event_id}`} className="inline-flex items-center gap-1 text-xs text-[var(--jade)]">Read source <ChevronRight className="h-3 w-3" /></a></div></article>;
+}
+
+export function GossipPage() {
+  const { agents, relationships, events } = SocialData();
+  const [filter, setFilter] = useState<GossipFilter>("all");
+  const items = useMemo(() => relationships.filter((item) => { const category = item.delta > 0 ? "admiration" : "tension"; return filter === "all" || filter === category; }), [filter, relationships]);
+  const hasConflict = events.some((event) => ["conflict", "espionage"].includes(event.event_type));
+  return <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12"><div className="mx-auto max-w-5xl"><a href="/" className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"><ChevronLeft className="h-4 w-4" /> Today</a><SocialHeader eyebrow="The listening room" title="Gossip" description="What is moving quietly through the sect. Every thread here is labeled by the evidence behind it." /><FilterBar values={[{ value: "all", label: "All" }, { value: "tension", label: "Tensions" }, { value: "admiration", label: "Admiration" }, { value: "suspicion", label: "Suspicion" }, { value: "rumor", label: "Rumors" }, { value: "faction_conflict", label: "Faction conflicts" }]} selected={filter} onChange={setFilter} /><section className="mb-8 rounded-panel border border-[rgba(210,170,98,0.3)] bg-[rgba(210,170,98,0.06)] p-5"><div className="flex items-start gap-3"><Sparkles className="mt-1 h-4 w-4 text-[var(--gold)]" /><div><p className="text-xs uppercase tracking-[0.16em] text-[var(--gold)]">Featured thread</p><h2 className="mt-2 font-serif text-xl">The archive question</h2><p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">One discovery, several interpretations, and a relationship that has not settled.</p><a href="/chronicles" className="mt-4 inline-flex items-center gap-1 text-xs text-[var(--jade)]">Read the Chronicle <ChevronRight className="h-3 w-3" /></a></div></div></section><div className="grid gap-4 md:grid-cols-2">{items.map((item) => <GossipCard key={item.id} item={item} agents={agents} />)}</div>{!items.length && <div className="rounded-panel border border-dashed border-[var(--border-strong)] p-8 text-center"><CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" /><p className="mt-3 font-serif text-lg">Nothing is moving in this category</p><p className="mt-2 text-sm text-[var(--text-secondary)]">No canonical social changes match this filter.</p></div>}<section className="mt-8 grid gap-4 sm:grid-cols-3"><div className="border-t border-[var(--border-subtle)] pt-4"><p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Suspicion</p><p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">No suspicion projection is available yet.</p></div><div className="border-t border-[var(--border-subtle)] pt-4"><p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Rumors</p><p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">Rumors will require a canonical source before appearing.</p></div><div className="border-t border-[var(--border-subtle)] pt-4"><p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Faction conflicts</p><p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{hasConflict ? "Recorded conflict events exist in the current record." : "No faction conflict event has surfaced."}</p></div></section></div></main>;
+}
*** End Patch
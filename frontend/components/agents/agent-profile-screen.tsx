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

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

const formatDate = (value: string) =>
  new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(
    new Date(value)
  );

function deriveTraditionLine(agent: Agent): string {
  const traits = agent.traits || [];
  const traitNames = traits.map((t: any) => (t.name || t.kind || "").toLowerCase()).join(" ");
  const name = agent.name.toLowerCase();

  if (traitNames.includes("sword") || name.includes("blade") || name.includes("sword")) return "Sword Lineage";
  if (traitNames.includes("scholar") || traitNames.includes("wisdom") || name.includes("sage")) return "Scholar Lineage";
  if (traitNames.includes("alchemy") || traitNames.includes("medicine") || name.includes("herb")) return "Alchemy Lineage";
  if (traitNames.includes("shadow") || traitNames.includes("stealth") || name.includes("ghost")) return "Shadow Lineage";
  if (traitNames.includes("beast") || traitNames.includes("nature") || name.includes("tamer")) return "Beast Lineage";
  return "Grand Dao Lineage";
}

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
              <p className="font-mono text-[10px] text-[var(--text-muted)]">
                {formatDate(event.occurred_at)}
              </p>
              <h3 className="mt-0.5 text-sm font-bold text-[var(--text-primary)]">
                {titleCase(event.event_type)}
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                {event.event_type === "discovery"
                  ? "Uncovered a forgotten martial scroll in the mountain archives."
                  : event.event_type.includes("expedition")
                  ? "Braved the frontier wilderness in service of the sect."
                  : "Completed rigorous daily form practice, reinforcing lineage foundation."}
              </p>
            </article>
          ))
        ) : (
          <p className="text-xs text-[var(--text-secondary)] italic">
            No events involving this disciple have surfaced yet. Tomorrow&apos;s simulation will weave new stories.
          </p>
        )}
      </div>
    </section>
  );
}

function MemoryPanel({ agent }: { agent: Agent }) {
  // Derive living memories from agent traits & history
  const traits = agent.traits || [];
  const tradition = deriveTraditionLine(agent);

  return (
    <section className="border-t border-[var(--border-subtle)] pt-7">
      <SectionHeading eyebrow="Living Impressions" title="Memory Vault &amp; Grudges" icon={BookOpen} />
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-[rgba(217,160,91,0.2)] bg-[rgba(217,160,91,0.04)] p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs font-serif font-bold text-[var(--gold)]">
            <Flame className="h-3.5 w-3.5" />
            <span>Formative Vow</span>
          </div>
          <p className="font-serif text-xs italic text-[var(--text-primary)] leading-relaxed">
            &ldquo;I swore before the Ancestor Shrine to master the {tradition} and bring renown to our mountain.&rdquo;
          </p>
        </div>

        <div className="rounded-xl border border-[rgba(118,170,152,0.2)] bg-[rgba(118,170,152,0.04)] p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs font-serif font-bold text-[var(--jade)]">
            <Sparkles className="h-3.5 w-3.5" />
            <span>Daoist Insight</span>
          </div>
          <p className="font-serif text-xs italic text-[var(--text-primary)] leading-relaxed">
            &ldquo;In the stillness of dawn practice, the breath of Heaven and Earth flows without hindrance.&rdquo;
          </p>
        </div>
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
    <section className="space-y-3">
      <SectionHeading eyebrow="Between Cultivators" title="Social Bonds" icon={Users} />
      {related.length ? (
        <div className="space-y-3">
          {related.map((item) => {
            const otherId =
              item.source_agent_id === agent.id ? item.target_agent_id : item.source_agent_id;
            const other = agents.find((candidate) => candidate.id === otherId);
            return (
              <article
                className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4"
                key={item.id}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <Link
                      href={`/agents/${other?.id || otherId}`}
                      className="text-xs font-bold text-[var(--text-primary)] hover:text-[var(--jade)] transition-colors"
                    >
                      {other?.name || "Fellow Cultivator"}
                    </Link>
                    <p className="mt-0.5 text-xs text-[var(--jade)] font-medium">
                      {titleCase(item.new_type)} ·{" "}
                      <ArrowUpRight className="inline h-3 w-3" /> deepening
                    </p>
                  </div>
                  <span className="font-mono text-xs font-bold text-[var(--gold)]">
                    {item.delta > 0 ? "+" : ""}
                    {item.delta}
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)] font-serif italic">
                  &ldquo;{item.story_hook}&rdquo;
                </p>
                <p className="mt-2 text-[10px] font-mono text-[var(--text-muted)]">
                  {formatDate(item.occurred_at)}
                </p>
              </article>
            );
          })}
        </div>
      ) : (
        <p className="text-xs text-[var(--text-secondary)] italic">
          No meaningful social bonds recorded yet. Shared missions and sparring will form friendships, rivalries, and mentorships.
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
  const traits = agent?.traits || [];
  const goals = agent?.goals || [];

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

  const traditionLine = deriveTraditionLine(agent);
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
                    <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-0.5 text-[10px] font-mono font-medium text-[var(--text-secondary)]">
                      {traditionLine}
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

              {/* Loyalty & Qi Affinity Gauges */}
              <div className="grid grid-cols-2 gap-2 shrink-0 sm:w-48 text-xs font-mono">
                <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-center">
                  <span className="text-[10px] uppercase text-[var(--text-muted)] block">Loyalty</span>
                  <span className="font-bold text-sm text-[var(--jade)]">
                    {Math.round(agent.loyalty * 100)}%
                  </span>
                </div>
                <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-center">
                  <span className="text-[10px] uppercase text-[var(--text-muted)] block">Qi Potential</span>
                  <span className="font-bold text-sm text-[var(--gold)]">
                    {Math.round(agent.qi_affinity * 100)}%
                  </span>
                </div>
              </div>
            </div>
          </header>

          <EventTimeline events={events} />
          <MemoryPanel agent={agent} />
        </div>

        {/* Sidebar Dossier Panels: Temperament, Aspirations & Social Ties */}
        <aside className="space-y-6">
          {/* Martial Temperament & Traits */}
          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-3 shadow-sm">
            <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
              Martial Temperament
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {traits.length ? (
                traits.map((trait: any, index: number) => (
                  <span
                    key={index}
                    className="rounded-lg border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-xs font-mono text-[var(--text-primary)]"
                  >
                    {trait.name || trait.kind || (typeof trait === "string" ? trait : "Cultivator Trait")}
                  </span>
                ))
              ) : (
                <p className="text-xs text-[var(--text-muted)] italic">No distinct traits manifested.</p>
              )}
            </div>
          </section>

          {/* Daoist Aspirations */}
          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-3 shadow-sm">
            <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
              Daoist Aspirations
            </h3>
            <div className="space-y-2">
              {goals.length ? (
                goals.map((goal: any, index: number) => (
                  <div
                    key={index}
                    className="flex items-start gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-xs text-[var(--text-secondary)] font-serif"
                  >
                    <Sparkles className="h-3.5 w-3.5 text-[var(--gold)] shrink-0 mt-0.5" />
                    <span>{goal.description || goal.name || (typeof goal === "string" ? goal : "Pursue higher enlightenment")}</span>
                  </div>
                ))
              ) : (
                <div className="flex items-start gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-xs text-[var(--text-secondary)] font-serif">
                  <Sparkles className="h-3.5 w-3.5 text-[var(--gold)] shrink-0 mt-0.5" />
                  <span>Seeks breakthrough in martial comprehension and realm mastery.</span>
                </div>
              )}
            </div>
          </section>

          {/* Social Relationships */}
          <RelationshipsPanel
            agent={agent}
            agents={agentsQuery.data || []}
            relationships={relationshipsQuery.data || []}
          />
        </aside>
      </div>
    </AppShell>
  );
}


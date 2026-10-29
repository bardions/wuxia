"use client";

import React, { useState } from "react";
import Link from "next/link";
import { GitFork, LayoutGrid, RefreshCw, Shield, Sparkles, UserCheck, Users } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { LineageMap } from "@/components/agents/lineage-map";
import { PersonCard } from "@/components/agents/person-card";
import { getPeopleRosterViewModel } from "@/components/agents/people-view-model";
import { ChronicleSection } from "@/components/chronicles/chronicle-section";
import { useAgents, useEvents, usePlayer, useRelationshipHistory, useTerms } from "@/lib/hooks";
import { evaluateMilestones, getSectDay } from "@/lib/early-game";

export default function AgentsPage() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const sectDay = getSectDay(sect);
  const events = useEvents(sect?.id);
  const agents = useAgents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);
  const terms = useTerms(sect?.id);

  const milestoneState = evaluateMilestones({
    sect,
    events: events.data || [],
    relationships: relationships.data || [],
  });

  const [viewMode, setViewMode] = useState<"roster" | "lineage">("roster");

  const allAgents = agents.data || [];
  const roster = getPeopleRosterViewModel({
    agents: allAgents,
    events: events.data || [],
    relationships: relationships.data || [],
    terms: terms.table,
  });
  const leaders = roster.leaders;
  const disciples = roster.disciples;

  return (
    <AppShell
      headerTitle={terms.format("{disciple:title,plural} & {elder:title,plural}")}
      headerSubtitle={terms.format("Those Who Carry the {community_kind:title}")}
    >
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-4">
          <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
            <Users className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Those who remain</p>
            <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">{terms.format("People of the {community_kind:title}")}</h1>
            <p className="mt-1 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)]">
              {terms.format("The {community_kind} is carried by people: their loyalties, memories, ambitions, and lineage transmissions.")}
            </p>
          </div>
        </div>

        {/* Bonds and lineage arrive inside People upon first relationship milestone or day 3 */}
        {milestoneState.hasFirstRelationship && <div className="flex items-center rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-1 shrink-0 self-start sm:self-auto">
          <button
            type="button"
            onClick={() => setViewMode("roster")}
            className={`flex min-h-11 items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold transition-all ${
              viewMode === "roster"
                ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] shadow-sm"
                : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
            }`}
          >
            <LayoutGrid className="h-3.5 w-3.5" />
            <span>People</span>
          </button>
          <button
            type="button"
            onClick={() => setViewMode("lineage")}
            className={`flex min-h-11 items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold transition-all ${
              viewMode === "lineage"
                ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] shadow-sm"
                : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
            }`}
          >
            <GitFork className="h-3.5 w-3.5" />
            <span>Lineage Tree</span>
          </button>
        </div>}
      </div>

      {agents.isPending && !agents.data && (
        <p role="status" className="mb-6 text-sm text-[var(--text-secondary)]">Loading the sect roster…</p>
      )}
      {agents.isError && (
        <div role="alert" className="mb-6 rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
          <p>People could not be loaded{agents.data?.length ? "; showing the last available roster." : "."}</p>
          <button type="button" onClick={() => void agents.refetch()} className="mt-2 inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">
            <RefreshCw className="h-4 w-4" /> Retry
          </button>
        </div>
      )}
      {(events.isError || relationships.isError) && (
        <div role="alert" className="mb-6 space-y-2 rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
          {events.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Recorded behavior could not be refreshed{events.data?.length ? "; showing available event details." : "."}</p><button type="button" onClick={() => void events.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry events</button></div>}
          {relationships.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Relationship continuity could not be refreshed{relationships.data?.length ? "; showing available relationship details." : "."}</p><button type="button" onClick={() => void relationships.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry relationships</button></div>}
        </div>
      )}

      {viewMode === "lineage" ? (
        agents.isPending && !agents.data ? (
          <p role="status" className="text-sm text-[var(--text-secondary)]">Loading the lineage roster…</p>
        ) : agents.isError && !agents.data?.length ? (
          <p className="text-sm text-[var(--text-secondary)]">The lineage view is unavailable until the roster can be read.</p>
        ) : (
          <LineageMap
            agents={allAgents}
            relationships={relationships.data || []}
            sectName={sect?.name}
          />
        )
      ) : (
        <div className="space-y-8">
          {/* 1. Pinned Leadership Sanctum */}
          {leaders.length > 0 && (
            <ChronicleSection eyebrow="Who holds the sect together" title={`Founders & Elders (${leaders.length})`}>
              <div className="grid gap-4 sm:grid-cols-2">
                  {leaders.map((person) => (
                  <PersonCard key={person.agent.id} model={person} />
                ))}
              </div>
            </ChronicleSection>
          )}

          {/* 2. Disciples of the Hall */}
          <ChronicleSection eyebrow="Who will inherit it" title={`${terms.format("The {disciple:title,plural}")} (${disciples.length})`}>
            <div className="grid gap-4 sm:grid-cols-2">
              {disciples.length > 0 ? (
                disciples.map((person) => (
                  <PersonCard key={person.agent.id} model={person} />
                ))
              ) : allAgents.length === 0 && !agents.isPending && !agents.isError ? (
                <div className="col-span-2 rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-xs text-[var(--text-muted)]">
                  No disciples found in this sect record.
                </div>
              ) : null}
            </div>
          </ChronicleSection>
        </div>
      )}
    </AppShell>
  );
}

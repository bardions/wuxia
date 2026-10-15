"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ChevronRight, Crown, GitFork, LayoutGrid, RefreshCw, Shield, Sparkles, UserCheck, Users } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { LineageMap } from "@/components/agents/lineage-map";
import { ChronicleSection } from "@/components/chronicles/chronicle-section";
import { StoryStatus } from "@/components/chronicles/story-status";
import { useAgents, useEvents, usePlayer, useRelationshipHistory, useTerms } from "@/lib/hooks";
import type { TermTable } from "@/lib/terms";
import type { Agent, Event, RelationshipHistoryEntry } from "@/lib/types";
import { evaluateMilestones, getSectDay } from "@/lib/early-game";
import { deriveAgentRole, deriveAgentVignette, deriveRelationshipMeaning } from "@/lib/agent-identity";

function titleCase(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function isLeader(agent: Agent): boolean {
  const role = deriveAgentRole(agent);
  return role.isMaster || role.isElder;
}

function getRoleLabel(agent: Agent, terms?: Partial<TermTable>): string {
  return deriveAgentRole(agent, terms).label;
}

function AgentCard({
  agent,
  leader,
  latestEvent,
  latestRelationship,
  relatedAgentName,
  terms,
}: {
  agent: Agent;
  leader?: boolean;
  latestEvent?: Event;
  latestRelationship?: RelationshipHistoryEntry;
  relatedAgentName?: string;
  terms?: Partial<TermTable>;
}) {
  const roleLabel = getRoleLabel(agent, terms);
  const vignette = deriveAgentVignette(agent);
  const eventContext = latestEvent?.context || {};
  const observedBehavior =
    [eventContext.what_changed, eventContext.consequence, eventContext.scene].find(
      (value): value is string => typeof value === "string" && value.trim().length > 0,
    ) || vignette.summary;
  const unresolvedHook = [eventContext.future_hook, eventContext.next_question, eventContext.story_hook].find(
    (value): value is string => typeof value === "string" && value.trim().length > 0,
  );
  const relationshipMeaning = latestRelationship
    ? deriveRelationshipMeaning(latestRelationship)
    : undefined;
  const sourceEventId = latestEvent?.id;

  return (
    <article className={`group flex flex-col justify-between rounded-xl border p-5 transition-all ${
        leader
          ? "border-[rgba(217,160,91,0.4)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(28,24,18,0.9))] shadow-md hover:border-[var(--gold)] hover:bg-[var(--surface-raised)]"
          : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--jade)] hover:bg-[var(--surface-raised)]"
      }`}>
      <Link href={`/agents/${agent.id}`} className="block focus-visible:outline-none">
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div
              className={`grid h-12 w-12 shrink-0 place-items-center rounded-full font-serif text-lg font-semibold border ${
                leader
                  ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] border-[var(--gold)]"
                  : "bg-[var(--surface-selected)] text-[var(--jade)] border-[rgba(118,170,152,0.2)]"
              }`}
            >
              {agent.name.slice(0, 1)}
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <p className="truncate font-serif text-lg font-semibold text-[var(--text-primary)] group-hover:text-[var(--jade)] transition-colors">
                  {agent.name}
                </p>
                {leader && (
                  <span className="inline-flex items-center gap-1 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
                    <Crown className="h-2.5 w-2.5" />
                    {roleLabel}
                  </span>
                )}
              </div>
              <p className="text-xs text-[var(--text-muted)] mt-0.5">
                Realm: <span className="text-[var(--jade)] font-medium">{agent.cultivation_stage}</span>
              </p>
            </div>
          </div>
          <ChevronRight className="h-4 w-4 text-[var(--text-muted)] transition-transform group-hover:translate-x-1 group-hover:text-[var(--jade)] shrink-0 mt-1" />
        </div>
      </div>

      <div className="mt-5 border-t border-[var(--border-subtle)] pt-3 space-y-1.5 text-xs text-[var(--text-secondary)]">
        {observedBehavior && <p className="font-medium text-[var(--text-primary)]">{observedBehavior}</p>}
        {vignette.openingLine && (
          <p className="font-serif italic leading-relaxed text-[var(--text-muted)]">
            &ldquo;{vignette.openingLine}&rdquo;
          </p>
        )}
        {unresolvedHook && (
          <p className="border-l-2 border-[var(--gold)] pl-2 font-serif italic text-[var(--text-secondary)]">
            {unresolvedHook}
          </p>
        )}
      </div>
      </Link>
      {latestRelationship && (
        <div className="mt-3 border-t border-[var(--border-subtle)] pt-3">
          <StoryStatus
            label={relationshipMeaning?.directionLabel || "Relationship recorded"}
            tone={relationshipMeaning?.directionTone === "negative" ? "caution" : relationshipMeaning?.directionTone || "neutral"}
          />
          <p className="mt-1 text-xs font-semibold text-[var(--text-primary)]">
            {relatedAgentName || "Another cultivator"}: {titleCase(latestRelationship.old_type)} to {titleCase(latestRelationship.new_type)}
          </p>
          <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">{latestRelationship.story_hook}</p>
        </div>
      )}
      {sourceEventId && (
        <Link
          href={`/story-chains/${sourceEventId}`}
          className="mt-4 inline-flex min-h-10 items-center gap-1 text-[11px] font-semibold text-[var(--jade)] hover:underline"
        >
          <span>Read the source thread</span>
          <ChevronRight className="h-3 w-3" />
        </Link>
      )}
    </article>
  );
}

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
  const leaders = allAgents.filter(isLeader);
  const disciples = allAgents.filter((a) => !isLeader(a));
  const latestEventByAgent = new Map<string, Event>();
  for (const event of events.data || []) {
    for (const participant of event.participants || []) {
      const existing = latestEventByAgent.get(participant.agent_id);
      if (!existing || new Date(event.occurred_at).getTime() > new Date(existing.occurred_at).getTime()) {
        latestEventByAgent.set(participant.agent_id, event);
      }
    }
  }
  const latestRelationshipByAgent = new Map<string, RelationshipHistoryEntry>();
  for (const relationship of relationships.data || []) {
    for (const agentId of [relationship.source_agent_id, relationship.target_agent_id]) {
      const existing = latestRelationshipByAgent.get(agentId);
      if (!existing || new Date(relationship.occurred_at).getTime() > new Date(existing.occurred_at).getTime()) {
        latestRelationshipByAgent.set(agentId, relationship);
      }
    }
  }
  const getLatestRelationshipProps = (agent: Agent) => {
    const relationship = latestRelationshipByAgent.get(agent.id);
    const otherAgentId = relationship
      ? relationship.source_agent_id === agent.id
        ? relationship.target_agent_id
        : relationship.source_agent_id
      : undefined;
    return {
      latestRelationship: relationship,
      relatedAgentName: allAgents.find((candidate) => candidate.id === otherAgentId)?.name,
    };
  };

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
                  {leaders.map((agent) => (
                  <AgentCard key={agent.id} agent={agent} leader terms={terms.table} latestEvent={latestEventByAgent.get(agent.id)} {...getLatestRelationshipProps(agent)} />
                ))}
              </div>
            </ChronicleSection>
          )}

          {/* 2. Disciples of the Hall */}
          <ChronicleSection eyebrow="Who will inherit it" title={`${terms.format("The {disciple:title,plural}")} (${disciples.length})`}>
            <div className="grid gap-4 sm:grid-cols-2">
              {disciples.length > 0 ? (
                disciples.map((agent) => (
                  <AgentCard key={agent.id} agent={agent} terms={terms.table} latestEvent={latestEventByAgent.get(agent.id)} {...getLatestRelationshipProps(agent)} />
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

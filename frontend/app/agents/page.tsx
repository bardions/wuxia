"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ChevronRight, Crown, GitFork, LayoutGrid, Shield, Sparkles, UserCheck, Users } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { LineageMap } from "@/components/agents/lineage-map";
import { useAgents, usePlayer, useRelationshipHistory } from "@/lib/hooks";
import type { Agent } from "@/lib/types";

function isLeader(agent: Agent): boolean {
  const role = (agent.traits?.[0] as any)?.role;
  if (role === "sect_master" || role === "founding_elder") return true;
  const name = agent.name.toLowerCase();
  return name.includes("elder") || name.includes("master");
}

function getRoleLabel(agent: Agent): string {
  const role = (agent.traits?.[0] as any)?.role;
  if (role === "sect_master") return "Sect Master";
  if (role === "founding_elder") return "Founding Elder";
  if (agent.name.toLowerCase().includes("master")) return "Sect Master";
  if (agent.name.toLowerCase().includes("elder")) return "Founding Elder";
  return "Disciple";
}

function AgentCard({ agent, leader }: { agent: Agent; leader?: boolean }) {
  const roleLabel = getRoleLabel(agent);

  return (
    <Link
      className={`group flex flex-col justify-between rounded-xl border p-5 transition-all active:scale-[0.99] ${
        leader
          ? "border-[rgba(217,160,91,0.4)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(28,24,18,0.9))] shadow-md hover:border-[var(--gold)] hover:bg-[var(--surface-raised)]"
          : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--jade)] hover:bg-[var(--surface-raised)]"
      }`}
      href={`/agents/${agent.id}`}
      key={agent.id}
    >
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

      <div className="mt-5 flex flex-wrap gap-2 text-xs text-[var(--text-secondary)] border-t border-[var(--border-subtle)] pt-3">
        <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px] font-mono">
          Loyalty {Math.round(agent.loyalty * 100)}%
        </span>
        <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px] font-mono">
          {agent.traits?.length || 0} traits
        </span>
        <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px] font-mono">
          {agent.goals?.length || 0} goals
        </span>
      </div>
    </Link>
  );
}

export default function AgentsPage() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const agents = useAgents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);

  const [viewMode, setViewMode] = useState<"roster" | "lineage">("roster");

  const allAgents = agents.data || [];
  const leaders = allAgents.filter(isLeader);
  const disciples = allAgents.filter((a) => !isLeader(a));

  return (
    <AppShell
      headerTitle="Disciples & Elders"
      headerSubtitle="Those Who Carry the Sect"
    >
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-4">
          <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
            <Users className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Those who remain</p>
            <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">People of the Sect</h1>
            <p className="mt-1 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)]">
              The sect is carried by people: their loyalties, memories, ambitions, and lineage transmissions.
            </p>
          </div>
        </div>

        {/* View Switcher: Roster Grid vs Lineage Tree */}
        <div className="flex items-center rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-1 shrink-0 self-start sm:self-auto">
          <button
            type="button"
            onClick={() => setViewMode("roster")}
            className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
              viewMode === "roster"
                ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] shadow-sm"
                : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
            }`}
          >
            <LayoutGrid className="h-3.5 w-3.5" />
            <span>Roster View</span>
          </button>
          <button
            type="button"
            onClick={() => setViewMode("lineage")}
            className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
              viewMode === "lineage"
                ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] shadow-sm"
                : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
            }`}
          >
            <GitFork className="h-3.5 w-3.5" />
            <span>Lineage Tree</span>
          </button>
        </div>
      </div>

      {viewMode === "lineage" ? (
        <LineageMap
          agents={allAgents}
          relationships={relationships.data || []}
          sectName={sect?.name}
        />
      ) : (
        <div className="space-y-8">
          {/* 1. Pinned Leadership Sanctum */}
          {leaders.length > 0 && (
            <section className="space-y-4">
              <div className="flex items-center gap-2 border-b border-[var(--border-subtle)] pb-2">
                <Crown className="h-4 w-4 text-[var(--gold)]" />
                <h2 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--gold)]">
                  Leadership Sanctum ({leaders.length})
                </h2>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                {leaders.map((agent) => (
                  <AgentCard key={agent.id} agent={agent} leader />
                ))}
              </div>
            </section>
          )}

          {/* 2. Disciples of the Hall */}
          <section className="space-y-4">
            <div className="flex items-center gap-2 border-b border-[var(--border-subtle)] pb-2">
              <Users className="h-4 w-4 text-[var(--jade)]" />
              <h2 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)]">
                Disciples of the Hall ({disciples.length})
              </h2>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              {disciples.length > 0 ? (
                disciples.map((agent) => (
                  <AgentCard key={agent.id} agent={agent} />
                ))
              ) : allAgents.length === 0 ? (
                <div className="col-span-2 rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-xs text-[var(--text-muted)]">
                  No disciples found in this sect record.
                </div>
              ) : null}
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}

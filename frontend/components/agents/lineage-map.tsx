"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  Award,
  ChevronRight,
  Compass,
  Crown,
  Flame,
  GitFork,
  Info,
  Layers,
  Mountain,
  Shield,
  Sparkles,
  Swords,
  UserCheck,
  Users,
  Zap,
} from "lucide-react";
import type { Agent, RelationshipHistoryEntry } from "@/lib/types";
import { deriveAgentRole, deriveAgentVignette } from "@/lib/agent-identity";
import { EventSourceLink } from "@/components/events/consequence-timeline";

interface LineageNode {
  agent: Agent;
  traditionLine: string;
  role: string;
}

interface RecordedMentorBond {
  mentor: Agent;
  disciple: Agent;
  source: RelationshipHistoryEntry;
}

interface LineageMapProps {
  agents: Agent[];
  relationships?: RelationshipHistoryEntry[];
  sectName?: string;
}

function deriveTradition(agent: Agent): string {
  const affinity = (agent.traits || []).find((trait: any) =>
    trait.latent_affinity && typeof trait.latent_affinity === "object"
  )?.latent_affinity as { category?: unknown; value?: unknown } | undefined;
  if (typeof affinity?.value !== "string" || !affinity.value.trim()) return "No path recorded";
  return `${affinity.value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase())} ${typeof affinity.category === "string" ? `${affinity.category} affinity` : "affinity"}`;
}

function getTraditionColor(tradition: string): { bg: string; text: string; border: string } {
  switch (tradition) {
    case "Sword Lineage":
      return { bg: "bg-[rgba(194,59,34,0.1)]", text: "text-[var(--cinnabar)]", border: "border-[rgba(194,59,34,0.3)]" };
    case "Scholar Lineage":
      return { bg: "bg-[rgba(118,170,152,0.15)]", text: "text-[var(--jade)]", border: "border-[rgba(118,170,152,0.3)]" };
    case "Alchemy Lineage":
      return { bg: "bg-[rgba(217,160,91,0.15)]", text: "text-[var(--gold)]", border: "border-[rgba(217,160,91,0.3)]" };
    case "Shadow Lineage":
      return { bg: "bg-[var(--surface-selected)]", text: "text-[var(--mist)]", border: "border-[var(--border-strong)]" };
    default:
      return { bg: "bg-[var(--surface-selected)]", text: "text-[var(--text-primary)]", border: "border-[var(--border-strong)]" };
  }
}

function getRoleInfo(agent: Agent): { title: string; isFounder: boolean; isElder: boolean } {
  const role = deriveAgentRole(agent);
  return { title: role.label, isFounder: role.isMaster || role.isElder, isElder: role.isElder };
}

export function LineageMap({ agents, relationships = [], sectName }: LineageMapProps) {
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [traditionFilter, setTraditionFilter] = useState<string>("all");

  if (!agents || agents.length === 0) {
    return (
      <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-8 text-center text-xs text-[var(--text-muted)]">
        No active disciples in the martial records.
      </div>
    );
  }

  const orderedAgents = [...agents].sort((left, right) => {
    const leftOrder = Number((left.traits || []).find((trait: any) => Number.isInteger(trait.founding_order))?.founding_order ?? Number.MAX_SAFE_INTEGER);
    const rightOrder = Number((right.traits || []).find((trait: any) => Number.isInteger(trait.founding_order))?.founding_order ?? Number.MAX_SAFE_INTEGER);
    return leftOrder - rightOrder || left.name.localeCompare(right.name);
  });
  const nodes: LineageNode[] = orderedAgents.map((agent) => ({
    agent,
    traditionLine: deriveTradition(agent),
    role: getRoleInfo(agent).title,
  }));
  const nodeById = new Map(nodes.map((node) => [node.agent.id, node]));
  const latestByPair = new Map<string, RelationshipHistoryEntry>();
  for (const change of [...relationships].sort((left, right) =>
    new Date(left.occurred_at).getTime() - new Date(right.occurred_at).getTime()
  )) {
    latestByPair.set(`${change.source_agent_id}:${change.target_agent_id}`, change);
  }
  const bondByDisciple = new Map<string, RecordedMentorBond>();
  for (const change of latestByPair.values()) {
    let mentorId: string | undefined;
    let discipleId: string | undefined;
    if (change.new_type.toLowerCase() === "disciple") {
      discipleId = change.source_agent_id;
      mentorId = change.target_agent_id;
    } else if (change.new_type.toLowerCase() === "mentor") {
      mentorId = change.source_agent_id;
      discipleId = change.target_agent_id;
    }
    const mentor = mentorId ? nodeById.get(mentorId)?.agent : undefined;
    const disciple = discipleId ? nodeById.get(discipleId)?.agent : undefined;
    if (!mentor || !disciple) continue;
    const existing = bondByDisciple.get(disciple.id);
    if (!existing || new Date(change.occurred_at) > new Date(existing.source.occurred_at)) {
      bondByDisciple.set(disciple.id, { mentor, disciple, source: change });
    }
  }
  const mentorBonds = [...bondByDisciple.values()];
  const bondedDiscipleIds = new Set(mentorBonds.map((bond) => bond.disciple.id));
  const unassignedDisciples = nodes.filter((node) =>
    !getRoleInfo(node.agent).isElder && !bondedDiscipleIds.has(node.agent.id)
  );
  const selectedAgent = agents.find((a) => a.id === selectedAgentId) || orderedAgents[0];
  const selectedTradition = deriveTradition(selectedAgent);
  const selectedTraditionColor = getTraditionColor(selectedTradition);
  const selectedRole = getRoleInfo(selectedAgent);
  const selectedVignette = deriveAgentVignette(selectedAgent);

  const allTraditions = Array.from(new Set(nodes.map((node) => node.traditionLine)));

  return (
    <div className="space-y-6">
      {/* Top Controls: Filter by Martial Tradition */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-4">
        <div className="flex items-center gap-2">
          <GitFork className="h-4 w-4 text-[var(--gold)]" />
          <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
            Founding Cast &amp; Recorded Mentor Bonds
          </h3>
        </div>

        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
          <button
            type="button"
            onClick={() => setTraditionFilter("all")}
            className={`rounded-full border px-3 py-1 text-xs transition-all ${
              traditionFilter === "all"
                ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] text-[var(--gold)] font-medium"
                : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
            }`}
          >
            All Traditions ({agents.length})
          </button>
          {allTraditions.map((trad) => {
            const count = agents.filter((a) => deriveTradition(a) === trad).length;
            return (
              <button
                type="button"
                key={trad}
                onClick={() => setTraditionFilter(trad)}
                className={`rounded-full border px-3 py-1 text-xs transition-all whitespace-nowrap ${
                  traditionFilter === trad
                    ? "border-[var(--jade)] bg-[rgba(118,170,152,0.2)] text-[var(--jade)] font-medium"
                    : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
                }`}
              >
                {trad} ({count})
              </button>
            );
          })}
        </div>
      </div>

      {/* Cast and recorded mentorship are separate so role does not imply a bond. */}
      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        {/* Founding cast and explicit relationship history */}
        <div className="overflow-x-auto rounded-2xl border border-[var(--border-subtle)] bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[rgba(217,160,91,0.06)] via-[var(--surface)] to-[var(--background)] p-6 shadow-inner">
          <div className="space-y-6">
            <section aria-label="Founding cast">
              <h4 className="mb-3 font-mono text-[10px] font-bold uppercase tracking-widest text-[var(--gold)]">People in the record</h4>
              <div className="flex flex-wrap gap-3">
                {nodes.filter((node) => traditionFilter === "all" || node.traditionLine === traditionFilter).map((node) => (
                  <NodeCard key={node.agent.id} node={node} isSelected={selectedAgentId === node.agent.id} onSelect={() => setSelectedAgentId(node.agent.id)} />
                ))}
              </div>
            </section>
            <section className="border-t border-[var(--border-subtle)] pt-5">
              <h4 className="mb-3 font-mono text-[10px] font-bold uppercase tracking-widest text-[var(--jade)]">Mentor bonds in recorded history</h4>
              {mentorBonds.length ? (
                <ul className="space-y-3">
                  {mentorBonds.map(({ mentor, disciple, source }) => (
                    <li key={`${mentor.id}:${disciple.id}`} className="flex flex-wrap items-center gap-2 text-sm">
                      <button type="button" onClick={() => setSelectedAgentId(mentor.id)} className="min-h-10 font-serif font-semibold text-[var(--text-primary)] hover:text-[var(--jade)]">{mentor.name}</button>
                      <ChevronRight aria-label="mentors" className="h-4 w-4 text-[var(--text-muted)]" />
                      <button type="button" onClick={() => setSelectedAgentId(disciple.id)} className="min-h-10 font-serif font-semibold text-[var(--text-primary)] hover:text-[var(--jade)]">{disciple.name}</button>
                      <span className="text-xs text-[var(--text-secondary)]">{source.story_hook}</span>
                      <EventSourceLink eventId={source.relationship_event_id}>Bond source</EventSourceLink>
                    </li>
                  ))}
                </ul>
              ) : <p className="text-xs text-[var(--text-secondary)]">No explicit mentor bond is recorded yet.</p>}
              {unassignedDisciples.length > 0 && (
                <p className="mt-3 text-xs text-[var(--text-muted)]">No mentor is assigned in the record for: {unassignedDisciples.map((node) => node.agent.name).join(", ")}.</p>
              )}
            </section>
          </div>
        </div>

        {/* Selected Member Dossier Inspector */}
        <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-4 shadow-sm flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex items-start justify-between border-b border-[var(--border-subtle)] pb-3">
              <div>
                <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[9px] font-mono font-bold uppercase ${selectedTraditionColor.bg} ${selectedTraditionColor.text} ${selectedTraditionColor.border}`}>
                  {selectedTradition}
                </span>
                <h4 className="mt-1.5 font-serif text-lg font-bold text-[var(--text-primary)]">
                  {selectedAgent.name}
                </h4>
                <p className="text-xs text-[var(--text-muted)] font-mono">
                  {selectedRole.title} • {selectedAgent.cultivation_stage}
                </p>
              </div>

              <div className={`grid h-10 w-10 shrink-0 place-items-center rounded-full font-serif font-bold text-base border ${
                selectedRole.isFounder
                  ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] border-[var(--gold)]"
                  : "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] border-[var(--jade)]"
              }`}>
                {selectedAgent.name.slice(0, 1)}
              </div>
            </div>

            {/* Character Vignette Quote & Dilemma */}
            {selectedVignette.openingLine && (
              <blockquote className="rounded-lg border border-[var(--border-subtle)] bg-[rgba(118,170,152,0.08)] p-3 font-serif text-xs italic leading-relaxed text-[var(--text-primary)]">
                &ldquo;{selectedVignette.openingLine}&rdquo;
              </blockquote>
            )}

            <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs space-y-1">
              <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--gold)] block">
                Personal Dilemma
              </span>
              <p className="text-[var(--text-secondary)] leading-relaxed">
                {selectedVignette.dilemma}
              </p>
            </div>

            {/* Cultivation & Loyalty Stats */}
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5">
                <span className="text-[10px] uppercase font-mono text-[var(--text-muted)] block">Loyalty</span>
                <span className="font-mono text-sm font-bold text-[var(--jade)]">
                  {Math.round(selectedAgent.loyalty * 100)}%
                </span>
              </div>
              <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5">
                <span className="text-[10px] uppercase font-mono text-[var(--text-muted)] block">Qi Affinity</span>
                <span className="font-mono text-sm font-bold text-[var(--gold)]">
                  {Math.round(selectedAgent.qi_affinity * 100)}%
                </span>
              </div>
            </div>

            {/* Traits & Martial Paths */}
            {selectedAgent.traits && selectedAgent.traits.length > 0 && (
              <div className="space-y-1.5">
                <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Active Martial Traits
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {selectedAgent.traits.map((t: any, i: number) => (
                    <span
                      key={i}
                      className="rounded bg-[var(--surface-selected)] px-2 py-0.5 font-mono text-[11px] text-[var(--text-secondary)] border border-[var(--border-strong)]"
                    >
                      {t.name || t.kind || "Cultivator Trait"}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Ambitions & Goals */}
            {selectedAgent.goals && selectedAgent.goals.length > 0 && (
              <div className="space-y-1.5">
                <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Daoist Aspirations
                </span>
                <ul className="space-y-1 text-xs text-[var(--text-secondary)]">
                  {selectedAgent.goals.map((g: any, i: number) => (
                    <li key={i} className="flex items-start gap-1.5">
                      <Sparkles className="h-3 w-3 text-[var(--gold)] shrink-0 mt-0.5" />
                      <span>{g.description || g.name || "Pursue higher enlightenment"}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <Link
            href={`/agents/${selectedAgent.id}`}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-[rgba(118,170,152,0.15)] border border-[var(--jade)] px-4 py-2 text-xs font-semibold text-[var(--jade)] hover:bg-[rgba(118,170,152,0.25)] transition-colors active:scale-95"
          >
            <span>Inspect Full Dossier</span>
            <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
}

function NodeCard({
  node,
  isSelected,
  onSelect,
  isCompact = false,
  isFilteredOut = false,
}: {
  node: LineageNode;
  isSelected: boolean;
  onSelect: () => void;
  isCompact?: boolean;
  isFilteredOut?: boolean;
}) {
  const { agent, role, traditionLine } = node;
  const isMaster = role === "Sect Master";
  const isElder = role === "Founding Elder";
  const traditionColor = getTraditionColor(traditionLine);

  return (
    <button
      type="button"
      onClick={onSelect}
      className={`group relative rounded-xl border text-left transition-all active:scale-95 ${
        isCompact ? "p-3 w-40" : "p-4 w-52"
      } ${
        isSelected
          ? "border-[var(--gold)] bg-[var(--surface-raised)] ring-2 ring-[var(--gold)] shadow-lg"
          : isMaster
          ? "ink-surface border-[rgba(217,160,91,0.4)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(28,24,18,0.9))] shadow-md hover:border-[var(--gold)]"
          : isElder
          ? "border-[rgba(118,170,152,0.4)] bg-[var(--surface)] hover:border-[var(--jade)]"
          : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--border-strong)]"
      } ${isFilteredOut ? "opacity-30 grayscale" : "opacity-100"}`}
    >
      <div className="flex items-center gap-2.5">
        <div
          className={`grid shrink-0 place-items-center rounded-full font-serif font-bold border ${
            isCompact ? "h-8 w-8 text-xs" : "h-10 w-10 text-sm"
          } ${
            isMaster
              ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] border-[var(--gold)]"
              : isElder
              ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] border-[var(--jade)]"
              : "bg-[var(--surface-selected)] text-[var(--text-primary)] border-[var(--border-strong)]"
          }`}
        >
          {agent.name.slice(0, 1)}
        </div>

        <div className="min-w-0 flex-1">
          <p className="truncate font-serif text-xs font-bold text-[var(--text-primary)] group-hover:text-[var(--gold)]">
            {agent.name}
          </p>
          <p className="truncate text-[10px] text-[var(--text-muted)] font-mono">
            {agent.cultivation_stage}
          </p>
        </div>
      </div>

      <div className="mt-2.5 flex items-center justify-between border-t border-[var(--border-subtle)] pt-1.5 text-[9px] font-mono">
        <span className={`${traditionColor.text} truncate`}>{traditionLine}</span>
        <span className="text-[var(--text-muted)]">{Math.round(agent.loyalty * 100)}% Loy</span>
      </div>
    </button>
  );
}

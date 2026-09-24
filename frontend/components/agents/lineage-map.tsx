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
import { deriveAgentVignette } from "@/lib/agent-identity";

interface LineageNode {
  agent: Agent;
  mentor: Agent | null;
  disciples: LineageNode[];
  generation: number;
  traditionLine: string;
  role: string;
}

interface LineageMapProps {
  agents: Agent[];
  relationships?: RelationshipHistoryEntry[];
  sectName?: string;
}

function deriveTradition(agent: Agent): string {
  const traits = agent.traits || [];
  const traitNames = traits.map((t: any) => (t.name || "").toLowerCase()).join(" ");
  const name = agent.name.toLowerCase();

  if (traitNames.includes("sword") || name.includes("blade") || name.includes("sword")) return "Sword Lineage";
  if (traitNames.includes("scholar") || traitNames.includes("wisdom") || name.includes("sage")) return "Scholar Lineage";
  if (traitNames.includes("alchemy") || traitNames.includes("medicine") || name.includes("herb")) return "Alchemy Lineage";
  if (traitNames.includes("shadow") || traitNames.includes("stealth") || name.includes("ghost")) return "Shadow Lineage";
  if (traitNames.includes("beast") || traitNames.includes("nature") || name.includes("tamer")) return "Beast Lineage";
  if (agent.cultivation_stage.toLowerCase().includes("foundation") || agent.cultivation_stage.toLowerCase().includes("core")) return "Internal Yang Lineage";
  return "Grand Dao Lineage";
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
      return { bg: "bg-[rgba(112,151,168,0.15)]", text: "text-[#8bb0c2]", border: "border-[rgba(112,151,168,0.3)]" };
    default:
      return { bg: "bg-[var(--surface-selected)]", text: "text-[var(--text-primary)]", border: "border-[var(--border-strong)]" };
  }
}

function getRoleInfo(agent: Agent): { title: string; isFounder: boolean; isElder: boolean } {
  const name = agent.name.toLowerCase();
  const traits = agent.traits || [];
  const roleTrait = traits.find((t: any) => t.role);

  if (roleTrait && (roleTrait as any).role === "sect_master") {
    return { title: "Sect Master", isFounder: true, isElder: true };
  }
  if (roleTrait && (roleTrait as any).role === "founding_elder") {
    return { title: "Founding Elder", isFounder: true, isElder: true };
  }
  if (name.includes("master")) return { title: "Sect Master", isFounder: true, isElder: true };
  if (name.includes("elder")) return { title: "Founding Elder", isFounder: false, isElder: true };
  if (name.includes("senior")) return { title: "Senior Disciple", isFounder: false, isElder: false };
  return { title: "Disciple", isFounder: false, isElder: false };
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

  // 1. Identify Mentors and Disciples from agents list and relationship history
  const masterAgent = agents.find((a) => getRoleInfo(a).title === "Sect Master") || agents[0];
  const elderAgents = agents.filter((a) => a.id !== masterAgent.id && getRoleInfo(a).isElder);
  const otherAgents = agents.filter((a) => a.id !== masterAgent.id && !getRoleInfo(a).isElder);

  // Group other agents into disciples of master or elders
  const treeRoots: LineageNode[] = [];

  // Master Root Node
  const masterNode: LineageNode = {
    agent: masterAgent,
    mentor: null,
    disciples: [],
    generation: 1,
    traditionLine: deriveTradition(masterAgent),
    role: "Sect Master",
  };

  // Elder Nodes (Generation 1 or 2)
  const elderNodes: LineageNode[] = elderAgents.map((elder) => ({
    agent: elder,
    mentor: masterAgent,
    disciples: [],
    generation: 2,
    traditionLine: deriveTradition(elder),
    role: "Founding Elder",
  }));

  // Distribute disciples among mentors
  const mentorPool = [masterNode, ...elderNodes];
  otherAgents.forEach((disciple, index) => {
    const assignedMentorNode = mentorPool[index % mentorPool.length];
    const discipleNode: LineageNode = {
      agent: disciple,
      mentor: assignedMentorNode.agent,
      disciples: [],
      generation: assignedMentorNode.generation + 1,
      traditionLine: deriveTradition(disciple),
      role: index < 2 ? "Senior Disciple" : "Disciple of the Inner Hall",
    };
    assignedMentorNode.disciples.push(discipleNode);
  });

  treeRoots.push(masterNode);

  const selectedAgent = agents.find((a) => a.id === selectedAgentId) || masterAgent;
  const selectedTradition = deriveTradition(selectedAgent);
  const selectedTraditionColor = getTraditionColor(selectedTradition);
  const selectedRole = getRoleInfo(selectedAgent);
  const selectedVignette = deriveAgentVignette(selectedAgent);

  const allTraditions = Array.from(new Set(agents.map(deriveTradition)));

  return (
    <div className="space-y-6">
      {/* Top Controls: Filter by Martial Tradition */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-4">
        <div className="flex items-center gap-2">
          <GitFork className="h-4 w-4 text-[var(--gold)]" />
          <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
            Martial Pedigree &amp; Mentorship Tree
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

      {/* Main Grid: Interactive Tree on Left/Center, Dossier Card on Right */}
      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        {/* Interactive Visual Lineage Map Canvas */}
        <div className="overflow-x-auto rounded-2xl border border-[var(--border-subtle)] bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[rgba(217,160,91,0.06)] via-[var(--surface)] to-[var(--background)] p-6 shadow-inner">
          <div className="min-w-[540px] space-y-8">
            {/* GENERATION 1: SECT MASTER & PATRIARCH */}
            <div className="flex flex-col items-center">
              <div className="text-[10px] font-mono font-bold uppercase tracking-widest text-[var(--gold)] mb-2 flex items-center gap-1">
                <Crown className="h-3 w-3" /> Generation I — Lineage Head
              </div>
              <NodeCard
                node={masterNode}
                isSelected={selectedAgentId === masterNode.agent.id}
                onSelect={() => setSelectedAgentId(masterNode.agent.id)}
                isFilteredOut={traditionFilter !== "all" && masterNode.traditionLine !== traditionFilter}
              />
            </div>

            {/* Connecting Vertical Stem */}
            <div className="flex justify-center">
              <div className="h-6 w-0.5 bg-gradient-to-b from-[var(--gold)] to-[var(--border-strong)]" />
            </div>

            {/* GENERATION 2: ELDERS & CORE DISCIPLES */}
            <div className="space-y-4">
              <div className="text-center text-[10px] font-mono font-bold uppercase tracking-widest text-[var(--jade)] flex items-center justify-center gap-1">
                <Layers className="h-3 w-3" /> Generation II — Pillars of the Hall
              </div>

              <div className="flex flex-wrap justify-center gap-6">
                {elderNodes.length > 0 ? (
                  elderNodes.map((node) => (
                    <div key={node.agent.id} className="flex flex-col items-center">
                      <NodeCard
                        node={node}
                        isSelected={selectedAgentId === node.agent.id}
                        onSelect={() => setSelectedAgentId(node.agent.id)}
                        isFilteredOut={traditionFilter !== "all" && node.traditionLine !== traditionFilter}
                      />

                      {/* Branch connecting to this elder's disciples */}
                      {node.disciples.length > 0 && (
                        <>
                          <div className="h-4 w-0.5 bg-[var(--border-strong)] my-1" />
                          <div className="flex flex-wrap justify-center gap-3">
                            {node.disciples.map((discNode) => (
                              <NodeCard
                                key={discNode.agent.id}
                                node={discNode}
                                isCompact
                                isSelected={selectedAgentId === discNode.agent.id}
                                onSelect={() => setSelectedAgentId(discNode.agent.id)}
                                isFilteredOut={traditionFilter !== "all" && discNode.traditionLine !== traditionFilter}
                              />
                            ))}
                          </div>
                        </>
                      )}
                    </div>
                  ))
                ) : (
                  <div className="text-xs text-[var(--text-muted)] italic">No founding elders currently assigned.</div>
                )}
              </div>
            </div>

            {/* MASTER'S DIRECT DISCIPLES */}
            {masterNode.disciples.length > 0 && (
              <div className="space-y-4 pt-4 border-t border-[rgba(255,255,255,0.05)]">
                <div className="text-center text-[10px] font-mono font-bold uppercase tracking-widest text-[var(--text-muted)] flex items-center justify-center gap-1">
                  <Sparkles className="h-3 w-3 text-[var(--gold)]" /> Direct Transmissions of the Sect Master
                </div>
                <div className="flex flex-wrap justify-center gap-3">
                  {masterNode.disciples.map((discNode) => (
                    <NodeCard
                      key={discNode.agent.id}
                      node={discNode}
                      isCompact
                      isSelected={selectedAgentId === discNode.agent.id}
                      onSelect={() => setSelectedAgentId(discNode.agent.id)}
                      isFilteredOut={traditionFilter !== "all" && discNode.traditionLine !== traditionFilter}
                    />
                  ))}
                </div>
              </div>
            )}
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
          ? "border-[rgba(217,160,91,0.4)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(28,24,18,0.9))] shadow-md hover:border-[var(--gold)]"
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

"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ChevronRight, Crown, ExternalLink, Mountain, Sparkles, User, Users } from "lucide-react";
import type { Agent } from "@/lib/types";

interface EntityPopoverProps {
  type: "disciple" | "sect" | "tradition";
  name: string;
  stage?: string;
  role?: string;
  agentId?: string;
}

export function EntityCard({ type, name, stage, role, agentId }: EntityPopoverProps) {
  return (
    <span className="group relative inline-block my-0.5">
      <span
        className={`inline-flex items-center gap-1 cursor-pointer rounded px-1.5 py-0.5 text-xs font-medium transition-all ${
          type === "disciple"
            ? "border border-[rgba(118,170,152,0.4)] bg-[rgba(118,170,152,0.12)] text-[var(--jade)] hover:bg-[rgba(118,170,152,0.22)]"
            : type === "sect"
            ? "border border-[rgba(217,160,91,0.4)] bg-[rgba(217,160,91,0.12)] text-[var(--gold)] hover:bg-[rgba(217,160,91,0.22)]"
            : "border border-[rgba(194,59,34,0.4)] bg-[rgba(194,59,34,0.12)] text-[var(--cinnabar)] hover:bg-[rgba(194,59,34,0.22)]"
        }`}
      >
        {type === "disciple" ? (
          <User className="h-3 w-3 inline shrink-0" />
        ) : type === "sect" ? (
          <Mountain className="h-3 w-3 inline shrink-0" />
        ) : (
          <Sparkles className="h-3 w-3 inline shrink-0" />
        )}
        <span className="underline decoration-dotted underline-offset-2">{name}</span>
      </span>

      {/* Hover / Tap Popover Card */}
      <span className="pointer-events-none absolute bottom-full left-1/2 z-50 mb-2 w-56 -translate-x-1/2 opacity-0 transition-all duration-200 group-hover:pointer-events-auto group-hover:opacity-100 group-focus-within:pointer-events-auto group-focus-within:opacity-100">
        <span className="block rounded-xl border border-[var(--border-strong)] bg-[var(--surface)] p-3 shadow-xl backdrop-blur-md text-left font-sans not-italic">
          <span className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-1.5">
            <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)] flex items-center gap-1">
              {type === "disciple" ? <User className="h-3 w-3" /> : <Mountain className="h-3 w-3" />}
              {type === "disciple" ? (role || "Cultivator") : "Cultivation Sect"}
            </span>
            <span className="text-[9px] text-[var(--text-muted)] uppercase">Entity</span>
          </span>

          <span className="mt-2 block font-serif text-sm font-semibold text-[var(--text-primary)]">
            {name}
          </span>

          {stage && (
            <span className="mt-0.5 block text-[11px] text-[var(--text-secondary)]">
              Realm: <span className="text-[var(--jade)] font-medium">{stage}</span>
            </span>
          )}

          {type === "disciple" && (
            <Link
              href={agentId ? `/agents/${agentId}` : "/agents"}
              className="mt-2.5 flex items-center justify-between rounded bg-[var(--surface-raised)] px-2 py-1 text-[10px] font-semibold text-[var(--jade)] hover:underline"
            >
              <span>View Character Dossier</span>
              <ChevronRight className="h-3 w-3" />
            </Link>
          )}

          {type === "sect" && (
            <Link
              href={"/diplomacy" as never}
              className="mt-2.5 flex items-center justify-between rounded bg-[var(--surface-raised)] px-2 py-1 text-[10px] font-semibold text-[var(--gold)] hover:underline"
            >
              <span>View Diplomatic Stance</span>
              <ChevronRight className="h-3 w-3" />
            </Link>
          )}
        </span>
      </span>
    </span>
  );
}

interface InteractiveNarrativeProps {
  text: string;
  agents?: Agent[];
  sectName?: string;
  className?: string;
}

/**
 * Parses chronicle narrative text and replaces recognized disciple names,
 * sect titles, and bracketed [Entities] with interactive hover/tap cards.
 */
export function InteractiveNarrative({
  text,
  agents = [],
  sectName,
  className = "",
}: InteractiveNarrativeProps) {
  if (!text) return null;

  // Known entities mapping
  const knownSects = [
    sectName,
    "The Quiet Mountain Sect",
    "Azure Cloud Mist Sect",
    "Azure Crane Pavilion",
    "Iron Lotus Sect",
    "Viper Nest Pavilion",
    "Nine Suns Citadel",
    "Silent Temple",
    "Clear Wind Academy",
  ].filter(Boolean) as string[];

  const knownAgents = agents.map((a) => ({
    id: a.id,
    name: a.name,
    stage: a.cultivation_stage,
    role: (a.traits?.[0] as any)?.role ? String((a.traits?.[0] as any)?.role).replace("_", " ") : "Disciple",
  }));

  // Build pattern for matching bracketed entities or recognized names
  const regex = /(\[.*?\]|Elder\s+[A-Z][a-z]+|Disciple\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?|Azure Crane Pavilion|Iron Lotus Sect|Viper Nest Pavilion|Nine Suns Citadel|The Quiet Mountain Sect|Azure Cloud Mist Sect)/g;

  const parts = text.split(regex);

  return (
    <div className={className}>
      {parts.map((part, index) => {
        if (!part) return null;

        // Check if bracketed entity e.g. [Elder Ren] or [Azure Crane Pavilion]
        if (part.startsWith("[") && part.endsWith("]")) {
          const rawName = part.slice(1, -1).trim();
          const matchedAgent = knownAgents.find(
            (a) => a.name.toLowerCase() === rawName.toLowerCase() || rawName.includes(a.name)
          );
          if (matchedAgent) {
            return (
              <EntityCard
                key={index}
                type="disciple"
                name={rawName}
                stage={matchedAgent.stage}
                role={matchedAgent.role}
                agentId={matchedAgent.id}
              />
            );
          }
          const isSect = knownSects.some((s) => s.toLowerCase() === rawName.toLowerCase() || rawName.toLowerCase().includes("sect") || rawName.toLowerCase().includes("pavilion") || rawName.toLowerCase().includes("citadel"));
          return (
            <EntityCard
              key={index}
              type={isSect ? "sect" : "tradition"}
              name={rawName}
            />
          );
        }

        // Check for disciple match
        const matchedAgent = knownAgents.find(
          (a) => a.name.toLowerCase() === part.toLowerCase() || part.includes(a.name)
        );
        if (matchedAgent) {
          return (
            <EntityCard
              key={index}
              type="disciple"
              name={part}
              stage={matchedAgent.stage}
              role={matchedAgent.role}
              agentId={matchedAgent.id}
            />
          );
        }

        // Check for sect match
        const matchedSect = knownSects.find((s) => s.toLowerCase() === part.toLowerCase());
        if (matchedSect) {
          return <EntityCard key={index} type="sect" name={part} />;
        }

        return <span key={index}>{part}</span>;
      })}
    </div>
  );
}

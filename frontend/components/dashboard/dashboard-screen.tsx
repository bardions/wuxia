"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Award,
  Bell,
  BookOpen,
  ChevronRight,
  Compass,
  Crown,
  Flame,
  History,
  Mountain,
  Scroll,
  Shield,
  Sparkles,
  Swords,
  TrendingUp,
  UserCheck,
  Users,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { NewPlayerGuide } from "@/components/onboarding/new-player-guide";
import { InteractiveNarrative } from "@/components/chronicles/interactive-narrative";
import {
  useAgents,
  useChronicles,
  useEvents,
  useNotifications,
  useNotificationSummary,
  usePlayer,
  useSectEvolution,
} from "@/lib/hooks";
import type { Agent } from "@/lib/types";

const formatDate = (value: string, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-US", options).format(new Date(value));

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function getReputationTier(prestige: number, tier: string): { title: string; subtitle: string; stars: number } {
  if (prestige > 500 || tier === "immortal") {
    return { title: "Legendary Immortal Sanctuary", subtitle: "Revered throughout the Nine Provinces", stars: 5 };
  }
  if (prestige > 250 || tier === "golden_core") {
    return { title: "Renowned Regional Sect", subtitle: "Respected by all provincial lords", stars: 4 };
  }
  if (prestige > 100 || tier === "foundation") {
    return { title: "Established Provincial Power", subtitle: "Feared and sought across the mountain passes", stars: 3 };
  }
  if (prestige > 30) {
    return { title: "Emerging Local Sect", subtitle: "Known in nearby villages and valleys", stars: 2 };
  }
  return { title: "Unknown Grotto", subtitle: "A cloistered mountain hermitage", stars: 1 };
}

function deriveKeyRole(agent: Agent): { title: string; isMaster: boolean; isElder: boolean } {
  const name = agent.name.toLowerCase();
  const traits = agent.traits || [];
  const roleTrait = traits.find((t: any) => t.role);
  if (roleTrait && (roleTrait as any).role === "sect_master") return { title: "Sect Master", isMaster: true, isElder: true };
  if (roleTrait && (roleTrait as any).role === "founding_elder") return { title: "Founding Elder", isMaster: false, isElder: true };
  if (name.includes("master")) return { title: "Sect Master", isMaster: true, isElder: true };
  if (name.includes("elder")) return { title: "Founding Elder", isMaster: false, isElder: true };
  return { title: "Disciple", isMaster: false, isElder: false };
}

export function DashboardScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const chronicles = useChronicles(sect?.id);
  const events = useEvents(sect?.id);
  const agents = useAgents(sect?.id);
  const evolution = useSectEvolution(sect?.id);

  const chronicle = chronicles.data?.[0];
  const allAgents = agents.data || [];

  const rawPrestige = (sect as any)?.momentum_lifetime_total || (sect as any)?.prestige || 45;
  const reputation = getReputationTier(rawPrestige, sect?.tier || "mortal");

  const momentumPercentage =
    sect && sect.momentum_cap > 0
      ? Math.round((sect.momentum_current / sect.momentum_cap) * 100)
      : 0;

  const sectIdentityName =
    evolution.data?.identity_summary?.identity_name ||
    evolution.data?.identity_summary?.composite_identity ||
    sect?.identity_summary?.identity_name ||
    "Emerging Daoist Lineage";

  const masterAgent = allAgents.find((a) => deriveKeyRole(a).isMaster) || allAgents[0];
  const elderAgents = allAgents.filter((a) => deriveKeyRole(a).isElder && a.id !== masterAgent?.id);
  const keyDisciples = allAgents.filter((a) => !deriveKeyRole(a).isElder).slice(0, 3);

  // Check if any mastery has converged for potential hall establishment
  const convergedMasteries = (evolution.data?.mastery_states || []).filter(
    (m) => m.score >= 35 || m.evolution_tier !== "individual"
  );

  return (
    <AppShell
      headerTitle={sect?.name || "The Living Sect"}
      headerSubtitle="The Grand Sanctum • Morning Dispatch"
    >
      {/* 1. Interactive New Player Guidance Banner */}
      <NewPlayerGuide
        sectName={sect?.name}
        hasChronicle={Boolean(chronicle)}
        momentumPercent={momentumPercentage}
      />

      {/* 2. TOP HERO: THE MORNING CHRONICLE DISPATCH */}
      <section className="mb-8 overflow-hidden rounded-2xl border-2 border-[rgba(217,160,91,0.35)] bg-[linear-gradient(135deg,rgba(22,26,28,0.98),rgba(16,20,22,0.98))] p-6 sm:p-8 shadow-xl">
        <div className="flex flex-col gap-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-3 py-1 text-[11px] font-mono font-bold uppercase tracking-widest text-[var(--gold)]">
                <BookOpen className="h-3.5 w-3.5" />
                <span>Today&apos;s Chronicle Record</span>
              </span>
              <span className="text-xs font-mono text-[var(--text-muted)]">
                {chronicle
                  ? formatDate(chronicle.generated_at, { month: "long", day: "numeric", year: "numeric" })
                  : "Recorded at Dawn"}
              </span>
            </div>

            <div className="flex items-center gap-2">
              <Link
                href="/chronicles"
                className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--text-primary)] hover:border-[var(--gold)] hover:text-[var(--gold)] transition-all active:scale-95"
              >
                <Scroll className="h-3.5 w-3.5" />
                <span>Open Reading Room</span>
                <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>

          {/* Chronicle Story Narrative */}
          <div className="space-y-4">
            <h1 className="font-serif text-2xl font-bold leading-tight sm:text-3xl lg:text-4xl text-[var(--text-primary)]">
              {chronicle ? "What Moved the Sect in the Living Mountains" : "Waiting Upon the Chronicler's Ink"}
            </h1>

            <div className="rounded-xl border border-[rgba(118,170,152,0.15)] bg-[rgba(118,170,152,0.04)] p-5 text-sm sm:text-base leading-relaxed text-[var(--text-primary)] font-serif italic">
              <InteractiveNarrative
                text={
                  chronicle?.narrative ||
                  "The morning mist clears over the mountain. Disciples have gathered before the incense burner to review today's forms and listen for news from the outer realm."
                }
                agents={allAgents}
                sectName={sect?.name}
                className="leading-relaxed"
              />
            </div>
          </div>

          {/* Quick Delta Human Pulse Footer */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border-subtle)] pt-4 text-xs font-mono">
            <div className="flex flex-wrap items-center gap-4 text-[var(--text-secondary)]">
              <span className="flex items-center gap-1.5">
                <Users className="h-3.5 w-3.5 text-[var(--jade)]" />
                <span>{allAgents.length} Cultivators in Harmony</span>
              </span>
              <span className="flex items-center gap-1.5">
                <Crown className="h-3.5 w-3.5 text-[var(--gold)]" />
                <span>Social Standing: <strong className="text-[var(--text-primary)]">{reputation.title}</strong></span>
              </span>
            </div>

            <Link
              href="/story-chains"
              className="text-[var(--jade)] hover:underline font-semibold flex items-center gap-1"
            >
              <span>Inspect Underlying Story Threads</span>
              <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>
      </section>

      {/* 3. MAIN 2-COLUMN HUB: CURRENT OPPORTUNITIES (LEFT) vs KEY PEOPLE (RIGHT) */}
      <div className="grid gap-8 lg:grid-cols-[1fr_360px]">
        {/* LEFT: THE SECT MANDATE & OPPORTUNITIES */}
        <div className="space-y-6">
          {/* Section Heading */}
          <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
            <div className="flex items-center gap-2">
              <Swords className="h-4 w-4 text-[var(--gold)]" />
              <h2 className="font-serif text-lg font-bold uppercase tracking-wider text-[var(--text-primary)]">
                The Sect Mandate &amp; Opportunities
              </h2>
            </div>
            <span className="font-mono text-xs text-[var(--jade)] font-bold">
              {momentumPercentage}% Attention Available
            </span>
          </div>

          {/* Emergent Hall Establishment Prompt (If converged under the hood) */}
          {convergedMasteries.length > 0 && (
            <div className="rounded-2xl border-2 border-[var(--gold)] bg-[linear-gradient(135deg,rgba(32,28,18,0.95),rgba(24,20,14,0.95))] p-5 shadow-lg space-y-3 animate-fadeIn">
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.2)] px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
                  <Sparkles className="h-3 w-3" /> Affinity Converged Under the Hood
                </span>
                <span className="text-xs font-mono text-[var(--gold)]">Sanctuary Emerged</span>
              </div>

              <div>
                <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Establish the {titleCase(convergedMasteries[0].kind)} Hall?
                </h3>
                <p className="text-xs text-[var(--text-secondary)] mt-1 leading-relaxed">
                  Your disciples&apos; repeated martial deeds have manifested a deep resonance with the {titleCase(convergedMasteries[0].kind)} Dao. You may formally charter this sanctuary, or choose to decline and preserve your sect&apos;s generalist hermitage.
                </p>
              </div>

              <div className="flex items-center gap-3 pt-2">
                <Link
                  href="/decisions"
                  className="rounded-lg bg-[var(--gold)] px-4 py-2 text-xs font-bold text-[var(--background)] shadow hover:bg-[#e5ae6c] transition-all active:scale-95"
                >
                  Establish Sanctuary Now
                </Link>
                <Link
                  href="/sect/evolution"
                  className="rounded-lg border border-[var(--border-strong)] bg-[var(--surface)] px-3 py-2 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                >
                  Inspect Lineage DNA
                </Link>
              </div>
            </div>
          )}

          {/* Active Mandate Cards */}
          <div className="grid gap-4 sm:grid-cols-2">
            {/* Opportunity 1: Ancient Ruins Expedition */}
            <div className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-all hover:border-[var(--jade)] shadow-sm">
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--cinnabar)]">
                    Expedition Crossing
                  </span>
                  <Compass className="h-4 w-4 text-[var(--cinnabar)]" />
                </div>
                <h4 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Wilderness Scouting
                </h4>
                <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                  Choose between <strong className="text-[var(--text-primary)]">Split Scouting Pairs</strong> for wider territory coverage or a <strong className="text-[var(--text-primary)]">Unified Cohort</strong> for safety against ambush.
                </p>
              </div>

              <div className="mt-4 border-t border-[var(--border-subtle)] pt-3">
                <Link
                  href="/decisions"
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--jade)] hover:underline"
                >
                  <span>Select Strategy</span>
                  <ChevronRight className="h-3 w-3" />
                </Link>
              </div>
            </div>

            {/* Opportunity 2: Martial Lineage Practice */}
            <div className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-all hover:border-[var(--gold)] shadow-sm">
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--gold)]">
                    Martial Guidance
                  </span>
                  <Swords className="h-4 w-4 text-[var(--gold)]" />
                </div>
                <h4 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Inner Hall Forms
                </h4>
                <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                  Direct the disciples toward intensive blade sparring or contemplative scripture research to shape emerging masteries.
                </p>
              </div>

              <div className="mt-4 border-t border-[var(--border-subtle)] pt-3">
                <Link
                  href="/decisions"
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--gold)] hover:underline"
                >
                  <span>Direct Forms</span>
                  <ChevronRight className="h-3 w-3" />
                </Link>
              </div>
            </div>
          </div>

          {/* Bottom Section: Sect Reputation & Emergent Essence */}
          <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 space-y-4 shadow-sm">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-3">
              <div>
                <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
                  Realm Social Standing
                </span>
                <h3 className="font-serif text-lg font-bold text-[var(--text-primary)]">
                  {reputation.title}
                </h3>
                <p className="text-xs text-[var(--text-muted)]">{reputation.subtitle}</p>
              </div>

              <div className="flex items-center gap-1 text-[var(--gold)]">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Sparkles
                    key={i}
                    className={`h-4 w-4 ${i < reputation.stars ? "text-[var(--gold)] fill-[var(--gold)]" : "text-[var(--border-strong)]"}`}
                  />
                ))}
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 text-xs">
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3">
                <span className="text-[10px] font-mono uppercase text-[var(--text-muted)] block">Emerging Sect DNA</span>
                <p className="font-serif font-bold text-sm text-[var(--text-primary)] mt-1">{sectIdentityName}</p>
                <p className="text-[11px] text-[var(--text-secondary)] mt-0.5 leading-snug">
                  Steered organically by your disciples&apos; daily exploits.
                </p>
              </div>

              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 flex flex-col justify-between">
                <div>
                  <span className="text-[10px] font-mono uppercase text-[var(--text-muted)] block">Provincial Standing</span>
                  <p className="font-mono text-sm font-bold text-[var(--jade)] mt-1">Tier: {titleCase(sect?.tier || "Mortal")}</p>
                </div>
                <Link
                  href="/sect/evolution"
                  className="text-[11px] text-[var(--gold)] hover:underline font-semibold mt-2 inline-block"
                >
                  Review Emergent Traditions →
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* RIGHT: KEY FIGURES REQUIRING GUIDANCE */}
        <aside className="space-y-6">
          <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-4 shadow-sm">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4 text-[var(--gold)]" />
                <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Key Figures of the Hall
                </h3>
              </div>
              <Link href="/agents" className="text-xs text-[var(--jade)] hover:underline">
                All ({allAgents.length})
              </Link>
            </div>

            {/* Master & Elders */}
            {masterAgent && (
              <Link
                href={`/agents/${masterAgent.id}`}
                className="group flex items-start gap-3 rounded-xl border border-[rgba(217,160,91,0.4)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-3.5 transition-all hover:border-[var(--gold)] shadow-sm"
              >
                <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] font-serif font-bold text-sm text-[var(--gold)]">
                  {masterAgent.name.slice(0, 1)}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between">
                    <p className="font-serif text-sm font-bold text-[var(--text-primary)] group-hover:text-[var(--gold)] truncate">
                      {masterAgent.name}
                    </p>
                    <span className="rounded bg-[rgba(217,160,91,0.2)] px-1.5 py-0.2 text-[9px] font-mono font-bold uppercase text-[var(--gold)]">
                      Patriarch
                    </span>
                  </div>
                  <p className="text-[11px] font-mono text-[var(--jade)] mt-0.5">
                    {masterAgent.cultivation_stage}
                  </p>
                  <p className="text-[11px] text-[var(--text-muted)] truncate mt-1">
                    Loyalty {Math.round(masterAgent.loyalty * 100)}% • Qi {Math.round(masterAgent.qi_affinity * 100)}%
                  </p>
                </div>
              </Link>
            )}

            {/* Disciples in Need of Guidance */}
            <div className="space-y-2.5 pt-2">
              <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)] block">
                Disciples &amp; Aspirants
              </span>
              {keyDisciples.map((disciple) => (
                <Link
                  key={disciple.id}
                  href={`/agents/${disciple.id}`}
                  className="group flex items-center justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 transition-all hover:border-[var(--jade)]"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className="grid h-8 w-8 shrink-0 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] font-serif text-xs font-semibold text-[var(--text-primary)]">
                      {disciple.name.slice(0, 1)}
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-[var(--text-primary)] group-hover:text-[var(--jade)]">
                        {disciple.name}
                      </p>
                      <p className="text-[10px] font-mono text-[var(--text-muted)] truncate">
                        {disciple.cultivation_stage}
                      </p>
                    </div>
                  </div>
                  <ChevronRight className="h-3.5 w-3.5 text-[var(--text-muted)] group-hover:text-[var(--jade)] transition-transform group-hover:translate-x-0.5 shrink-0" />
                </Link>
              ))}
            </div>

            <div className="pt-2 border-t border-[var(--border-subtle)] text-center">
              <Link
                href="/agents"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--gold)] hover:underline"
              >
                <span>Inspect Lineage Map</span>
                <ChevronRight className="h-3 w-3" />
              </Link>
            </div>
          </div>
        </aside>
      </div>
    </AppShell>
  );
}

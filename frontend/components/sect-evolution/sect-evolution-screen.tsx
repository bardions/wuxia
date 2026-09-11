"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { ChevronLeft, ChevronRight, Mountain, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAgents, usePlayer, useSectEvolution } from "@/lib/hooks";
import type { SectEvolutionDiscovery, SectMasteryState } from "@/lib/types";

function titleCase(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

function ProgressBar({ state, dominant }: { state: SectMasteryState; dominant: boolean }) {
  const width = Math.max(0, Math.min(100, Math.round(state.score)));
  return (
    <article className="border-b border-[var(--border-subtle)] py-4 last:border-0">
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs font-semibold text-[var(--text-primary)]">
          {titleCase(state.kind)}
          {dominant ? " · Dominant" : ""}
        </p>
        <span className="font-mono text-xs text-[var(--text-muted)]">{width}</span>
      </div>
      <div className="mt-2 meter-track h-2">
        <div
          className={`meter-fill ${dominant ? "!bg-[var(--gold)]" : ""}`}
          style={{ width: `${width}%` }}
        />
      </div>
      <p className="mt-2 text-[10px] text-[var(--text-muted)]">
        {titleCase(state.evolution_tier)} Tier · {titleCase(state.stage)} Stage
      </p>
    </article>
  );
}

function DiscoveryCard({ discovery }: { discovery: SectEvolutionDiscovery }) {
  return (
    <article className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
      <p className="text-[10px] uppercase tracking-widest text-[var(--gold)]">
        {discovery.is_drift ? "Drift" : "Discovery"}
      </p>
      <h3 className="mt-1 font-serif text-lg font-semibold text-[var(--text-primary)]">
        {discovery.identity_name || discovery.mastery || titleCase(discovery.discovery_type)}
      </h3>
      <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{discovery.summary}</p>
      <p className="mt-3 text-[10px] text-[var(--text-muted)]">{formatDate(discovery.occurred_at)}</p>
    </article>
  );
}

export function SectEvolutionScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const evolution = useSectEvolution(sect?.id);
  const agents = useAgents(sect?.id);

  const identity = evolution.data?.identity_summary;
  const discoveries =
    evolution.data?.recent_identity_events?.length
      ? evolution.data.recent_identity_events
      : evolution.data?.recent_discoveries || [];
  const dominant = useMemo(() => new Set(identity?.dominant_masteries || []), [identity]);

  return (
    <AppShell
      headerTitle="Sect Evolution"
      headerSubtitle="Emergent Mastery Ladder"
    >
      <Link
        href="/sect"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Sect
      </Link>

      <header className="mb-8 flex items-start gap-4">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
          <Mountain className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">{sect?.name || "Your sect"}</p>
          <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">How the Sect Became Itself</h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            Identity emerges from repeated behavior and historical events, progressing from Individual mastery into Lineages, Schools, and Sect Traditions.
          </p>
        </div>
      </header>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="space-y-6">
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6">
            <p className="text-[10px] uppercase tracking-widest text-[var(--text-muted)]">Current Recognized Identity</p>
            <h2 className="mt-2 font-serif text-2xl font-bold text-[var(--text-primary)]">
              {identity?.identity_name || identity?.composite_identity || "A pattern is forming"}
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
              {evolution.data?.identity_trend?.headline ||
                "The sect has not yet formed a stable outward identity."}
            </p>
          </section>

          <section>
            <div className="mb-3 flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[var(--gold)]" />
              <h2 className="font-serif text-lg font-bold">Active Traditions</h2>
            </div>
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] px-5">
              {(evolution.data?.mastery_states || []).map((state) => (
                <ProgressBar key={state.kind} state={state} dominant={dominant.has(state.kind)} />
              ))}
              {!evolution.data?.mastery_states?.length && (
                <p className="py-6 text-center text-xs text-[var(--text-muted)]">
                  No tradition signals surfaced yet.
                </p>
              )}
            </div>
          </section>

          <section>
            <h2 className="mb-3 font-serif text-lg font-bold">Discovery Record</h2>
            <div className="space-y-3">
              {discoveries.map((item) => (
                <DiscoveryCard key={item.event_id} discovery={item} />
              ))}
              {!discoveries.length && (
                <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-6 text-center text-xs text-[var(--text-muted)]">
                  No major discovery moments recorded yet.
                </div>
              )}
            </div>
          </section>
        </div>

        <aside className="space-y-6">
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Contributors</p>
            <div className="mt-3 space-y-2">
              {(agents.data || []).slice(0, 4).map((agent) => (
                <Link
                  key={agent.id}
                  href={`/agents/${agent.id}`}
                  className="flex items-center justify-between rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-primary)] hover:border-[var(--jade)]"
                >
                  <span className="font-medium">{agent.name}</span>
                  <ChevronRight className="h-3.5 w-3.5 text-[var(--text-muted)]" />
                </Link>
              ))}
            </div>
          </section>
        </aside>
      </div>
    </AppShell>
  );
}

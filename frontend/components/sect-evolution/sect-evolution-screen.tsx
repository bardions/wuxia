"use client";

import { ChevronLeft, ChevronRight, Mountain, Sparkles } from "lucide-react";
import { useMemo } from "react";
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
        <p className="text-sm text-[var(--text-primary)]">
          {titleCase(state.kind)}
          {dominant ? " · dominant" : ""}
        </p>
        <span className="font-mono text-xs text-[var(--text-muted)]">{width}</span>
      </div>
      <div className="mt-2 meter-track">
        <div
          className={`meter-fill ${dominant ? "!bg-[var(--gold)]" : ""}`}
          style={{ width: `${width}%` }}
        />
      </div>
      <p className="mt-2 text-xs text-[var(--text-muted)]">
        {titleCase(state.evolution_tier)} · {titleCase(state.stage)}
      </p>
    </article>
  );
}

function DiscoveryCard({ discovery }: { discovery: SectEvolutionDiscovery }) {
  return (
    <article className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
      <p className="text-xs uppercase tracking-[0.14em] text-[var(--gold)]">
        {discovery.is_drift ? "Drift" : "Discovery"}
      </p>
      <h3 className="mt-2 font-serif text-xl text-[var(--text-primary)]">
        {discovery.identity_name || discovery.mastery || titleCase(discovery.discovery_type)}
      </h3>
      <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{discovery.summary}</p>
      <p className="mt-3 text-xs text-[var(--text-muted)]">{formatDate(discovery.occurred_at)}</p>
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
    <main className="min-h-screen bg-[var(--background)] pb-20 text-[var(--text-primary)] lg:ml-60 lg:pb-0">
      <header className="sticky top-0 z-10 flex h-16 items-center justify-between border-b border-[var(--border-subtle)] bg-[rgba(13,17,19,0.94)] px-5 backdrop-blur">
        <a
          href="/sect"
          className="inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ChevronLeft className="h-4 w-4" /> Sect
        </a>
        <p className="font-serif text-lg">Sect Evolution</p>
        <span className="w-12" />
      </header>

      <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8 lg:px-12 lg:py-12">
        <header className="mb-10 flex items-start gap-4">
          <div className="grid h-12 w-12 place-items-center rounded-full border border-[var(--gold)] text-[var(--gold)]">
            <Mountain className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">{sect?.name || "Your sect"}</p>
            <h1 className="mt-2 font-serif text-3xl sm:text-4xl">How the sect became itself</h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
              Identity emerges from repeated behavior and historical events, not class selection.
            </p>
          </div>
        </header>

        <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_320px]">
          <div className="space-y-8">
            <section className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-6">
              <p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">Current identity</p>
              <h2 className="mt-2 font-serif text-2xl text-[var(--text-primary)]">
                {identity?.identity_name || identity?.composite_identity || "A pattern is forming"}
              </h2>
              <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                {evolution.data?.identity_trend.headline ||
                  "The sect has not yet formed a stable outward identity."}
              </p>
            </section>

            <section>
              <div className="mb-4 flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-[var(--gold)]" />
                <h2 className="font-serif text-xl">Active traditions</h2>
              </div>
              <div className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] px-5">
                {(evolution.data?.mastery_states || []).map((state) => (
                  <ProgressBar key={state.kind} state={state} dominant={dominant.has(state.kind)} />
                ))}
                {!evolution.data?.mastery_states?.length && (
                  <p className="py-5 text-sm text-[var(--text-secondary)]">No tradition signals surfaced yet.</p>
                )}
              </div>
            </section>

            <section>
              <h2 className="mb-4 font-serif text-xl">Discovery record</h2>
              <div className="space-y-4">
                {discoveries.map((item) => (
                  <DiscoveryCard key={item.event_id} discovery={item} />
                ))}
                {!discoveries.length && (
                  <p className="rounded-panel border border-dashed border-[var(--border-strong)] p-5 text-sm text-[var(--text-secondary)]">
                    No discovery moments yet.
                  </p>
                )}
              </div>
            </section>
          </div>

          <aside className="space-y-6">
            <section className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
              <p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Contributors</p>
              <div className="mt-3 space-y-2">
                {(agents.data || []).slice(0, 4).map((agent) => (
                  <a
                    key={agent.id}
                    href={`/agents/${agent.id}`}
                    className="flex items-center justify-between rounded border border-[var(--border-subtle)] px-3 py-2 text-sm text-[var(--text-primary)] hover:border-[var(--jade)]"
                  >
                    <span>{agent.name}</span>
                    <ChevronRight className="h-4 w-4 text-[var(--text-muted)]" />
                  </a>
                ))}
                {!agents.data?.length && (
                  <p className="text-sm text-[var(--text-secondary)]">No contributors surfaced yet.</p>
                )}
              </div>
            </section>
          </aside>
        </div>
      </div>
    </main>
  );
}

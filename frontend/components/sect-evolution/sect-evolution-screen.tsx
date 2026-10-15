"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import {
  ChevronLeft,
  ChevronRight,
  Compass,
  Crown,
  Flame,
  History,
  Layers,
  Mountain,
  RefreshCw,
  Shield,
  Sparkles,
  Swords,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAgents, useEvents, usePlayer, useSectEvolution } from "@/lib/hooks";
import type {
  MemoryInterpretation,
  MemoryInterpretationCandidate,
  SectEvolutionDiscovery,
  SectMasteryState,
} from "@/lib/types";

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

function getMasteryColor(kind: string): { text: string; bg: string; border: string } {
  switch (kind.toLowerCase()) {
    case "sword":
      return { text: "text-[var(--cinnabar)]", bg: "bg-[rgba(194,59,34,0.1)]", border: "border-[rgba(194,59,34,0.3)]" };
    case "scholar":
    case "diplomacy":
      return { text: "text-[var(--jade)]", bg: "bg-[rgba(118,170,152,0.15)]", border: "border-[rgba(118,170,152,0.3)]" };
    case "alchemy":
    case "craft":
      return { text: "text-[var(--gold)]", bg: "bg-[rgba(217,160,91,0.15)]", border: "border-[rgba(217,160,91,0.3)]" };
    case "beast":
    case "scout":
      return { text: "text-[#8bb0c2]", bg: "bg-[rgba(112,151,168,0.15)]", border: "border-[rgba(112,151,168,0.3)]" };
    default:
      return { text: "text-[var(--text-primary)]", bg: "bg-[var(--surface-selected)]", border: "border-[var(--border-strong)]" };
  }
}

function DiscoveryCard({ discovery }: { discovery: SectEvolutionDiscovery }) {
  return (
    <article className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
      <div className="flex items-center justify-between">
        <span className="text-[10px] uppercase font-mono font-bold tracking-widest text-[var(--gold)]">
          {discovery.is_drift ? "Identity Drift" : "Martial Discovery"}
        </span>
        <span className="text-[10px] font-mono text-[var(--text-muted)]">
          {formatDate(discovery.occurred_at)}
        </span>
      </div>
      <h3 className="mt-1 font-serif text-base font-bold text-[var(--text-primary)]">
        {discovery.identity_name || discovery.mastery || titleCase(discovery.discovery_type)}
      </h3>
      <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{discovery.summary}</p>
    </article>
  );
}

function interpretationLabel(key: MemoryInterpretationCandidate["key"]): string {
  return key === "living_legacy" ? "Living Legacy" : "Open Knowledge";
}

function MemoryInterpretationSection({
  interpretation,
  loading,
  unavailable,
  agentNames,
}: {
  interpretation?: MemoryInterpretation | null;
  loading: boolean;
  unavailable: boolean;
  agentNames: Map<string, string>;
}) {
  return (
    <section aria-labelledby="memory-interpretation-title" className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-[var(--gold)]" />
          <h2 id="memory-interpretation-title" className="font-serif text-base font-bold text-[var(--text-primary)]">
            Memory Interpretations
          </h2>
        </div>
        {interpretation && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[10px] font-mono text-[var(--text-muted)]">
              Evaluated {formatDate(interpretation.evaluated_at)}
            </span>
            <span className={`rounded-full border px-2.5 py-1 text-[10px] font-mono font-semibold uppercase ${
              interpretation.status === "contested"
                ? "border-[var(--gold)] bg-[rgba(217,160,91,0.12)] text-[var(--gold)]"
                : "border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--text-secondary)]"
            }`}>
              {interpretation.status === "contested" ? "Contested" : titleCase(interpretation.status)}
            </span>
          </div>
        )}
      </div>

      {loading ? (
        <p role="status" className="mt-4 text-xs text-[var(--text-secondary)]">Loading recorded interpretations…</p>
      ) : unavailable ? (
        <p role="alert" className="mt-4 text-xs text-[var(--text-secondary)]">Interpretation records could not be loaded.</p>
      ) : !interpretation ? (
        <p className="mt-4 text-xs leading-relaxed text-[var(--text-secondary)]">
          No interpretation record is available for this history yet.
        </p>
      ) : interpretation.status === "none" || interpretation.candidates.length === 0 ? (
        <p className="mt-4 text-xs leading-relaxed text-[var(--text-secondary)]">
          No reading currently has enough independent event and character evidence.
        </p>
      ) : (
        <div className="mt-4 space-y-4">
          {interpretation.status === "contested" && (
            <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
              More than one reading has support in the recorded history. The record leaves the question unresolved.
            </p>
          )}
          {interpretation.status === "single" && interpretation.selected_key && (
            <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
              Current supported reading: <span className="font-semibold text-[var(--text-primary)]">{interpretationLabel(interpretation.selected_key)}</span>.
            </p>
          )}
          {interpretation.candidates.map((candidate) => (
            <article key={candidate.key} className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h3 className="font-serif text-sm font-semibold text-[var(--text-primary)]">{interpretationLabel(candidate.key)}</h3>
                <span className="font-mono text-[10px] text-[var(--text-muted)]">Evidence score {candidate.score}</span>
              </div>
              <p className="mt-2 text-[10px] uppercase tracking-wider text-[var(--text-muted)]">Evidence types</p>
              <p className="mt-1 text-xs text-[var(--text-secondary)]">
                {candidate.evidence_kinds.length ? candidate.evidence_kinds.map(titleCase).join(", ") : "Not recorded"}
              </p>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <EvidenceSourceList title="Supporting events" emptyLabel="No supporting event recorded." eventIds={candidate.supporting_event_ids} />
                <EvidenceSourceList title="Contradicting events" emptyLabel="No contrary event recorded." eventIds={candidate.contradicting_event_ids} />
              </div>
              <div className="mt-3">
                <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">Contributing people</p>
                {candidate.supporting_character_ids.length ? (
                  <ul className="mt-1 flex flex-wrap gap-x-3 gap-y-1">
                    {candidate.supporting_character_ids.map((agentId) => (
                      <li key={agentId}>
                        <Link href={`/agents/${agentId}`} className="inline-flex min-h-9 items-center gap-1 text-xs font-medium text-[var(--jade)] hover:underline">
                          {agentNames.get(agentId) || "Recorded sect member"}<ChevronRight className="h-3 w-3" />
                        </Link>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1 text-xs text-[var(--text-secondary)]">No character source recorded.</p>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function EvidenceSourceList({ title, emptyLabel, eventIds }: { title: string; emptyLabel: string; eventIds: string[] }) {
  return (
    <div>
      <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">{title}</p>
      {eventIds.length ? (
        <ul className="mt-1 space-y-1">
          {eventIds.map((eventId) => (
            <li key={eventId}>
              <Link href={`/story-chains/${eventId}`} className="inline-flex min-h-8 items-center gap-1 text-xs font-medium text-[var(--jade)] hover:underline">
                View event <ChevronRight className="h-3 w-3" />
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-1 text-xs text-[var(--text-secondary)]">{emptyLabel}</p>
      )}
    </div>
  );
}

export function SectEvolutionScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const evolution = useSectEvolution(sect?.id);
  const events = useEvents(sect?.id);
  const agents = useAgents(sect?.id);

  const identity = evolution.data?.identity_summary;
  const agentNames = useMemo(
    () => new Map((agents.data || []).map((agent) => [agent.id, agent.name])),
    [agents.data],
  );
  const discoveries =
    evolution.data?.recent_identity_events?.length
      ? evolution.data.recent_identity_events
      : evolution.data?.recent_discoveries || [];

  const allDiscoveries = useMemo(() => [
    ...(evolution.data?.recent_discoveries || []),
    ...(evolution.data?.recent_identity_events || []),
  ], [evolution.data?.recent_discoveries, evolution.data?.recent_identity_events]);

  const allDiscoveryEvents = useMemo(() => {
    return (events.data || []).filter(
      (e) =>
        e.event_type === "identity_discovery" ||
        e.event_type === "tradition_manifested" ||
        e.event_type.includes("discovery") ||
        e.context?.system === "sect_evolution"
    );
  }, [events.data]);

  const masteryStates = evolution.data?.mastery_states || [];

  // Only present identity patterns supported by both an advanced mastery and canonical discovery evidence.
  const unlockedHallCandidates = useMemo(() => {
    return masteryStates.filter((m) => {
      if (m.evolution_tier === "individual") return false;
      const matchingDiscovery = allDiscoveries.some(
        (d) =>
          d.mastery?.toLowerCase() === m.kind.toLowerCase() ||
          d.discovery_type?.toLowerCase().includes(m.kind.toLowerCase())
      );
      const matchingEvent = allDiscoveryEvents.some(
        (e) =>
          (e.context?.mastery as string | undefined)?.toLowerCase() === m.kind.toLowerCase() ||
          (e.context?.discovery_type as string | undefined)?.toLowerCase().includes(m.kind.toLowerCase())
      );
      return matchingDiscovery || matchingEvent;
    });
  }, [masteryStates, allDiscoveries, allDiscoveryEvents]);

  return (
    <AppShell
      headerTitle="Sect History &amp; Evolution"
      headerSubtitle="Identity from repeated practice"
    >
      <Link
        href="/sect"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Sect Overview
      </Link>

      <header className="mb-8 flex items-start gap-4">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
          <Mountain className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">{sect?.name || "The Living Sect"}</p>
          <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">How the Sect Becomes Itself</h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            The sect&apos;s identity emerges from its people&apos;s repeated deeds. This record shows patterns only when sustained history and canonical events support them; nothing is selected at founding.
          </p>
        </div>
      </header>

      {(evolution.isError || events.isError || agents.isError) && (
        <div role="alert" className="mb-6 space-y-2 rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
          {evolution.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Sect evolution data could not be loaded.</p><button type="button" onClick={() => void evolution.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry evolution</button></div>}
          {events.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Discovery events could not be refreshed{events.data?.length ? "; available discoveries remain shown." : "."}</p><button type="button" onClick={() => void events.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry events</button></div>}
          {agents.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>People records could not be refreshed{agents.data?.length ? "; available names remain shown." : "."}</p><button type="button" onClick={() => void agents.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry people</button></div>}
        </div>
      )}
      {(evolution.isPending && !evolution.data || events.isPending && !events.data || agents.isPending && !agents.data) && (
        <p role="status" className="mb-6 text-xs text-[var(--text-secondary)]">Loading evolution records…</p>
      )}

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="space-y-6">
          {/* Current Recognized Identity */}
          <section className="rounded-2xl border border-[rgba(217,160,91,0.3)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-6 shadow-md">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase font-bold tracking-widest text-[var(--gold)]">
                Recognized Daoist Essence
              </span>
              <span className="rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase text-[var(--gold)]">
                {evolution.isError ? "Unavailable" : evolution.isPending ? "Loading" : `${titleCase(identity?.stage || "Emerging")} Stage`}
              </span>
            </div>

            <h2 className="mt-2 font-serif text-2xl font-bold text-[var(--text-primary)]">
              {identity?.identity_name || identity?.composite_identity || (evolution.isError ? "Identity record unavailable" : evolution.isPending ? "Loading identity record…" : "Emergent Daoist Heritage")}
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
              {evolution.data?.identity_trend?.headline ||
                (evolution.isError ? "Identity trajectory is unavailable." : evolution.isPending ? "Loading identity trajectory…" : "Your disciples' training and expeditions are actively shaping the outward recognition of your lineage.")}
            </p>
          </section>

          {/* Sect Trajectory & Historical Momentum */}
          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 space-y-4 shadow-sm">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
              <div className="flex items-center gap-2">
                <Compass className="h-4 w-4 text-[var(--gold)]" />
                <h2 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Sect Trajectory &amp; Historical Momentum
                </h2>
              </div>
              <span className="text-[11px] font-mono text-[var(--jade)] font-medium">
                {identity?.tradition_score ? `${Math.round(identity.tradition_score)} Tradition Score` : "Nascent Tradition"}
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
                <span className="text-[10px] font-mono uppercase font-bold tracking-wider text-[var(--gold)]">
                  Dominant Dao Paths
                </span>
                <p className="mt-1 font-serif text-base font-semibold text-[var(--text-primary)]">
                  {identity?.dominant_masteries && identity.dominant_masteries.length > 0
                    ? identity.dominant_masteries.map(titleCase).join(", ")
                    : "Forming through practice"}
                </p>
                <p className="mt-1 text-xs text-[var(--text-secondary)]">
                  The central martial disciplines defining your elders&apos; teachings.
                </p>
              </div>

              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
                <span className="text-[10px] font-mono uppercase font-bold tracking-wider text-[var(--text-muted)]">
                  Supporting Arts
                </span>
                <p className="mt-1 font-serif text-base font-semibold text-[var(--text-primary)]">
                  {identity?.support_masteries && identity.support_masteries.length > 0
                    ? identity.support_masteries.map(titleCase).join(", ")
                    : "Balanced Foundation"}
                </p>
                <p className="mt-1 text-xs text-[var(--text-secondary)]">
                  Secondary traditions that enrich your disciples&apos; versatility.
                </p>
              </div>
            </div>

            <div className="border-t border-[var(--border-subtle)] pt-3 text-xs leading-relaxed text-[var(--text-secondary)]">
              <span className="font-semibold text-[var(--text-primary)]">Trajectory reading: </span>
              {evolution.data?.identity_trend?.direction
                ? `The sect's spiritual momentum is leaning in a ${titleCase(evolution.data.identity_trend.direction)} direction, driven by ongoing mission choices and masteries.`
                : "The lineage is quietly gathering momentum. Regular training and decisive moments will soon crystallize its recognized identity across the province."}
            </div>
          </section>

          {/* Lineage & School Progression */}
          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 space-y-4 shadow-sm">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
              <div className="flex items-center gap-2">
                <Flame className="h-4 w-4 text-[var(--cinnabar)]" />
                <h2 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Lineage &amp; School Progression
                </h2>
              </div>
              <span className="text-[11px] font-mono text-[var(--text-muted)]">
                {masteryStates.length} Track{masteryStates.length === 1 ? "" : "s"} Active
              </span>
            </div>

            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              Every tradition ascends through four canonical stages as your disciples deepen their understanding:
              <span className="font-mono text-[11px] text-[var(--gold)]"> Individual → Hall → School → Immortal Domain</span>.
            </p>

            <div className="space-y-3 pt-1">
              {evolution.isError && !evolution.data ? (
                <p className="text-xs text-[var(--text-muted)] italic">Mastery tracks are unavailable until evolution data can be read.</p>
              ) : evolution.isPending && !evolution.data ? (
                <p role="status" className="text-xs text-[var(--text-muted)] italic">Loading mastery tracks…</p>
              ) : masteryStates.length === 0 ? (
                <p className="text-xs text-[var(--text-muted)] italic">No active mastery tracks established yet.</p>
              ) : (
                masteryStates.map((state) => {
                  const colors = getMasteryColor(state.kind);
                  const tiers = ["individual", "hall", "school", "immortal_domain"];
                  const currentTierIndex = Math.max(0, tiers.indexOf(state.evolution_tier.toLowerCase()));

                  return (
                    <div
                      key={state.kind}
                      className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4 space-y-2"
                    >
                      <div className="flex items-center justify-between">
                        <span className={`text-xs font-bold font-serif ${colors.text}`}>
                          {titleCase(state.kind)} Tradition
                        </span>
                        <span className="font-mono text-xs text-[var(--jade)]">
                          {Math.round(state.score)} pts · {titleCase(state.evolution_tier)}
                        </span>
                      </div>

                      {/* Tier Progress Steps */}
                      <div className="grid grid-cols-4 gap-1.5 pt-1">
                        {tiers.map((tierName, idx) => (
                          <div
                            key={tierName}
                            className={`rounded px-1.5 py-1 text-center text-[9px] font-mono uppercase tracking-wider ${
                              idx <= currentTierIndex
                                ? "bg-[var(--jade)] text-white font-bold"
                                : "bg-[var(--surface)] text-[var(--text-muted)] border border-[var(--border-subtle)]"
                            }`}
                          >
                            {tierName === "immortal_domain" ? "Domain" : tierName}
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </section>

          {/* Identity is reported from evidence; this surface does not ask players to select it. */}
          <section className="space-y-4">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-[var(--gold)]" />
                <h2 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Patterns Emerging from History
                </h2>
              </div>
              <span className="text-[11px] font-mono text-[var(--text-muted)]">
                {unlockedHallCandidates.length ? `${unlockedHallCandidates.length} recorded` : "Not yet formed"}
              </span>
            </div>

            {evolution.isError && !evolution.data || events.isError && !events.data ? (
              <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-6 text-center text-xs text-[var(--text-muted)] leading-relaxed">
                <p className="font-serif font-medium text-[var(--text-primary)]">Sanctuary state is unavailable until evolution data can be read.</p>
              </div>
            ) : evolution.isPending && !evolution.data || events.isPending && !events.data ? (
              <p role="status" className="rounded-xl border border-dashed border-[var(--border-strong)] p-6 text-center text-xs text-[var(--text-muted)]">Loading sanctuary discovery state…</p>
            ) : unlockedHallCandidates.length === 0 ? (
              <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-6 text-center text-xs text-[var(--text-muted)] leading-relaxed">
                <Layers className="mx-auto h-6 w-6 text-[var(--text-muted)] mb-2 opacity-50" />
                <p className="font-serif font-medium text-[var(--text-primary)]">No tradition has formed yet.</p>
                <p className="mt-1">
                  The sect&apos;s identity remains open while its people build a shared history.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {unlockedHallCandidates.map((mastery) => {
                  const colors = getMasteryColor(mastery.kind);
                  const discovery = allDiscoveries.find(
                    (item) => item.mastery?.toLowerCase() === mastery.kind.toLowerCase()
                      || item.discovery_type?.toLowerCase().includes(mastery.kind.toLowerCase()),
                  );
                  const discoveryEvent = allDiscoveryEvents.find(
                    (event) => (event.context?.mastery as string | undefined)?.toLowerCase() === mastery.kind.toLowerCase()
                      || (event.context?.discovery_type as string | undefined)?.toLowerCase().includes(mastery.kind.toLowerCase()),
                  );
                  const sourceEventId = discovery?.event_id || discoveryEvent?.id;

                  return (
                    <div
                      key={mastery.kind}
                      className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 space-y-3"
                    >
                      <div className="flex items-start justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
                        <div>
                          <span
                            className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider ${colors.bg} ${colors.text} ${colors.border}`}
                          >
                            <Sparkles className="h-3 w-3" /> Pattern recorded
                          </span>
                          <h3 className="mt-2 font-serif text-base font-bold text-[var(--text-primary)]">
                            {titleCase(mastery.kind)} is part of the sect&apos;s history
                          </h3>
                        </div>
                      </div>

                      <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                        {discovery?.summary || (typeof discoveryEvent?.context?.summary === "string"
                          ? discoveryEvent.context.summary
                          : "Repeated deeds have left a canonical record of this path.")}
                      </p>
                      {sourceEventId && (
                        <Link href={`/story-chains/${sourceEventId}`} className="inline-flex min-h-10 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline">
                          <span>Read the recorded discovery</span>
                          <ChevronRight className="h-3.5 w-3.5" />
                        </Link>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* Historical Discovery Log */}
          <MemoryInterpretationSection
            interpretation={identity?.memory_interpretation}
            loading={evolution.isPending && !evolution.data}
            unavailable={evolution.isError && !evolution.data}
            agentNames={agentNames}
          />

          <section className="space-y-3">
            <h2 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)] border-b border-[var(--border-subtle)] pb-2">
              Historical Discovery Record
            </h2>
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

        {/* Sidebar: Lineage Bearers, Signage & Atmosphere */}
        <aside className="space-y-6">
          {/* Progression Signage: How to Explain Your Sect */}
          <section className="rounded-2xl border border-[rgba(217,160,91,0.3)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-5 space-y-3 shadow-md">
            <div className="flex items-center gap-2">
              <Crown className="h-4 w-4 text-[var(--gold)]" />
              <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--gold)]">
                Identity Signage
              </h3>
            </div>
            <p className="font-serif text-sm font-semibold text-[var(--text-primary)]">
              &ldquo;{identity?.identity_name || identity?.composite_identity || sect?.name || "The Living Sect"}&rdquo;
            </p>
            <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
              {identity?.dominant_masteries && identity.dominant_masteries.length > 0
                ? `A ${titleCase(identity?.stage || "emergent")} lineage recognized across the province for its ${identity.dominant_masteries.map(titleCase).join(" & ")} traditions.`
                : "An emerging mountain hermitage quietly establishing its founding traditions."}
            </p>
            <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-[11px] font-mono text-[var(--text-muted)]">
              <span>Stage: {titleCase(identity?.stage || "Emergent")}</span>
              <span className="mx-2">·</span>
              <span>Halls: {unlockedHallCandidates.length} Emerged</span>
            </div>
          </section>

          {/* Sect Tone & Social Atmosphere */}
          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-2.5 shadow-sm">
            <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
              Sect Tone &amp; Atmosphere
            </h3>
            <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
              {identity?.dominant_masteries && identity.dominant_masteries[0] === "sword"
                ? "The mountain air rings with blade drills from dawn till dusk. Disciples speak with sharp resolve and value direct action above all."
                : identity?.dominant_masteries && identity.dominant_masteries[0] === "scholar"
                ? "Quiet ink and ancient scrolls fill the pavilions. Disciples weigh counsel and balance harmony before making any move."
                : identity?.dominant_masteries && identity.dominant_masteries[0] === "alchemy"
                ? "The scent of medicinal herbs and kiln fires drifts from the lower terraces. Disciples focus on resilience and compounding growth."
                : "The sect carries a measured, watchful air as founding members test their gifts and discover their collective spirit."}
            </p>
          </section>

          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-3 shadow-sm">
            <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
              Core Lineage Bearers
            </h3>
            <p className="text-xs text-[var(--text-muted)]">
              Disciples carrying active martial affinity impressions.
            </p>
            <div className="mt-3 space-y-2">
              {(agents.data || []).slice(0, 5).map((agent) => (
                <Link
                  key={agent.id}
                  href={`/agents/${agent.id}`}
                  className="flex items-center justify-between rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-primary)] hover:border-[var(--jade)] transition-colors"
                >
                  <span className="font-medium">{agent.name}</span>
                  <ChevronRight className="h-3.5 w-3.5 text-[var(--text-muted)]" />
                </Link>
              ))}
            </div>
          </section>

          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 text-xs text-[var(--text-secondary)] space-y-2 shadow-sm">
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--gold)] block">
              The Law of Emergence
            </span>
            <p className="leading-relaxed">
              Masteries are never chosen from a shop or forced by fiat. They are forged through the blood, sweat, and choices of your disciples.
            </p>
          </section>
        </aside>
      </div>
    </AppShell>
  );
}


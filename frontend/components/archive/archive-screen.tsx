"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  Award,
  BookOpen,
  Calendar,
  Check,
  ChevronRight,
  Compass,
  Copy,
  Crown,
  Download,
  Handshake,
  History,
  Landmark,
  MapPin,
  Mountain,
  Scroll,
  Search,
  Share2,
  Sparkles,
  Swords,
  Trophy,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { MemorialHall } from "@/components/archive/memorial-hall";
import { ChronicleSection } from "@/components/chronicles/chronicle-section";
import { estimateReadingTime } from "@/lib/reading-time";
import { useAgents, useEpochSummary, useEvents, usePlayer, usePublicSectDossier, useSnapshots } from "@/lib/hooks";
import type { Event, SeasonalRealmSnapshot, SectHistoricalRecord } from "@/lib/types";

function titleCase(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function seasonColor(season: string): string {
  switch (season) {
    case "spring":
      return "text-[#76aa98] border-[#76aa98] bg-[rgba(118,170,152,0.1)]";
    case "summer":
      return "text-[var(--cinnabar)] border-[var(--cinnabar)] bg-[rgba(194,59,34,0.1)]";
    case "autumn":
      return "text-[var(--gold)] border-[var(--gold)] bg-[rgba(217,160,91,0.1)]";
    case "winter":
      return "text-[#7097a8] border-[#7097a8] bg-[rgba(112,151,168,0.1)]";
    default:
      return "text-[var(--text-muted)] border-[var(--border-subtle)] bg-[var(--surface-raised)]";
  }
}

function eventCategory(event: Event): string {
  const category = event.context?.category;
  if (typeof category === "string" && category.trim()) return titleCase(category);
  return titleCase(event.event_type);
}

function eventMeaning(event: Event): string {
  const context = event.context || {};
  for (const key of ["what_changed", "consequence", "summary", "scene", "story_hook"]) {
    const value = context[key];
    if (typeof value === "string" && value.trim()) return value;
  }
  return "This turning point has entered the sect's canonical record.";
}

function ArchiveMilestoneTimeline({ events, agents }: { events: Event[]; agents: { id: string; name: string }[] }) {
  const orderedEvents = [...events].sort(
    (left, right) => new Date(right.occurred_at).getTime() - new Date(left.occurred_at).getTime(),
  );

  return (
    <ChronicleSection
      eyebrow="What the sect remembers"
      title="The Living Timeline"
      action={<span className="text-[11px] font-mono text-[var(--text-muted)]">{orderedEvents.length} recorded turning points</span>}
    >
      {orderedEvents.length > 0 ? (
        <div className="relative ml-2 border-l border-[var(--border-strong)] pl-6 sm:pl-8">
          <div className="space-y-7">
            {orderedEvents.map((event) => {
              const participants = (event.participants || [])
                .map((participant) => agents.find((agent) => agent.id === participant.agent_id))
                .filter((agent): agent is { id: string; name: string } => Boolean(agent));
              return (
                <article key={event.id} className="relative" data-testid="annals-turning-point">
                  <span className="absolute -left-[2rem] top-0 grid h-6 w-6 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)]">
                    <History className="h-3 w-3" />
                  </span>
                  <div className="flex flex-wrap items-center gap-2 text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)]">
                    <time dateTime={event.occurred_at}>{new Date(event.occurred_at).toLocaleDateString()}</time>
                    <span className="text-[var(--gold)]">{eventCategory(event)}</span>
                  </div>
                  <h3 className="mt-1 font-serif text-lg font-bold text-[var(--text-primary)]">
                    {typeof event.context?.headline === "string" ? event.context.headline : eventCategory(event)}
                  </h3>
                  <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-secondary)]">{eventMeaning(event)}</p>
                  {participants.length > 0 && (
                    <p className="mt-2 flex flex-wrap items-center gap-x-2 text-xs text-[var(--jade)]">
                      <span>People:</span>
                      {participants.map((agent, index) => (
                        <React.Fragment key={agent.id}>
                          {index > 0 && <span aria-hidden="true">·</span>}
                          <Link href={`/agents/${agent.id}`} className="font-semibold hover:underline">
                            {agent.name}
                          </Link>
                        </React.Fragment>
                      ))}
                    </p>
                  )}
                  <Link
                    href={`/story-chains/${event.id}`}
                    className="mt-2 inline-flex min-h-9 items-center gap-1 text-xs font-semibold text-[var(--gold)] hover:underline"
                  >
                    <span>Read source thread</span>
                    <ChevronRight className="h-3 w-3" />
                  </Link>
                </article>
              );
            })}
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-sm text-[var(--text-muted)]">
          No canonical turning points have entered the sect&apos;s record yet. This timeline will begin when a recorded event changes its course.
        </div>
      )}
    </ChronicleSection>
  );
}

export function ArchiveScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const snapshotsQuery = useSnapshots();
  const snapshots = snapshotsQuery.data || [];
  const snapshotsLoading = snapshotsQuery.isPending;
  const epochQuery = useEpochSummary();
  const epochSummary = epochQuery.data;
  const dossierQuery = usePublicSectDossier(sect?.id);
  const dossier = dossierQuery.data;
  const dossierMetric = (value?: number) => dossierQuery.isError || dossierQuery.isPending ? "—" : value ?? 0;
  const events = useEvents(sect?.id);
  const agents = useAgents(sect?.id);

  const [activeArchiveTab, setActiveArchiveTab] = useState<"chronicles" | "dossier" | "ancestors">("chronicles");
  const [selectedSnapshotId, setSelectedSnapshotId] = useState<string | null>(null);
  const [selectedSeasonFilter, setSelectedSeasonFilter] = useState<string>("all");
  const [copiedEpoch, setCopiedEpoch] = useState(false);
  const [copiedSnapshot, setCopiedSnapshot] = useState(false);

  const activeSnapshot =
    snapshots.find((s) => s.id === selectedSnapshotId) || (snapshots.length > 0 ? snapshots[0] : null);

  const filteredSnapshots = snapshots.filter((s) => {
    if (selectedSeasonFilter !== "all" && s.season !== selectedSeasonFilter) return false;
    return true;
  });

  const exportEpochText = () => {
    if (!epochSummary) return "";
    const lines = [
      `==================================================`,
      `CHRONICLES OF THE UNKNOWN — HISTORICAL EPOCH ANNAL`,
      `==================================================`,
      `Epoch Period: Years ${epochSummary.start_year} to ${epochSummary.end_year} (${epochSummary.total_snapshots} Seasons)`,
      `Dominant Sects: ${epochSummary.dominant_realm_sects.join(", ") || "Emerging Sects"}`,
      `Tournaments Concluded: ${epochSummary.total_tournaments_held}`,
      `Ancient Ruins Conquered: ${epochSummary.total_ruins_conquered}`,
      ``,
      `--- Epoch Narrative ---`,
      epochSummary.epoch_narrative,
      ``,
      `Exported on ${new Date().toISOString()}`,
    ];
    return lines.join("\n");
  };

  const exportSnapshotText = (snap: SeasonalRealmSnapshot) => {
    const lines = [
      `==================================================`,
      `REALM CHRONICLE: YEAR ${snap.year}, ${snap.season.toUpperCase()} SEASON`,
      `==================================================`,
      `Narrative: "${snap.realm_chronicle}"`,
      ``,
      `--- Major Turning Points ---`,
      ...(snap.major_milestone_headlines.map((h, i) => `${i + 1}. ${h}`) || []),
      ``,
      `--- Sect Renown Rankings ---`,
      ...(snap.sect_records.map(
        (r, i) =>
          `#${i + 1} ${r.sect_name} (${r.historical_title}) | Prestige: ${r.accumulated_prestige.toFixed(1)} | Landmarks: ${r.landmarks_controlled} | Tourneys: ${r.tournaments_won} | Ruins: ${r.ruins_conquered} | Feuds Won: ${r.feuds_won}`
      ) || []),
      ``,
      `Exported on ${new Date().toISOString()}`,
    ];
    return lines.join("\n");
  };

  const handleCopyEpoch = async () => {
    const text = exportEpochText();
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(text);
      setCopiedEpoch(true);
      setTimeout(() => setCopiedEpoch(false), 2000);
    }
  };

  const handleDownloadSnapshot = (snap: SeasonalRealmSnapshot) => {
    const text = exportSnapshotText(snap);
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `realm-chronicle-year-${snap.year}-${snap.season}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCopySnapshot = async (snap: SeasonalRealmSnapshot) => {
    const text = exportSnapshotText(snap);
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(text);
      setCopiedSnapshot(true);
      setTimeout(() => setCopiedSnapshot(false), 2000);
    }
  };

  const handleSelectAncestorEra = (year: number, season?: string) => {
    setActiveArchiveTab("chronicles");
    if (season) {
      setSelectedSeasonFilter(season);
    }
    const matchingSnapshot = snapshots.find(
      (s) => s.year === year && (!season || s.season === season)
    );
    if (matchingSnapshot) {
      setSelectedSnapshotId(matchingSnapshot.id);
    } else {
      const matchingYear = snapshots.find((s) => s.year === year);
      if (matchingYear) {
        setSelectedSnapshotId(matchingYear.id);
      }
    }
  };

  return (
    <AppShell
      headerTitle="Realm Archive"
      headerSubtitle="Multi-year seasonal chronicles and historical epoch annals"
    >
      <div className="mx-auto max-w-6xl space-y-8">
        {/* Navigation Tabs */}
        <div className="flex flex-wrap items-center gap-2 border-b border-[var(--border-subtle)] pb-4">
          <button
            type="button"
            onClick={() => setActiveArchiveTab("chronicles")}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
              activeArchiveTab === "chronicles"
                ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] border border-[var(--jade)]"
                : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            <History className="h-4 w-4" />
            <span>Seasonal Chronicles &amp; Epochs</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveArchiveTab("dossier")}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
              activeArchiveTab === "dossier"
                ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] border border-[var(--gold)]"
                : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            <Crown className="h-4 w-4" />
            <span>Public Sect Dossier &amp; Legacy</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveArchiveTab("ancestors")}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
              activeArchiveTab === "ancestors"
                ? "bg-[rgba(142,110,210,0.15)] text-[#b89eed] border border-[#a686e0]"
                : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            <Mountain className="h-4 w-4" />
            <span>Memorial Hall of Ancestors</span>
          </button>
        </div>

        {(snapshotsQuery.isError || epochQuery.isError || dossierQuery.isError || events.isError || agents.isError) && (
          <div role="alert" className="space-y-3 rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
            {snapshotsQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Archive snapshots could not be loaded{snapshots.length ? "; showing the last available records." : "."}</p><button type="button" onClick={() => void snapshotsQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><History className="h-4 w-4" /> Retry snapshots</button></div>}
            {epochQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Epoch summary could not be loaded{epochSummary ? "; showing the last available summary." : "."}</p><button type="button" onClick={() => void epochQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><History className="h-4 w-4" /> Retry epoch summary</button></div>}
            {dossierQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Public sect dossier could not be loaded{dossier ? "; showing the last available dossier." : "."}</p><button type="button" onClick={() => void dossierQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><Crown className="h-4 w-4" /> Retry dossier</button></div>}
            {events.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Archive events could not be refreshed{events.data?.length ? "; showing the last available events." : "."}</p><button type="button" onClick={() => void events.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><History className="h-4 w-4" /> Retry events</button></div>}
            {agents.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Archive participant names could not be refreshed{agents.data?.length ? "; showing the last available roster." : "."}</p><button type="button" onClick={() => void agents.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><History className="h-4 w-4" /> Retry roster</button></div>}
          </div>
        )}
        {(snapshotsLoading && !snapshotsQuery.data || epochQuery.isPending && !epochSummary || dossierQuery.isPending && !dossier) && (
          <p role="status" className="text-xs text-[var(--text-secondary)]">Loading archive records…</p>
        )}

        {activeArchiveTab === "ancestors" ? (
          <MemorialHall sectName={sect?.name} onSelectEra={handleSelectAncestorEra} />
        ) : activeArchiveTab === "dossier" ? (
          <div className="space-y-8">
            {/* Dossier Hero Banner */}
            <div className="relative overflow-hidden rounded-2xl border border-[rgba(217,160,91,0.35)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-6 shadow-lg sm:p-8">
              <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
                <div className="space-y-3 max-w-2xl">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-3 py-0.5 text-[10px] font-mono font-bold uppercase tracking-widest text-[var(--gold)]">
                      <Crown className="h-3.5 w-3.5" />
                      Public Sect Dossier
                    </span>
                    <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2.5 py-0.5 text-[10px] font-mono text-[var(--jade)]">
                      {dossier?.tradition_stage ? `${titleCase(dossier.tradition_stage)} Stage` : dossierQuery.isError ? "Stage unavailable" : dossierQuery.isPending ? "Loading stage…" : "Emerging"}
                    </span>
                  </div>

                  <h2 className="font-serif text-2xl font-bold tracking-tight text-[var(--text-primary)] sm:text-3xl">
                    {dossier?.sect_name || sect?.name || "The Living Sect"}
                  </h2>
                  <p className="font-serif italic text-sm text-[var(--gold)]">
                    &ldquo;{dossier?.historical_title || (dossierQuery.isError ? "Historical title unavailable" : dossierQuery.isPending ? "Loading historical title…" : "No historical title recorded")}&rdquo;
                    </p>
                  <p className="text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
                      {dossier?.world_reputation_summary ||
                        (dossierQuery.isError ? "Public reputation summary unavailable." : dossierQuery.isPending ? "Loading public reputation summary…" : "No public reputation summary has entered the record yet.")}
                  </p>
                </div>

                <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-5 text-center min-w-[200px]">
                  <span className="text-[10px] uppercase font-mono tracking-widest text-[var(--text-muted)] block">
                    Accumulated Prestige
                  </span>
                  <p className="font-mono text-3xl font-bold text-[var(--gold)] mt-1">
                    {dossierQuery.isError || dossierQuery.isPending ? "—" : Math.round(dossier?.accumulated_prestige || 0)}
                  </p>
                  <p className="text-[11px] text-[var(--text-secondary)] mt-1">
                    {dossierQuery.isError ? "Dossier unavailable" : dossierQuery.isPending ? "Loading dossier…" : `${titleCase(dossier?.tier || sect?.tier || "Mortal")} Tier Footprint`}
                  </p>
                </div>
              </div>
            </div>

            {/* Footprint Counters */}
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-5 text-center">
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
                <Handshake className="h-5 w-5 mx-auto text-[var(--jade)] mb-1" />
                <span className="font-mono text-xl font-bold text-[var(--text-primary)]">
                  {dossierMetric(dossier?.active_treaties_count)}
                </span>
                <p className="text-[10px] font-mono uppercase text-[var(--text-muted)] mt-0.5">Active Accords</p>
              </div>
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
                <Landmark className="h-5 w-5 mx-auto text-[var(--gold)] mb-1" />
                <span className="font-mono text-xl font-bold text-[var(--text-primary)]">
                  {dossierMetric(dossier?.landmarks_controlled_count)}
                </span>
                <p className="text-[10px] font-mono uppercase text-[var(--text-muted)] mt-0.5">Landmarks Held</p>
              </div>
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
                <Trophy className="h-5 w-5 mx-auto text-[var(--gold)] mb-1" />
                <span className="font-mono text-xl font-bold text-[var(--text-primary)]">
                  {dossierMetric(dossier?.tournaments_won_count)}
                </span>
                <p className="text-[10px] font-mono uppercase text-[var(--text-muted)] mt-0.5">Tourney Laurels</p>
              </div>
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
                <Compass className="h-5 w-5 mx-auto text-[var(--cinnabar)] mb-1" />
                <span className="font-mono text-xl font-bold text-[var(--text-primary)]">
                  {dossierMetric(dossier?.ruins_conquered_count)}
                </span>
                <p className="text-[10px] font-mono uppercase text-[var(--text-muted)] mt-0.5">Ruins Conquered</p>
              </div>
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 col-span-2 sm:col-span-1">
                <Swords className="h-5 w-5 mx-auto text-[#8bb0c2] mb-1" />
                <span className="font-mono text-xl font-bold text-[var(--text-primary)]">
                  {dossierMetric(dossier?.feuds_won_count)}
                </span>
                <p className="text-[10px] font-mono uppercase text-[var(--text-muted)] mt-0.5">Feuds Resolved</p>
              </div>
            </div>

            {/* Alliance & Rivalry World Impact Summary */}
            <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 space-y-3 shadow-sm">
              <div className="flex items-center gap-2 text-[var(--gold)]">
                <Scroll className="h-4 w-4" />
                <h3 className="font-serif text-sm font-bold uppercase tracking-wider">
                  Rivalry &amp; Alliance World Impact
                </h3>
              </div>
                  <p className="text-xs text-[var(--text-secondary)] leading-relaxed sm:text-sm">
                    {dossier?.alliance_rivalry_summary ||
                      (dossierQuery.isError ? "Alliance and rivalry summary unavailable." : dossierQuery.isPending ? "Loading alliance and rivalry summary…" : "No alliance or rivalry summary has entered the record yet.")}
              </p>
            </section>

            {/* Long-Term Milestone Surfaces */}
            <section className="space-y-3">
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
                <h3 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Long-Term Sect Milestones
                </h3>
                <span className="text-[11px] font-mono text-[var(--text-muted)]">
                  {dossier?.legacy_milestones?.length || 0} Milestones
                </span>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                {dossierQuery.isError || dossierQuery.isPending ? (
                  <p className="text-xs text-[var(--text-muted)]">{dossierQuery.isError ? "Historical milestones are unavailable." : "Loading historical milestones…"}</p>
                ) : (dossier?.legacy_milestones || []).map((milestone, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4"
                  >
                    <Sparkles className="h-4 w-4 text-[var(--gold)] shrink-0 mt-0.5" />
                    <p className="text-xs text-[var(--text-primary)] font-medium leading-relaxed">{milestone}</p>
                  </div>
                ))}
              </div>
            </section>

            {/* Long-Horizon Turning Points & Recall References */}
            <section className="space-y-4">
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
                <div>
                  <h3 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)]">
                    Long-Horizon Recall References
                  </h3>
                  <p className="text-xs text-[var(--text-muted)] mt-0.5">
                    Foundational turning points that forged the sect&apos;s memory across seasons and sessions.
                  </p>
                </div>
              </div>

              {dossier?.long_horizon_recall_references && dossier.long_horizon_recall_references.length > 0 ? (
                <div className="space-y-3">
                  {dossier.long_horizon_recall_references.map((ref) => (
                    <article
                      key={ref.event_id}
                      className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.1)] px-2 py-0.5 text-[9px] font-mono font-bold uppercase text-[var(--gold)]">
                            {titleCase(ref.event_type)}
                          </span>
                          <time className="font-mono text-[11px] text-[var(--text-muted)]">
                            {new Date(ref.occurred_at).toLocaleDateString()}
                          </time>
                        </div>
                        <h4 className="font-serif text-sm font-bold text-[var(--text-primary)]">{ref.headline}</h4>
                        <p className="text-xs text-[var(--text-secondary)] font-serif italic">{ref.significance}</p>
                      </div>

                      <Link
                        href={`/story-chains/${ref.event_id}`}
                        className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--jade)] hover:border-[var(--jade)] transition-all shrink-0"
                      >
                        <span>Recall Thread</span>
                        <ChevronRight className="h-3.5 w-3.5" />
                      </Link>
                    </article>
                  ))}
                </div>
              ) : (
                <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-xs text-[var(--text-muted)]">
                  The sect is still in its founding era. As seasons advance, multi-session turning points will be recorded here.
                </div>
              )}
            </section>
          </div>
        ) : (
          <div className="space-y-8">
            {events.isPending && !events.data && <p role="status" className="text-xs text-[var(--text-secondary)]">Loading canonical archive events…</p>}
            {events.isError && !events.data?.length ? (
              <p className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-sm text-[var(--text-muted)]">The timeline is unavailable until canonical events can be read.</p>
            ) : !events.isPending ? (
              <ArchiveMilestoneTimeline events={events.data || []} agents={agents.data || []} />
            ) : null}

            {/* Epoch Overview Hero Banner */}
            {epochSummary && (
              <div className="relative overflow-hidden rounded-2xl border border-[var(--border-strong)] bg-gradient-to-r from-[rgba(217,160,91,0.12)] via-[var(--surface)] to-[rgba(118,170,152,0.08)] p-6 shadow-md sm:p-8">
                <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
                  <div className="space-y-3 max-w-2xl">
                    <div className="flex flex-wrap items-center gap-2">
                      <div className="inline-flex items-center gap-2 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-3 py-1 text-[11px] font-mono font-bold uppercase tracking-widest text-[var(--gold)]">
                        <History className="h-3.5 w-3.5" />
                        <span>Historical Epoch Record (Years {epochSummary.start_year}–{epochSummary.end_year})</span>
                      </div>
                      <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2.5 py-0.5 text-[10px] font-mono text-[var(--gold)]">
                        {estimateReadingTime(epochSummary.epoch_narrative)}
                      </span>
                    </div>
                    <h2 className="font-serif text-xl font-bold tracking-tight text-[var(--text-primary)] sm:text-2xl">
                      Annals of the Living Realm
                    </h2>
                    <p className="text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
                      {epochSummary.epoch_narrative}
                    </p>

                    <div className="pt-2 flex items-center gap-3">
                      <button
                        type="button"
                        onClick={handleCopyEpoch}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--gold)] bg-[rgba(217,160,91,0.1)] px-3 py-1.5 text-xs font-semibold text-[var(--gold)] hover:bg-[rgba(217,160,91,0.2)] active:scale-95 transition-all"
                      >
                        {copiedEpoch ? (
                          <>
                            <Check className="h-3.5 w-3.5" />
                            <span>Copied Annal!</span>
                          </>
                        ) : (
                          <>
                            <Copy className="h-3.5 w-3.5" />
                            <span>Export Epoch Annal</span>
                          </>
                        )}
                      </button>
                    </div>
                  </div>

                  <p className="max-w-xl border-l-2 border-[var(--gold)] pl-4 text-sm leading-6 text-[var(--text-secondary)]">
                    {epochSummary.total_snapshots} seasons have left a record. The names below are
                    remembered for the traditions, people, and turning points they carried forward.
                  </p>
                </div>
              </div>
            )}

        {/* Multi-Year Timeline Navigation & Filters */}
        <div className="space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-4">
            <div className="flex items-center gap-2">
              <Scroll className="h-4 w-4 text-[var(--gold)]" />
              <h3 className="font-serif text-sm font-semibold uppercase tracking-wider text-[var(--text-primary)]">
                Seasonal Snapshots
              </h3>
            </div>

            <div className="flex items-center gap-2 overflow-x-auto no-scrollbar">
              {["all", "spring", "summer", "autumn", "winter"].map((season) => (
                <button
                  type="button"
                  key={season}
                  onClick={() => setSelectedSeasonFilter(season)}
                  className={`min-h-8 shrink-0 rounded-full border px-3 text-xs capitalize transition-all ${
                    selectedSeasonFilter === season
                      ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] text-[var(--gold)] font-medium"
                      : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
                  }`}
                >
                  {season}
                </button>
              ))}
            </div>
          </div>

          {/* Horizontal Snapshot Card Carousel */}
          <div className="flex gap-3 overflow-x-auto pb-2 no-scrollbar">
            {snapshotsLoading ? (
              <div className="py-6 text-xs text-[var(--text-muted)]">Loading historical chronicles...</div>
              ) : snapshotsQuery.isError && snapshots.length === 0 ? (
                <div role="alert" className="py-6 text-xs text-[var(--text-muted)]">Snapshot state is unavailable until the archive can be read.</div>
              ) : filteredSnapshots.length === 0 ? (
              <div className="py-6 text-xs text-[var(--text-muted)] italic">No snapshots for selected filter.</div>
            ) : (
              filteredSnapshots.map((s) => {
                const isSelected = activeSnapshot?.id === s.id;
                return (
                  <button
                    type="button"
                    key={s.id}
                    onClick={() => setSelectedSnapshotId(s.id)}
                    className={`flex min-w-[220px] flex-col justify-between rounded-xl border p-4 text-left transition-all ${
                      isSelected
                        ? "border-[var(--gold)] bg-[var(--surface-raised)] ring-1 ring-[var(--gold)] shadow-md"
                        : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--border-strong)]"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs font-bold text-[var(--text-primary)]">
                        Year {s.year}
                      </span>
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[9px] font-mono font-bold uppercase ${seasonColor(
                          s.season
                        )}`}
                      >
                        {s.season}
                      </span>
                    </div>
                    <p className="mt-3 text-xs font-medium text-[var(--text-secondary)]">
                      Remembered continuity
                    </p>
                    <p className="mt-1 text-[11px] leading-5 text-[var(--text-primary)]">
                      {s.sect_records[0]?.seasonal_legacy_summary || "A chapter of the realm remains to be written."}
                    </p>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* ACTIVE SNAPSHOT DETAIL VIEW */}
        {activeSnapshot && (
          <div className="space-y-6 rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 sm:p-8 shadow-sm">
            {/* Snapshot Header */}
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase ${seasonColor(
                      activeSnapshot.season
                    )}`}
                  >
                    {activeSnapshot.season} Season
                  </span>
                  <span className="font-mono text-xs font-semibold text-[var(--text-muted)]">
                    Year {activeSnapshot.year}
                  </span>
                </div>
                <h3 className="mt-1 font-serif text-lg font-bold text-[var(--text-primary)] sm:text-xl">
                  Realm Record of Year {activeSnapshot.year}, {activeSnapshot.season.toUpperCase()}
                </h3>
              </div>

              {/* Action Buttons for Sharing/Exporting Active Snapshot */}
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleCopySnapshot(activeSnapshot)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--text-primary)] hover:border-[var(--jade)] hover:text-[var(--jade)] active:scale-95 transition-all"
                >
                  {copiedSnapshot ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-[var(--jade)]" />
                      <span>Copied!</span>
                    </>
                  ) : (
                    <>
                      <Share2 className="h-3.5 w-3.5 text-[var(--gold)]" />
                      <span>Share Chronicle</span>
                    </>
                  )}
                </button>
                <button
                  type="button"
                  onClick={() => handleDownloadSnapshot(activeSnapshot)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--jade)] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#5f8f80] active:scale-95 transition-all shadow-sm"
                >
                  <Download className="h-3.5 w-3.5" />
                  <span>Download .txt</span>
                </button>
              </div>
            </div>

            {/* Narrative Prose Box */}
            <div className="rounded-xl border border-[rgba(118,170,152,0.2)] bg-[rgba(118,170,152,0.05)] p-5 space-y-2">
              <div className="flex items-center justify-between text-[11px] font-mono text-[var(--text-muted)] border-b border-[var(--border-subtle)] pb-2">
                <span className="flex items-center gap-1.5 text-[var(--jade)] font-medium">
                  <BookOpen className="h-3.5 w-3.5" /> Seasonal Record
                </span>
                <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2 py-0.5 text-[10px] text-[var(--gold)]">
                  {estimateReadingTime(activeSnapshot.realm_chronicle)}
                </span>
              </div>
              <p className="font-serif text-sm leading-relaxed text-[var(--text-primary)] italic">
                &ldquo;{activeSnapshot.realm_chronicle}&rdquo;
              </p>
            </div>

            {/* Milestone Headlines */}
            {activeSnapshot.major_milestone_headlines.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Major Historical Turning Points
                </p>
                <div className="grid gap-2 sm:grid-cols-2">
                  {activeSnapshot.major_milestone_headlines.map((headline, idx) => (
                    <div
                      key={idx}
                      className="flex items-center gap-2.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs text-[var(--text-secondary)]"
                    >
                      <Sparkles className="h-3.5 w-3.5 shrink-0 text-[var(--gold)]" />
                      <span className="leading-snug">{headline}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Seasonal Tournaments & Martial Duels Chronicle */}
            {(() => {
              const tournamentEvents = (events.data || []).filter(
                (e) =>
                  e.event_type.includes("tournament") ||
                  e.event_type.includes("duel") ||
                  e.event_type.includes("circuit") ||
                  e.event_type.includes("competition")
              );

              return (
                <div className="space-y-3">
                  <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
                    <div className="flex items-center gap-2">
                      <Trophy className="h-4 w-4 text-[var(--gold)]" />
                      <h4 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
                        Martial Circuits &amp; Tournament Annals
                      </h4>
                    </div>
                    <span className="text-[10px] font-mono text-[var(--text-muted)]">
                      {tournamentEvents.length > 0 ? `${tournamentEvents.length} Recorded Duels` : "Seasonal Circuit"}
                    </span>
                  </div>

                  {tournamentEvents.length > 0 ? (
                    <div className="grid gap-3 sm:grid-cols-2">
                      {tournamentEvents.map((tEvt) => {
                        const winner = tEvt.context?.winner_name as string | undefined;
                        const runnerUp = tEvt.context?.runner_up_name as string | undefined;
                        const scene = tEvt.context?.scene as string | undefined;
                        const consequence = tEvt.context?.consequence as string | undefined;

                        return (
                          <article
                            key={tEvt.id}
                            className="rounded-xl border border-[rgba(217,160,91,0.25)] bg-[linear-gradient(145deg,rgba(26,22,18,0.9),rgba(20,24,26,0.9))] p-4 space-y-2 flex flex-col justify-between"
                          >
                            <div>
                              <div className="flex items-center justify-between gap-2">
                                <span className="inline-flex items-center gap-1 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2 py-0.5 text-[9px] font-mono text-[var(--gold)]">
                                  <Swords className="h-3 w-3" />
                                  Martial Bout
                                </span>
                                <span className="text-[10px] font-mono text-[var(--text-muted)]">
                                  {new Date(tEvt.occurred_at).toLocaleDateString()}
                                </span>
                              </div>

                              <h5 className="font-serif text-sm font-bold text-[var(--text-primary)] mt-2">
                                {winner && runnerUp ? `${winner} vs ${runnerUp}` : titleCase(tEvt.event_type)}
                              </h5>

                              <p className="text-xs text-[var(--text-secondary)] font-serif italic leading-relaxed mt-1">
                                &ldquo;{consequence || scene || "Disciples gathered before the central arena to witness the decisive match."}&rdquo;
                              </p>
                            </div>

                            <div className="border-t border-[var(--border-subtle)] pt-2 mt-2 flex items-center justify-between text-[11px]">
                              <span className="text-[var(--jade)] font-medium">
                                {winner ? `Victor: ${winner}` : "Match Concluded"}
                              </span>
                              <Link
                                href={`/story-chains/${tEvt.id}`}
                                className="inline-flex items-center gap-1 text-[10px] font-semibold text-[var(--gold)] hover:underline"
                              >
                                <span>Duel thread</span>
                                <ChevronRight className="h-3 w-3" />
                              </Link>
                            </div>
                          </article>
                        );
                      })}
                    </div>
                  ) : (
                    <div className="rounded-xl border border-dashed border-[var(--border-strong)] bg-[var(--surface-raised)] p-4 text-xs text-[var(--text-muted)] flex items-start gap-3">
                      <Trophy className="h-4 w-4 text-[var(--gold)] shrink-0 mt-0.5" />
                      <div>
                        <p className="font-serif font-semibold text-[var(--text-primary)]">Grand Martial Circuit</p>
                        <p className="mt-0.5 text-[11px] leading-relaxed">
                          Tournament laurels throughout this season were contested under regional rules, shaping prestige gravity across all competing halls.
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              );
            })()}

            {/* Historical sect records, presented as legacy rather than rankings. */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  What the sects became
                </p>
                <span className="text-[11px] text-[var(--text-muted)]">
                  {activeSnapshot.sect_records.length} histories
                </span>
              </div>

              <div className="grid gap-3 md:grid-cols-2">
                {activeSnapshot.sect_records.map((rec) => (
                  <article key={rec.sect_id} className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
                    <div className="flex items-start gap-3">
                      <Crown className="mt-1 h-4 w-4 shrink-0 text-[var(--gold)]" />
                      <div>
                        <h4 className="font-serif text-base font-semibold text-[var(--text-primary)]">{rec.sect_name}</h4>
                        <p className="mt-0.5 text-xs italic text-[var(--gold)]">{rec.historical_title}</p>
                        <p className="mt-3 text-xs leading-5 text-[var(--text-secondary)]">{rec.seasonal_legacy_summary}</p>
                        <p className="mt-3 text-[11px] leading-5 text-[var(--text-muted)]">
                          Remembered for {rec.active_traditions.join(", ") || "the deeds recorded in this season"}.
                        </p>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          </div>
        )}
          </div>
        )}
      </div>
    </AppShell>
  );
}

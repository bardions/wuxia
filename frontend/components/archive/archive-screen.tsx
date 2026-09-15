"use client";

import React, { useState } from "react";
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
import { useEpochSummary, usePlayer, useSnapshots } from "@/lib/hooks";
import type { SeasonalRealmSnapshot, SectHistoricalRecord } from "@/lib/types";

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

export function ArchiveScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const { data: snapshots = [], isLoading: snapshotsLoading } = useSnapshots();
  const { data: epochSummary, isLoading: epochLoading } = useEpochSummary();

  const [activeArchiveTab, setActiveArchiveTab] = useState<"chronicles" | "ancestors">("chronicles");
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

  return (
    <AppShell
      headerTitle="Realm Archive"
      headerSubtitle="Multi-year seasonal chronicles and historical epoch annals"
    >
      <div className="mx-auto max-w-6xl space-y-8">
        {/* Navigation Tabs */}
        <div className="flex items-center gap-2 border-b border-[var(--border-subtle)] pb-4">
          <button
            type="button"
            onClick={() => setActiveArchiveTab("chronicles")}
            className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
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
            onClick={() => setActiveArchiveTab("ancestors")}
            className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
              activeArchiveTab === "ancestors"
                ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] border border-[var(--gold)]"
                : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            <Crown className="h-4 w-4" />
            <span>Memorial Hall of Ancestors</span>
          </button>
        </div>

        {activeArchiveTab === "ancestors" ? (
          <MemorialHall sectName={sect?.name} />
        ) : (
          <div className="space-y-8">
            {/* Epoch Overview Hero Banner */}
            {epochSummary && (
              <div className="relative overflow-hidden rounded-2xl border border-[var(--border-strong)] bg-gradient-to-r from-[rgba(217,160,91,0.12)] via-[var(--surface)] to-[rgba(118,170,152,0.08)] p-6 shadow-md sm:p-8">
                <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
                  <div className="space-y-3 max-w-2xl">
                    <div className="inline-flex items-center gap-2 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-3 py-1 text-[11px] font-mono font-bold uppercase tracking-widest text-[var(--gold)]">
                      <History className="h-3.5 w-3.5" />
                      <span>Historical Epoch Record (Years {epochSummary.start_year}–{epochSummary.end_year})</span>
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

                  {/* Epoch Stats Grid */}
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                    <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-center">
                      <Calendar className="mx-auto h-4 w-4 text-[var(--gold)] mb-1" />
                      <p className="font-mono text-base font-bold text-[var(--text-primary)]">
                        {epochSummary.total_snapshots}
                      </p>
                      <p className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">Seasons Recorded</p>
                    </div>
                    <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-center">
                      <Trophy className="mx-auto h-4 w-4 text-[var(--gold)] mb-1" />
                      <p className="font-mono text-base font-bold text-[var(--jade)]">
                        {epochSummary.total_tournaments_held}
                      </p>
                      <p className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">Tournaments</p>
                    </div>
                    <div className="col-span-2 sm:col-span-1 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-center">
                      <Compass className="mx-auto h-4 w-4 text-[var(--gold)] mb-1" />
                      <p className="font-mono text-base font-bold text-[var(--cinnabar)]">
                        {epochSummary.total_ruins_conquered}
                      </p>
                      <p className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">Ruins Conquered</p>
                    </div>
                  </div>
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
                    <p className="mt-3 truncate text-xs font-medium text-[var(--text-secondary)]">
                      Top: {s.sect_records[0]?.sect_name || "Unknown"}
                    </p>
                    <p className="mt-1 font-mono text-[11px] text-[var(--gold)]">
                      {s.sect_records[0]?.accumulated_prestige.toFixed(1)} prestige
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
            <div className="rounded-xl border border-[rgba(118,170,152,0.2)] bg-[rgba(118,170,152,0.05)] p-5">
              <div className="flex items-start gap-3">
                <BookOpen className="h-5 w-5 shrink-0 text-[var(--jade)] mt-0.5" />
                <p className="font-serif text-sm leading-relaxed text-[var(--text-primary)] italic">
                  &ldquo;{activeSnapshot.realm_chronicle}&rdquo;
                </p>
              </div>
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

            {/* Ranked Sect Historical Records Table */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Sect Renown & Historical Standings
                </p>
                <span className="text-[11px] text-[var(--text-muted)]">
                  {activeSnapshot.sect_records.length} Recorded Sects
                </span>
              </div>

              <div className="overflow-x-auto rounded-xl border border-[var(--border-subtle)]">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[var(--border-subtle)] bg-[var(--surface-raised)] font-mono text-[10px] uppercase text-[var(--text-muted)]">
                    <tr>
                      <th className="px-4 py-3">Rank</th>
                      <th className="px-4 py-3">Sect & Historical Title</th>
                      <th className="px-4 py-3">Tier</th>
                      <th className="px-4 py-3">Prestige</th>
                      <th className="px-4 py-3">Landmarks</th>
                      <th className="px-4 py-3">Tournaments</th>
                      <th className="px-4 py-3">Ruins</th>
                      <th className="px-4 py-3">Feuds</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--surface)] font-mono">
                    {activeSnapshot.sect_records.map((rec, index) => {
                      const isFirst = index === 0;
                      return (
                        <tr key={rec.sect_id} className="hover:bg-[var(--surface-raised)] transition-colors">
                          <td className="px-4 py-3.5">
                            {isFirst ? (
                              <Crown className="h-4 w-4 text-[var(--gold)]" />
                            ) : (
                              <span className="text-[var(--text-muted)]">#{index + 1}</span>
                            )}
                          </td>
                          <td className="px-4 py-3.5 font-sans">
                            <p className="font-medium text-[var(--text-primary)]">{rec.sect_name}</p>
                            <p className="text-[11px] text-[var(--gold)] font-serif italic">
                              {rec.historical_title}
                            </p>
                          </td>
                          <td className="px-4 py-3.5 capitalize text-[var(--text-secondary)]">
                            {rec.tier}
                          </td>
                          <td className="px-4 py-3.5 font-bold text-[var(--jade)]">
                            {rec.accumulated_prestige.toFixed(1)}
                          </td>
                          <td className="px-4 py-3.5 text-[var(--text-primary)]">
                            {rec.landmarks_controlled}
                          </td>
                          <td className="px-4 py-3.5 text-[var(--text-primary)]">
                            {rec.tournaments_won}
                          </td>
                          <td className="px-4 py-3.5 text-[var(--text-primary)]">
                            {rec.ruins_conquered}
                          </td>
                          <td className="px-4 py-3.5 text-[var(--text-primary)]">
                            {rec.feuds_won}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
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

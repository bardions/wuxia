"use client";

import { useState } from "react";
import { Crown, History, Mountain } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { ArchiveChroniclesTab } from "@/components/archive/archive-chronicles-tab";
import { ArchiveDossierTab } from "@/components/archive/archive-dossier-tab";
import { MemorialHall } from "@/components/archive/memorial-hall";
import { getArchiveViewModel } from "@/components/archive/archive-view-model";
import { useAgents, useEpochSummary, useEvents, usePlayer, usePublicSectDossier, useSnapshots } from "@/lib/hooks";
import type { SeasonalRealmSnapshot } from "@/lib/types";

type ArchiveTab = "chronicles" | "dossier" | "ancestors";

export function ArchiveScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const snapshotsQuery = useSnapshots();
  const snapshots = snapshotsQuery.data || [];
  const epochQuery = useEpochSummary();
  const dossierQuery = usePublicSectDossier(sect?.id);
  const eventsQuery = useEvents(sect?.id);
  const agentsQuery = useAgents(sect?.id);
  const [activeTab, setActiveTab] = useState<ArchiveTab>("chronicles");
  const [selectedSnapshotId, setSelectedSnapshotId] = useState<string | null>(null);
  const [seasonFilter, setSeasonFilter] = useState("all");
  const [copiedEpoch, setCopiedEpoch] = useState(false);
  const [copiedSnapshot, setCopiedSnapshot] = useState(false);
  const { activeSnapshot, filteredSnapshots } = getArchiveViewModel({ snapshots, selectedSnapshotId, seasonFilter });

  const exportEpochText = () => {
    const epoch = epochQuery.data;
    if (!epoch) return "";
    return [
      "==================================================",
      "CHRONICLES OF THE UNKNOWN — HISTORICAL EPOCH ANNAL",
      "==================================================",
      `Epoch Period: Years ${epoch.start_year} to ${epoch.end_year} (${epoch.total_snapshots} Seasons)`,
      `Dominant Sects: ${epoch.dominant_realm_sects.join(", ") || "Emerging Sects"}`,
      `Tournaments Concluded: ${epoch.total_tournaments_held}`,
      `Ancient Ruins Conquered: ${epoch.total_ruins_conquered}`,
      "",
      "--- Epoch Narrative ---",
      epoch.epoch_narrative,
      "",
      `Exported on ${new Date().toISOString()}`,
    ].join("\n");
  };

  const exportSnapshotText = (snapshot: SeasonalRealmSnapshot) => [
    "==================================================",
    `REALM CHRONICLE: YEAR ${snapshot.year}, ${snapshot.season.toUpperCase()} SEASON`,
    "==================================================",
    `Narrative: "${snapshot.realm_chronicle}"`,
    "",
    "--- Major Turning Points ---",
    ...snapshot.major_milestone_headlines.map((headline, index) => `${index + 1}. ${headline}`),
    "",
    "--- Sect Renown Rankings ---",
    ...snapshot.sect_records.map((record, index) =>
      `#${index + 1} ${record.sect_name} (${record.historical_title}) | Prestige: ${record.accumulated_prestige.toFixed(1)} | Landmarks: ${record.landmarks_controlled} | Tourneys: ${record.tournaments_won} | Ruins: ${record.ruins_conquered} | Feuds Won: ${record.feuds_won}`,
    ),
    "",
    `Exported on ${new Date().toISOString()}`,
  ].join("\n");

  const handleCopyEpoch = async () => {
    const text = exportEpochText();
    if (!text || !navigator.clipboard) return;
    await navigator.clipboard.writeText(text);
    setCopiedEpoch(true);
    setTimeout(() => setCopiedEpoch(false), 2000);
  };

  const handleDownloadSnapshot = (snapshot: SeasonalRealmSnapshot) => {
    const url = URL.createObjectURL(new Blob([exportSnapshotText(snapshot)], { type: "text/plain;charset=utf-8" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `realm-chronicle-year-${snapshot.year}-${snapshot.season}.txt`;
    anchor.click();
    URL.revokeObjectURL(url);
  };

  const handleCopySnapshot = async (snapshot: SeasonalRealmSnapshot) => {
    if (!navigator.clipboard) return;
    await navigator.clipboard.writeText(exportSnapshotText(snapshot));
    setCopiedSnapshot(true);
    setTimeout(() => setCopiedSnapshot(false), 2000);
  };

  const handleSelectAncestorEra = (year: number, season?: string) => {
    setActiveTab("chronicles");
    if (season) setSeasonFilter(season);
    const snapshot = snapshots.find((item) => item.year === year && (!season || item.season === season))
      || snapshots.find((item) => item.year === year);
    if (snapshot) setSelectedSnapshotId(snapshot.id);
  };

  return (
    <AppShell headerTitle="Realm Archive" headerSubtitle="Multi-year seasonal chronicles and historical epoch annals">
      <div className="mx-auto max-w-6xl space-y-8">
        <div className="flex flex-wrap items-center gap-2 border-b border-[var(--border-subtle)] pb-4">
          <button type="button" onClick={() => setActiveTab("chronicles")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "chronicles" ? "border border-[var(--jade)] bg-[rgba(118,170,152,0.15)] text-[var(--jade)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}>
            <History className="h-4 w-4" /><span>Seasonal Chronicles &amp; Epochs</span>
          </button>
          <button type="button" onClick={() => setActiveTab("dossier")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "dossier" ? "border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] text-[var(--gold)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}>
            <Crown className="h-4 w-4" /><span>Public Sect Dossier &amp; Legacy</span>
          </button>
          <button type="button" onClick={() => setActiveTab("ancestors")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "ancestors" ? "border border-[#a686e0] bg-[rgba(142,110,210,0.15)] text-[#b89eed]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}>
            <Mountain className="h-4 w-4" /><span>Memorial Hall of Ancestors</span>
          </button>
        </div>

        {(snapshotsQuery.isError || epochQuery.isError || dossierQuery.isError || eventsQuery.isError || agentsQuery.isError) && (
          <div role="alert" className="space-y-3 rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
            {snapshotsQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Archive snapshots could not be loaded{snapshots.length ? "; showing the last available records." : "."}</p><button type="button" onClick={() => void snapshotsQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">Retry snapshots</button></div>}
            {epochQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Epoch summary could not be loaded{epochQuery.data ? "; showing the last available summary." : "."}</p><button type="button" onClick={() => void epochQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">Retry epoch summary</button></div>}
            {dossierQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Public sect dossier could not be loaded{dossierQuery.data ? "; showing the last available dossier." : "."}</p><button type="button" onClick={() => void dossierQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">Retry dossier</button></div>}
            {eventsQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Archive events could not be refreshed{eventsQuery.data?.length ? "; showing the last available events." : "."}</p><button type="button" onClick={() => void eventsQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">Retry events</button></div>}
            {agentsQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Archive participant names could not be refreshed{agentsQuery.data?.length ? "; showing the last available roster." : "."}</p><button type="button" onClick={() => void agentsQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">Retry roster</button></div>}
          </div>
        )}
        {(snapshotsQuery.isPending && !snapshotsQuery.data || epochQuery.isPending && !epochQuery.data || dossierQuery.isPending && !dossierQuery.data) && (
          <p role="status" className="text-xs text-[var(--text-secondary)]">Loading archive records…</p>
        )}

        {activeTab === "ancestors" ? (
          <MemorialHall sectName={sect?.name} onSelectEra={handleSelectAncestorEra} />
        ) : activeTab === "dossier" ? (
          <ArchiveDossierTab dossier={dossierQuery.data} sectName={sect?.name} sectTier={sect?.tier} isPending={dossierQuery.isPending} isError={dossierQuery.isError} />
        ) : (
          <ArchiveChroniclesTab
            events={eventsQuery.data || []}
            eventsLoading={eventsQuery.isPending}
            eventsError={eventsQuery.isError}
            agents={agentsQuery.data || []}
            epochSummary={epochQuery.data}
            snapshots={snapshots}
            snapshotsLoading={snapshotsQuery.isPending}
            snapshotsError={snapshotsQuery.isError}
            filteredSnapshots={filteredSnapshots}
            activeSnapshot={activeSnapshot}
            seasonFilter={seasonFilter}
            copiedEpoch={copiedEpoch}
            copiedSnapshot={copiedSnapshot}
            onSeasonFilterChange={setSeasonFilter}
            onSelectSnapshot={setSelectedSnapshotId}
            onCopyEpoch={() => void handleCopyEpoch()}
            onCopySnapshot={(snapshot) => void handleCopySnapshot(snapshot)}
            onDownloadSnapshot={handleDownloadSnapshot}
          />
        )}
      </div>
    </AppShell>
  );
}
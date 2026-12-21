"use client";

import { useState } from "react";
import { usePathname, useSearchParams } from "next/navigation";
import { Crown, History, Mountain } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { ArchiveChroniclesTab } from "@/components/archive/archive-chronicles-tab";
import { ArchiveDossierTab } from "@/components/archive/archive-dossier-tab";
import { MemorialHall } from "@/components/archive/memorial-hall";
import { getArchiveViewModel } from "@/components/archive/archive-view-model";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { useAgents, useEpochSummary, useEvents, usePlayer, usePublicSectDossier, useSnapshots } from "@/lib/hooks";
import { useOnlineStatus } from "@/lib/use-online-status";
import { createSearchStateHref } from "@/lib/url-search-state";
import type { SeasonalRealmSnapshot } from "@/lib/types";

type ArchiveTab = "chronicles" | "dossier" | "ancestors";
const archiveSeasons = ["spring", "summer", "autumn", "winter"];

export function ArchiveScreen() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const snapshotsQuery = useSnapshots();
  const snapshots = snapshotsQuery.data || [];
  const epochQuery = useEpochSummary();
  const dossierQuery = usePublicSectDossier(sect?.id);
  const eventsQuery = useEvents(sect?.id);
  const agentsQuery = useAgents(sect?.id);
  const isOnline = useOnlineStatus();
  const requestedTab = searchParams.get("tab");
  const activeTab: ArchiveTab = requestedTab === "dossier" || requestedTab === "ancestors" ? requestedTab : "chronicles";
  const requestedSeason = searchParams.get("season");
  const seasonFilter = requestedSeason && archiveSeasons.includes(requestedSeason) ? requestedSeason : "all";
  const selectedSnapshotId = searchParams.get("snapshot");
  const [copiedEpoch, setCopiedEpoch] = useState(false);
  const [copiedSnapshot, setCopiedSnapshot] = useState(false);
  const [exportError, setExportError] = useState("");
  const [manualExport, setManualExport] = useState("");
  const { activeSnapshot, filteredSnapshots } = getArchiveViewModel({ snapshots, selectedSnapshotId, seasonFilter });

  const updateSearchState = (updates: Record<string, string | null>, navigation: "push" | "replace" = "replace") => {
    const href = createSearchStateHref(pathname, searchParams, updates);
    if (navigation === "push") window.history.pushState(null, "", href);
    else window.history.replaceState(null, "", href);
  };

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

  const copyText = async (text: string, onCopied: () => void) => {
    setExportError("");
    setManualExport("");
    setCopiedEpoch(false);
    setCopiedSnapshot(false);
    if (!text) {
      setExportError("No recorded text is available to copy. Retry loading the record.");
      return;
    }
    try {
      if (!navigator.clipboard?.writeText) throw new Error("Clipboard is unavailable.");
      await navigator.clipboard.writeText(text);
      onCopied();
    } catch (error) {
      console.error("Annals clipboard export failed.", error);
      setExportError("Text could not be copied. Retry the copy button or select and copy the text below.");
      setManualExport(text);
    }
  };

  const handleCopyEpoch = () => copyText(exportEpochText(), () => {
    setCopiedEpoch(true);
    setTimeout(() => setCopiedEpoch(false), 2000);
  });

  const handleCopySnapshot = (snapshot: SeasonalRealmSnapshot) => copyText(exportSnapshotText(snapshot), () => {
    setCopiedSnapshot(true);
    setTimeout(() => setCopiedSnapshot(false), 2000);
  });

  const handleDownloadSnapshot = (snapshot: SeasonalRealmSnapshot) => {
    const text = exportSnapshotText(snapshot);
    setExportError("");
    setManualExport("");
    setCopiedEpoch(false);
    setCopiedSnapshot(false);
    let url: string | undefined;
    try {
      url = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `realm-chronicle-year-${snapshot.year}-${snapshot.season}.txt`;
      anchor.click();
    } catch (error) {
      console.error("Annals download could not be started.", error);
      setExportError("Download could not be started. Retry Download or select and copy the text below.");
      setManualExport(text);
    } finally {
      if (url) {
        const downloadUrl = url;
        setTimeout(() => URL.revokeObjectURL(downloadUrl), 1000);
      }
    }
  };

  const handleSelectAncestorEra = (year: number, season?: string) => {
    const snapshot = snapshots.find((item) => item.year === year && (!season || item.season === season))
      || snapshots.find((item) => item.year === year);
    updateSearchState({
      tab: "chronicles",
      season: snapshot?.season || season || null,
      snapshot: snapshot?.id || null,
    }, "push");
  };

  return (
    <AppShell headerTitle="Annals" headerSubtitle="Multi-year seasonal chronicles and historical epoch annals">
      <div className="mx-auto max-w-6xl space-y-8">
        <h1 className="font-serif text-3xl font-bold text-[var(--text-primary)]">Annals</h1>
        {(copiedEpoch || copiedSnapshot) && <p role="status" className="text-sm text-[var(--jade)]">
          {copiedEpoch ? "Epoch text copied." : "Chronicle text copied."}
        </p>}
        {exportError && (
          <div className="space-y-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
            <p role="alert" className="text-sm text-[var(--cinnabar)]">{exportError}</p>
            {manualExport && (
              <label className="block text-sm text-[var(--text-primary)]">
                Recorded export text
                <textarea readOnly value={manualExport} rows={8}
                  className="mt-2 w-full rounded border border-[var(--border-strong)] bg-[var(--surface-raised)] p-3 text-sm" />
              </label>
            )}
          </div>
        )}
        <div className="flex flex-wrap items-center gap-2 border-b border-[var(--border-subtle)] pb-4">
          <button type="button" onClick={() => updateSearchState({ tab: "chronicles" }, "push")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "chronicles" ? "border border-[var(--jade)] bg-[rgba(118,170,152,0.15)] text-[var(--jade)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}>
            <History className="h-4 w-4" /><span>Seasonal Chronicles &amp; Epochs</span>
          </button>
          <button type="button" onClick={() => updateSearchState({ tab: "dossier" }, "push")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "dossier" ? "border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] text-[var(--gold)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}>
            <Crown className="h-4 w-4" /><span>Public Sect Dossier &amp; Legacy</span>
          </button>
          <button type="button" onClick={() => updateSearchState({ tab: "ancestors" }, "push")} className={`flex min-h-11 items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "ancestors" ? "border border-[var(--jade)] bg-[var(--surface-selected)] text-[var(--jade)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}>
            <Mountain className="h-4 w-4" /><span>Memorial Hall of Ancestors</span>
          </button>
        </div>

        {(snapshotsQuery.isError || epochQuery.isError || dossierQuery.isError || eventsQuery.isError || agentsQuery.isError) && (
          <div className="space-y-2">
            {snapshotsQuery.isError && <AsyncStateNotice kind={snapshotsQuery.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={snapshotsQuery.data !== undefined ? "Archive snapshot refresh failed; cached results are unchanged." : isOnline ? "Archive snapshots could not be loaded." : "Archive snapshots are not available offline."} onRetry={isOnline ? () => void snapshotsQuery.refetch() : undefined} retryLabel="Retry snapshots" />}
            {epochQuery.isError && <AsyncStateNotice kind={epochQuery.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={epochQuery.data !== undefined ? "Epoch summary refresh failed; cached results are unchanged." : isOnline ? "Epoch summary could not be loaded." : "Epoch summary is not available offline."} onRetry={isOnline ? () => void epochQuery.refetch() : undefined} retryLabel="Retry epoch summary" />}
            {dossierQuery.isError && <AsyncStateNotice kind={dossierQuery.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={dossierQuery.data !== undefined ? "Public sect dossier refresh failed; cached results are unchanged." : isOnline ? "Public sect dossier could not be loaded." : "Public sect dossier is not available offline."} onRetry={isOnline ? () => void dossierQuery.refetch() : undefined} retryLabel="Retry dossier" />}
            {eventsQuery.isError && <AsyncStateNotice kind={eventsQuery.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={eventsQuery.data !== undefined ? "Archive event refresh failed; cached results are unchanged." : isOnline ? "Archive events could not be refreshed." : "Archive events are not available offline."} onRetry={isOnline ? () => void eventsQuery.refetch() : undefined} retryLabel="Retry events" />}
            {agentsQuery.isError && <AsyncStateNotice kind={agentsQuery.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={agentsQuery.data !== undefined ? "Archive participant refresh failed; cached results are unchanged." : isOnline ? "Archive participant names could not be refreshed." : "Archive participant names are not available offline."} onRetry={isOnline ? () => void agentsQuery.refetch() : undefined} retryLabel="Retry roster" />}
          </div>
        )}
        {(snapshotsQuery.isPending && !snapshotsQuery.data || epochQuery.isPending && !epochQuery.data || dossierQuery.isPending && !dossierQuery.data || eventsQuery.isPending && !eventsQuery.data || agentsQuery.isPending && !agentsQuery.data) && (
          <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading archive records…" : "Archive records may be unavailable offline unless already cached."} />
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
            eventsHasData={eventsQuery.data !== undefined}
            agents={agentsQuery.data || []}
            epochSummary={epochQuery.data}
            snapshots={snapshots}
            snapshotsLoading={snapshotsQuery.isPending}
            snapshotsError={snapshotsQuery.isError}
            snapshotsHasData={snapshotsQuery.data !== undefined}
            filteredSnapshots={filteredSnapshots}
            activeSnapshot={activeSnapshot}
            seasonFilter={seasonFilter}
            copiedEpoch={copiedEpoch}
            copiedSnapshot={copiedSnapshot}
            onSeasonFilterChange={(season) => updateSearchState({ season: season === "all" ? null : season, snapshot: null })}
            onSelectSnapshot={(snapshotId) => updateSearchState({ snapshot: snapshotId }, "push")}
            onCopyEpoch={() => void handleCopyEpoch()}
            onCopySnapshot={(snapshot) => void handleCopySnapshot(snapshot)}
            onDownloadSnapshot={handleDownloadSnapshot}
          />
        )}
      </div>
    </AppShell>
  );
}
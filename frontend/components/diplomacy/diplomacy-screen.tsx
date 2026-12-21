"use client";

import { useMemo, useRef, useState } from "react";
import { usePathname, useSearchParams } from "next/navigation";
import {
  Compass,
  Handshake,
  Landmark,
  Plus,
  Swords,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import {
  LandmarksPanel,
  RivalsPanel,
  TreatyProposalDialog,
  TreatiesPanel,
  WorldFeedPanel,
} from "@/components/diplomacy/diplomacy-panels";
import { getDiplomacyViewModel } from "@/components/diplomacy/diplomacy-view-model";
import {
  mutationMessage,
  useEvents,
  usePlayer,
  useProposeTreaty,
  useRegionalLandmarks,
  useRivalSects,
  useTreaties,
  useWorldFeed,
} from "@/lib/hooks";
import type { RegionalLandmarkInfluence, RivalSectRelation } from "@/lib/types";
import { useOnlineStatus } from "@/lib/use-online-status";
import { createSearchStateHref } from "@/lib/url-search-state";

type Tab = "treaties" | "rivals" | "world_feed" | "landmarks";
const diplomacyTabs: Tab[] = ["treaties", "rivals", "world_feed", "landmarks"];
const worldFeedFilters = ["all", "discovery", "rival_move", "landmark_contest", "treaty_update", "rumor"];

const treatyKindLabel = (kind: string) => kind.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
const targetNames: Record<string, string> = {
  "rival-1": "Azure Crane Pavilion",
  "rival-2": "Iron Lotus Sect",
  "rival-3": "Viper Nest Pavilion",
};

export function DiplomacyScreen() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const treatiesQuery = useTreaties(sect?.id);
  const landmarksQuery = useRegionalLandmarks();
  const rivalsQuery = useRivalSects(sect?.id);
  const worldFeedQuery = useWorldFeed(sect?.id);
  const eventsQuery = useEvents(sect?.id);
  const proposeMutation = useProposeTreaty();
  const isOnline = useOnlineStatus();

  const treaties = treatiesQuery.data || [];
  const landmarks = landmarksQuery.data || [];
  const rivals = rivalsQuery.data || [];
  const worldFeed = worldFeedQuery.data || [];
  const events = eventsQuery.data || [];

  const requestedTab = searchParams.get("tab");
  const activeTab: Tab = diplomacyTabs.includes(requestedTab as Tab) ? requestedTab as Tab : "treaties";
  const [landmarkViewMode, setLandmarkViewMode] = useState<"map" | "grid">("map");
  const requestedRegion = searchParams.get("region");
  const selectedRegion = requestedRegion && landmarks.some((landmark) => landmark.region_name === requestedRegion) ? requestedRegion : "all";
  const requestedFeedFilter = searchParams.get("feedType");
  const feedFilter = requestedFeedFilter && worldFeedFilters.includes(requestedFeedFilter) ? requestedFeedFilter : "all";
  const [selectedLandmark, setSelectedLandmark] = useState<RegionalLandmarkInfluence | null>(null);
  const [isProposeOpen, setIsProposeOpen] = useState(false);
  const [treatyKind, setTreatyKind] = useState("trade_agreement");
  const [targetSectName, setTargetSectName] = useState("Azure Crane Pavilion");
  const [targetSectId, setTargetSectId] = useState("rival-1");
  const [durationDays, setDurationDays] = useState(30);
  const [sharedMastery, setSharedMastery] = useState("scholar");
  const [proposalSuccess, setProposalSuccess] = useState<string | null>(null);
  const [proposalError, setProposalError] = useState<string | null>(null);
  const proposalAttempt = useRef<{ fingerprint: string; idempotencyKey: string } | null>(null);

  const updateSearchState = (updates: Record<string, string | null>, navigation: "push" | "replace" = "replace") => {
    const href = createSearchStateHref(pathname, searchParams, updates);
    if (navigation === "push") window.history.pushState(null, "", href);
    else window.history.replaceState(null, "", href);
  };

  const viewModel = useMemo(() => getDiplomacyViewModel({
    landmarks,
    worldFeed,
    selectedRegion,
    feedFilter,
  }), [landmarks, worldFeed, selectedRegion, feedFilter]);

  const openProposalForRival = (rival: RivalSectRelation) => {
    setTargetSectId(rival.rival_id);
    setTargetSectName(rival.rival_name);
    setIsProposeOpen(true);
  };

  const handlePropose = async () => {
    if (!sect || !isOnline) return;
    const sharedMasteryValue = treatyKind === "research_union" ? sharedMastery : undefined;
    const fingerprint = JSON.stringify({
      sectId: sect.id,
      targetSectId,
      kind: treatyKind,
      durationDays,
      sharedMastery: sharedMasteryValue,
    });
    if (!proposalAttempt.current || proposalAttempt.current.fingerprint !== fingerprint) {
      proposalAttempt.current = {
        fingerprint,
        idempotencyKey: globalThis.crypto?.randomUUID?.() || `treaty-propose-${Date.now()}`,
      };
    }

    setProposalError(null);
    try {
      const recorded = await proposeMutation.mutateAsync({
        initiatorSectId: sect.id,
        targetSectId,
        kind: treatyKind,
        durationDays,
        sharedMastery: sharedMasteryValue,
        idempotencyKey: proposalAttempt.current.idempotencyKey,
      });
      if (!recorded.status) throw new Error("The recorded treaty status is unavailable. Retry to confirm the same proposal.");
      proposalAttempt.current = null;
      setProposalSuccess(recorded.status === "proposed"
        ? `${treatyKindLabel(treatyKind)} proposal recorded for ${targetSectName}. It is not an enacted treaty.`
        : `${treatyKindLabel(treatyKind)} recorded for ${targetSectName}. Treaty status: ${recorded.status}.`);
      setTimeout(() => {
        setProposalSuccess(null);
        setIsProposeOpen(false);
      }, 2000);
    } catch (error) {
      setProposalError(mutationMessage(error));
    }
  };

  const queryErrors = [
    { query: treatiesQuery, label: "Treaty records", hasData: treatiesQuery.data !== undefined, retry: "Retry treaties", unavailable: "Treaty records could not be refreshed.", stale: "Treaty refresh failed; cached results are unchanged." },
    { query: landmarksQuery, label: "Landmark records", hasData: landmarksQuery.data !== undefined, retry: "Retry landmarks", unavailable: "Landmark records could not be refreshed.", stale: "Landmark refresh failed; cached results are unchanged." },
    { query: rivalsQuery, label: "Rival sect records", hasData: rivalsQuery.data !== undefined, retry: "Retry rivals", unavailable: "Rival sect records could not be refreshed.", stale: "Rival sect refresh failed; cached results are unchanged." },
    { query: worldFeedQuery, label: "Realm discovery feed", hasData: worldFeedQuery.data !== undefined, retry: "Retry feed", unavailable: "Realm discovery feed could not be refreshed.", stale: "World feed refresh failed; cached results are unchanged." },
    { query: eventsQuery, label: "Source event chronicles", hasData: eventsQuery.data !== undefined, retry: "Retry events", unavailable: "Source event chronicles could not be refreshed.", stale: "Source event refresh failed; cached results are unchanged." },
  ];

  return (
    <AppShell
      headerTitle="Diplomacy & Treaties"
      headerSubtitle="Pacts, rivals, living discovery, and regional landmark influence"
    >
      <div className="mx-auto max-w-6xl space-y-6">
        {queryErrors.some(({ query }) => query.isError) && (
          <div className="space-y-2">
            {queryErrors.map(({ query, label, hasData, unavailable, stale, retry }) => query.isError && (
              <AsyncStateNotice key={label} kind={hasData ? "stale" : isOnline ? "error" : "offline"} message={hasData ? stale : isOnline ? unavailable : `${label} are not available offline.`} onRetry={isOnline ? () => void query.refetch() : undefined} retryLabel={retry} />
            ))}
          </div>
        )}

        <div className="flex flex-col gap-4 border-b border-[var(--border-subtle)] pb-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => updateSearchState({ tab: "treaties" }, "push")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "treaties" ? "border border-[var(--jade)] bg-[rgba(118,170,152,0.15)] text-[var(--jade)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}><Handshake className="h-4 w-4" /><span>Treaties ({treatiesQuery.data ? treaties.length : treatiesQuery.isError ? "—" : "…"})</span></button>
            <button type="button" onClick={() => updateSearchState({ tab: "rivals" }, "push")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "rivals" ? "border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] text-[var(--gold)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}><Swords className="h-4 w-4" /><span>Recognized Rivals ({rivalsQuery.data ? rivals.length : rivalsQuery.isError ? "—" : "…"})</span></button>
            <button type="button" onClick={() => updateSearchState({ tab: "world_feed" }, "push")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "world_feed" ? "border border-[var(--mist)] bg-[var(--surface-selected)] text-[var(--mist)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}><Compass className="h-4 w-4" /><span>Realm Discovery Feed ({worldFeedQuery.data ? worldFeed.length : worldFeedQuery.isError ? "—" : "…"})</span></button>
            <button type="button" onClick={() => updateSearchState({ tab: "landmarks" }, "push")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "landmarks" ? "border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] text-[var(--gold)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}><Landmark className="h-4 w-4" /><span>Landmarks ({landmarksQuery.data ? landmarks.length : landmarksQuery.isError ? "—" : "…"})</span></button>
          </div>
          <button type="button" onClick={() => setIsProposeOpen(true)} className="flex items-center justify-center gap-2 rounded-lg bg-[var(--jade)] px-4 py-2.5 text-xs font-semibold text-white shadow-md transition-all hover:bg-[#5f8f80] active:scale-95"><Plus className="h-4 w-4" /><span>Propose Diplomatic Treaty</span></button>
        </div>

        {activeTab === "treaties" && <TreatiesPanel treaties={treaties} hasData={treatiesQuery.data !== undefined} loading={treatiesQuery.isPending} error={treatiesQuery.isError} events={events} />}
        {activeTab === "rivals" && <RivalsPanel rivals={rivals} hasData={rivalsQuery.data !== undefined} loading={rivalsQuery.isPending} error={rivalsQuery.isError} onPropose={openProposalForRival} />}
        {activeTab === "world_feed" && <WorldFeedPanel items={viewModel.filteredWorldFeed} hasData={worldFeedQuery.data !== undefined} loading={worldFeedQuery.isPending} error={worldFeedQuery.isError} filter={feedFilter} onFilterChange={(filter) => updateSearchState({ feedType: filter === "all" ? null : filter })} />}
        {activeTab === "landmarks" && <LandmarksPanel landmarks={landmarks} distinctRegions={viewModel.distinctRegions} filteredLandmarks={viewModel.filteredLandmarks} hasData={landmarksQuery.data !== undefined} loading={landmarksQuery.isPending} error={landmarksQuery.isError} viewMode={landmarkViewMode} onViewModeChange={setLandmarkViewMode} selectedRegion={selectedRegion} onRegionChange={(region) => updateSearchState({ region: region === "all" ? null : region })} selectedLandmark={selectedLandmark} onSelectLandmark={setSelectedLandmark} events={events} sectName={sect?.name} />}

        <TreatyProposalDialog
          open={isProposeOpen}
          kind={treatyKind}
          targetSectName={targetSectName}
          targetSectId={targetSectId}
          isOnline={isOnline}
          durationDays={durationDays}
          sharedMastery={sharedMastery}
          success={proposalSuccess}
          error={proposalError}
          pending={proposeMutation.isPending}
          onKindChange={setTreatyKind}
          onTargetChange={(id) => {
            setTargetSectId(id);
            setTargetSectName(targetNames[id] || targetSectName);
          }}
          onDurationChange={setDurationDays}
          onMasteryChange={setSharedMastery}
          onClose={() => setIsProposeOpen(false)}
          onSubmit={() => void handlePropose()}
        />
      </div>
    </AppShell>
  );
}

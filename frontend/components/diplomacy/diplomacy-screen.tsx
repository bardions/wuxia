"use client";

import { useMemo, useRef, useState } from "react";
import {
  Compass,
  Handshake,
  Landmark,
  Plus,
  RefreshCw,
  Swords,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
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

type Tab = "treaties" | "rivals" | "world_feed" | "landmarks";

const treatyKindLabel = (kind: string) => kind.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
const targetNames: Record<string, string> = {
  "rival-1": "Azure Crane Pavilion",
  "rival-2": "Iron Lotus Sect",
  "rival-3": "Viper Nest Pavilion",
};

export function DiplomacyScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const treatiesQuery = useTreaties(sect?.id);
  const landmarksQuery = useRegionalLandmarks();
  const rivalsQuery = useRivalSects(sect?.id);
  const worldFeedQuery = useWorldFeed(sect?.id);
  const eventsQuery = useEvents(sect?.id);
  const proposeMutation = useProposeTreaty();

  const treaties = treatiesQuery.data || [];
  const landmarks = landmarksQuery.data || [];
  const rivals = rivalsQuery.data || [];
  const worldFeed = worldFeedQuery.data || [];
  const events = eventsQuery.data || [];

  const [activeTab, setActiveTab] = useState<Tab>("treaties");
  const [landmarkViewMode, setLandmarkViewMode] = useState<"map" | "grid">("map");
  const [selectedRegion, setSelectedRegion] = useState("all");
  const [feedFilter, setFeedFilter] = useState("all");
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
    if (!sect) return;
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
      await proposeMutation.mutateAsync({
        initiatorSectId: sect.id,
        targetSectId,
        kind: treatyKind,
        durationDays,
        sharedMastery: sharedMasteryValue,
        idempotencyKey: proposalAttempt.current.idempotencyKey,
      });
      proposalAttempt.current = null;
      setProposalSuccess(`Successfully enacted ${treatyKindLabel(treatyKind)} with ${targetSectName}!`);
      setTimeout(() => {
        setProposalSuccess(null);
        setIsProposeOpen(false);
      }, 2000);
    } catch (error) {
      setProposalError(mutationMessage(error));
    }
  };

  const queryErrors = [
    { query: treatiesQuery, label: "Treaty records", message: `Treaty records could not be refreshed${treaties.length ? "; showing the last available records." : "."}`, retry: "Retry treaties" },
    { query: landmarksQuery, label: "Landmark records", message: `Landmark records could not be refreshed${landmarks.length ? "; showing the last available records." : "."}`, retry: "Retry landmarks" },
    { query: rivalsQuery, label: "Rival sect records", message: `Rival sect records could not be refreshed${rivals.length ? "; showing the last available records." : "."}`, retry: "Retry rivals" },
    { query: worldFeedQuery, label: "Realm discovery feed", message: `Realm discovery feed could not be refreshed${worldFeed.length ? "; showing the last available feed." : "."}`, retry: "Retry feed" },
    { query: eventsQuery, label: "Source event chronicles", message: `Source event chronicles could not be refreshed${events.length ? "; available canonical event facts remain shown." : "."}`, retry: "Retry events" },
  ];

  return (
    <AppShell
      headerTitle="Diplomacy & Treaties"
      headerSubtitle="Pacts, rivals, living discovery, and regional landmark influence"
    >
      <div className="mx-auto max-w-6xl space-y-6">
        {queryErrors.some(({ query }) => query.isError) && (
          <div role="alert" className="space-y-2 rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
            {queryErrors.map(({ query, label, message, retry }) => query.isError && (
              <div key={label} className="flex flex-wrap items-center justify-between gap-2">
                <p>{message}</p>
                <button type="button" onClick={() => void query.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> {retry}</button>
              </div>
            ))}
          </div>
        )}

        <div className="flex flex-col gap-4 border-b border-[var(--border-subtle)] pb-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => setActiveTab("treaties")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "treaties" ? "border border-[var(--jade)] bg-[rgba(118,170,152,0.15)] text-[var(--jade)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}><Handshake className="h-4 w-4" /><span>Treaties ({treatiesQuery.data ? treaties.length : treatiesQuery.isError ? "—" : "…"})</span></button>
            <button type="button" onClick={() => setActiveTab("rivals")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "rivals" ? "border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] text-[var(--gold)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}><Swords className="h-4 w-4" /><span>Recognized Rivals ({rivalsQuery.data ? rivals.length : rivalsQuery.isError ? "—" : "…"})</span></button>
            <button type="button" onClick={() => setActiveTab("world_feed")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "world_feed" ? "border border-[#a686e0] bg-[rgba(142,110,210,0.15)] text-[#b89eed]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}><Compass className="h-4 w-4" /><span>Realm Discovery Feed ({worldFeedQuery.data ? worldFeed.length : worldFeedQuery.isError ? "—" : "…"})</span></button>
            <button type="button" onClick={() => setActiveTab("landmarks")} className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${activeTab === "landmarks" ? "border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] text-[var(--gold)]" : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"}`}><Landmark className="h-4 w-4" /><span>Landmarks ({landmarksQuery.data ? landmarks.length : landmarksQuery.isError ? "—" : "…"})</span></button>
          </div>
          <button type="button" onClick={() => setIsProposeOpen(true)} className="flex items-center justify-center gap-2 rounded-lg bg-[var(--jade)] px-4 py-2.5 text-xs font-semibold text-white shadow-md transition-all hover:bg-[#5f8f80] active:scale-95"><Plus className="h-4 w-4" /><span>Propose Diplomatic Treaty</span></button>
        </div>

        {activeTab === "treaties" && <TreatiesPanel treaties={treaties} loading={treatiesQuery.isPending} error={treatiesQuery.isError} events={events} />}
        {activeTab === "rivals" && <RivalsPanel rivals={rivals} loading={rivalsQuery.isPending} error={rivalsQuery.isError} onPropose={openProposalForRival} />}
        {activeTab === "world_feed" && <WorldFeedPanel items={viewModel.filteredWorldFeed} loading={worldFeedQuery.isPending} error={worldFeedQuery.isError} filter={feedFilter} onFilterChange={setFeedFilter} />}
        {activeTab === "landmarks" && <LandmarksPanel landmarks={landmarks} distinctRegions={viewModel.distinctRegions} filteredLandmarks={viewModel.filteredLandmarks} loading={landmarksQuery.isPending} error={landmarksQuery.isError} viewMode={landmarkViewMode} onViewModeChange={setLandmarkViewMode} selectedRegion={selectedRegion} onRegionChange={setSelectedRegion} selectedLandmark={selectedLandmark} onSelectLandmark={setSelectedLandmark} events={events} sectName={sect?.name} />}

        <TreatyProposalDialog
          open={isProposeOpen}
          kind={treatyKind}
          targetSectName={targetSectName}
          targetSectId={targetSectId}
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

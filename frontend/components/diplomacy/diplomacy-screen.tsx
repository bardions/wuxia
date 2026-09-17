"use client";

import React, { useId, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  ChevronRight,
  Clock,
  Compass,
  FileCheck,
  FileSignature,
  Handshake,
  Landmark,
  MapPin,
  Mountain,
  Plus,
  Scale,
  Scroll,
  Shield,
  ShieldAlert,
  Sparkles,
  TrendingUp,
  X,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { LandmarkHeatmap } from "@/components/diplomacy/landmark-heatmap";
import { useEvents, usePlayer, useProposeTreaty, useRegionalLandmarks, useTreaties } from "@/lib/hooks";
import type { RegionalLandmarkInfluence, Treaty } from "@/lib/types";

type Tab = "treaties" | "landmarks";

function kindLabel(kind: string): string {
  return kind.replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function statusColor(status: string): string {
  switch (status) {
    case "active":
      return "text-[var(--jade)] border-[var(--jade)] bg-[rgba(118,170,152,0.1)]";
    case "fulfilled":
      return "text-[var(--gold)] border-[var(--gold)] bg-[rgba(217,160,91,0.1)]";
    case "breached":
      return "text-[var(--cinnabar)] border-[var(--cinnabar)] bg-[rgba(194,59,34,0.1)]";
    default:
      return "text-[var(--text-muted)] border-[var(--border-subtle)] bg-[var(--surface-raised)]";
  }
}

export function DiplomacyScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const { data: treaties = [], isLoading: treatiesLoading } = useTreaties(sect?.id);
  const { data: landmarks = [], isLoading: landmarksLoading } = useRegionalLandmarks();
  const events = useEvents(sect?.id);
  const proposeMutation = useProposeTreaty();

  const [activeTab, setActiveTab] = useState<Tab>("treaties");
  const [landmarkViewMode, setLandmarkViewMode] = useState<"map" | "grid">("map");
  const [selectedRegion, setSelectedRegion] = useState<string>("all");
  const [selectedLandmark, setSelectedLandmark] = useState<RegionalLandmarkInfluence | null>(null);
  const [isProposeOpen, setIsProposeOpen] = useState(false);

  const distinctRegions = Array.from(
    new Set(landmarks.map((l) => l.region_name).filter(Boolean))
  );

  const filteredLandmarks = landmarks.filter((l) => {
    if (selectedRegion === "all") return true;
    return l.region_name === selectedRegion;
  });

  // Proposal form state
  const [treatyKind, setTreatyKind] = useState<string>("trade_agreement");
  const [targetSectName, setTargetSectName] = useState<string>("Azure Crane Pavilion");
  const [targetSectId, setTargetSectId] = useState<string>("rival-1");
  const [durationDays, setDurationDays] = useState<number>(30);
  const [sharedMastery, setSharedMastery] = useState<string>("scholar");
  const [proposalSuccess, setProposalSuccess] = useState<string | null>(null);

  const handlePropose = async () => {
    if (!sect) return;
    const idempotencyKey = `treaty-propose-${Date.now()}`;
    await proposeMutation.mutateAsync({
      initiatorSectId: sect.id,
      targetSectId,
      kind: treatyKind,
      durationDays,
      sharedMastery: treatyKind === "research_union" ? sharedMastery : undefined,
      idempotencyKey,
    });
    setProposalSuccess(`Successfully enacted ${kindLabel(treatyKind)} with ${targetSectName}!`);
    setTimeout(() => {
      setProposalSuccess(null);
      setIsProposeOpen(false);
    }, 2000);
  };

  return (
    <AppShell
      headerTitle="Diplomacy & Treaties"
      headerSubtitle="Pacts, alliances, and provincial landmark influence"
    >
      <div className="mx-auto max-w-6xl space-y-6">
        {/* Navigation Tabs & Primary Action */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-4">
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setActiveTab("treaties")}
              className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
                activeTab === "treaties"
                  ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] border border-[var(--jade)]"
                  : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Handshake className="h-4 w-4" />
              <span>Treaties ({treaties.length})</span>
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("landmarks")}
              className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
                activeTab === "landmarks"
                  ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] border border-[var(--gold)]"
                  : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Landmark className="h-4 w-4" />
              <span>Regional Landmarks ({landmarks.length})</span>
            </button>
          </div>

          <button
            type="button"
            onClick={() => setIsProposeOpen(true)}
            className="flex items-center justify-center gap-2 rounded-lg bg-[var(--jade)] px-4 py-2.5 text-xs font-semibold text-white shadow-md hover:bg-[#5f8f80] active:scale-95 transition-all"
          >
            <Plus className="h-4 w-4" />
            <span>Propose Diplomatic Treaty</span>
          </button>
        </div>

        {/* TAB 1: TREATIES */}
        {activeTab === "treaties" && (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {treatiesLoading ? (
                <div className="col-span-full py-12 text-center text-xs text-[var(--text-muted)]">
                  Loading diplomatic contracts...
                </div>
              ) : treaties.length === 0 ? (
                <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">
                  No active or past treaties. Use the button above to propose a pact.
                </div>
              ) : (
                treaties.map((treaty) => {
                  const progressPct =
                    treaty.duration_days > 0
                      ? Math.round(
                          ((treaty.duration_days - treaty.days_remaining) /
                            treaty.duration_days) *
                            100
                        )
                      : 100;

                  return (
                    <div
                      key={treaty.id}
                      className="group relative flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm transition-all hover:border-[var(--border-strong)] hover:shadow-md"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-3">
                          <div className="flex items-center gap-2">
                            <div className="grid h-8 w-8 place-items-center rounded-lg bg-[var(--surface-raised)] text-[var(--gold)]">
                              <Scroll className="h-4 w-4" />
                            </div>
                            <div>
                              <h3 className="font-serif text-sm font-semibold text-[var(--text-primary)]">
                                {kindLabel(treaty.kind)}
                              </h3>
                              <p className="text-[11px] text-[var(--text-muted)]">
                                With:{" "}
                                <span className="font-medium text-[var(--text-secondary)]">
                                  {treaty.target_sect_name}
                                </span>
                              </p>
                            </div>
                          </div>
                          <span
                            className={`rounded-full border px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider ${statusColor(
                              treaty.status
                            )}`}
                          >
                            {treaty.status}
                          </span>
                        </div>

                        <p className="mt-3 text-xs leading-relaxed text-[var(--text-secondary)]">
                          {treaty.notes}
                        </p>

                        {/* Attached Narrative Chronicle for Breaches, Expirations, or Active Accords */}
                        {(() => {
                          const matchingEvent = (events.data || []).find(
                            (e) =>
                              (e.context?.treaty_id === treaty.id ||
                                (e.context?.target_sect_name === treaty.target_sect_name && e.event_type.includes("treaty"))) &&
                              (e.context?.narrative || e.context?.consequence || e.context?.scene)
                          );

                          const narrativeText =
                            matchingEvent?.context?.narrative ||
                            matchingEvent?.context?.consequence ||
                            matchingEvent?.context?.scene;

                          if (treaty.status === "breached") {
                            return (
                              <div className="mt-3 rounded-lg border border-[rgba(194,59,34,0.3)] bg-[rgba(194,59,34,0.06)] p-3 text-xs">
                                <span className="font-mono text-[10px] font-bold uppercase text-[var(--cinnabar)] block mb-1">
                                  Breach Chronicle
                                </span>
                                <p className="font-serif italic text-[var(--text-primary)] leading-relaxed">
                                  {typeof narrativeText === "string"
                                    ? narrativeText
                                    : `Hostilities erupted, rupturing the accord between ${sect?.name || "the sect"} and ${treaty.target_sect_name}. Disciples now view the border passes with open suspicion.`}
                                </p>
                              </div>
                            );
                          }

                          if (treaty.status === "fulfilled") {
                            return (
                              <div className="mt-3 rounded-lg border border-[rgba(217,160,91,0.3)] bg-[rgba(217,160,91,0.06)] p-3 text-xs">
                                <span className="font-mono text-[10px] font-bold uppercase text-[var(--gold)] block mb-1">
                                  Fulfillment Annal
                                </span>
                                <p className="font-serif italic text-[var(--text-primary)] leading-relaxed">
                                  {typeof narrativeText === "string"
                                    ? narrativeText
                                    : `The full term of this treaty concluded in good faith. Both sects have deepened their mutual renown and trade pathways.`}
                                </p>
                              </div>
                            );
                          }

                          if (treaty.days_remaining <= 5 && treaty.status === "active") {
                            return (
                              <div className="mt-3 rounded-lg border border-[rgba(217,160,91,0.3)] bg-[rgba(217,160,91,0.06)] p-3 text-xs">
                                <span className="font-mono text-[10px] font-bold uppercase text-[var(--gold)] block mb-1">
                                  Impending Expiration
                                </span>
                                <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed">
                                  This accord will expire in {treaty.days_remaining} days. Prepare envoys to propose a renewal before the pact dissolves.
                                </p>
                              </div>
                            );
                          }

                          return null;
                        })()}

                        {/* Terms Highlights */}
                        <div className="mt-4 grid grid-cols-2 gap-2 rounded-lg bg-[var(--surface-raised)] p-3 text-[11px]">
                          {treaty.trade_yield_bonus > 0 && (
                            <div>
                              <span className="text-[var(--text-muted)]">Trade Yield:</span>
                              <p className="font-mono font-semibold text-[var(--jade)]">
                                +{Math.round(treaty.trade_yield_bonus * 100)}%
                              </p>
                            </div>
                          )}
                          {treaty.shared_mastery && (
                            <div>
                              <span className="text-[var(--text-muted)]">Shared Field:</span>
                              <p className="font-mono font-semibold text-[var(--gold)] capitalize">
                                {treaty.shared_mastery}
                              </p>
                            </div>
                          )}
                          <div>
                            <span className="text-[var(--text-muted)]">Breach Penalty:</span>
                            <p className="font-mono font-semibold text-[var(--cinnabar)]">
                              -{treaty.breach_penalty_score} Trust
                            </p>
                          </div>
                          <div>
                            <span className="text-[var(--text-muted)]">Days Remaining:</span>
                            <p className="font-mono font-semibold text-[var(--text-primary)]">
                              {treaty.days_remaining} / {treaty.duration_days} d
                            </p>
                          </div>
                        </div>
                      </div>

                      {/* Progress Bar */}
                      <div className="mt-5 border-t border-[var(--border-subtle)] pt-3">
                        <div className="flex items-center justify-between text-[10px] text-[var(--text-muted)]">
                          <span>Treaty Duration</span>
                          <span>{progressPct}% Fulfilled</span>
                        </div>
                        <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[var(--surface-raised)]">
                          <div
                            className={`h-full transition-all ${
                              treaty.status === "fulfilled"
                                ? "bg-[var(--gold)]"
                                : treaty.status === "breached"
                                ? "bg-[var(--cinnabar)]"
                                : "bg-[var(--jade)]"
                            }`}
                            style={{ width: `${Math.min(100, Math.max(5, progressPct))}%` }}
                          />
                        </div>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        )}

        {/* TAB 2: REGIONAL LANDMARKS & INFLUENCE */}
        {activeTab === "landmarks" && (
          <div className="space-y-6">
            {/* View Mode Toggle: SVG Provincial Atlas vs Landmark Cards */}
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-4">
              <div className="flex items-center gap-2">
                <Compass className="h-4 w-4 text-[var(--gold)]" />
                <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Provincial Hegemony &amp; Landmarks
                </h3>
              </div>

              <div className="flex items-center rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-1 shrink-0 self-start sm:self-auto">
                <button
                  type="button"
                  onClick={() => setLandmarkViewMode("map")}
                  className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
                    landmarkViewMode === "map"
                      ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] shadow-sm"
                      : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  <MapPin className="h-3.5 w-3.5" />
                  <span>Hegemony Atlas (SVG)</span>
                </button>
                <button
                  type="button"
                  onClick={() => setLandmarkViewMode("grid")}
                  className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
                    landmarkViewMode === "grid"
                      ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] shadow-sm"
                      : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  <Landmark className="h-3.5 w-3.5" />
                  <span>Cards Grid</span>
                </button>
              </div>
            </div>

            {landmarkViewMode === "map" ? (
              <LandmarkHeatmap
                landmarks={landmarks}
                selectedLandmarkId={selectedLandmark?.landmark_id}
                onSelectLandmark={(l) => setSelectedLandmark(l)}
                sectName={sect?.name}
              />
            ) : (
              <div className="space-y-6">
                {/* Region Filter Bar */}
                {distinctRegions.length > 0 && (
                  <div className="flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar">
                    <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] shrink-0 flex items-center gap-1 mr-1">
                      <MapPin className="h-3.5 w-3.5 text-[var(--gold)]" /> Region:
                    </span>
                    <button
                      type="button"
                      onClick={() => setSelectedRegion("all")}
                      className={`min-h-8 shrink-0 rounded-full border px-3 text-xs transition-all ${
                        selectedRegion === "all"
                          ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] text-[var(--gold)] font-medium"
                          : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
                      }`}
                    >
                      All Regions ({landmarks.length})
                    </button>
                    {distinctRegions.map((region) => {
                      const count = landmarks.filter((l) => l.region_name === region).length;
                      return (
                        <button
                          type="button"
                          key={region}
                          onClick={() => setSelectedRegion(region)}
                          className={`min-h-8 shrink-0 rounded-full border px-3 text-xs transition-all ${
                            selectedRegion === region
                              ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] text-[var(--gold)] font-medium"
                              : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
                          }`}
                        >
                          {region} ({count})
                        </button>
                      );
                    })}
                  </div>
                )}

                <div className="grid gap-6 lg:grid-cols-3">
                  {landmarksLoading ? (
                    <div className="col-span-full py-12 text-center text-xs text-[var(--text-muted)]">
                      Analyzing provincial landmarks...
                    </div>
                  ) : filteredLandmarks.length === 0 ? (
                    <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">
                      No regional landmarks found for this filter.
                    </div>
                  ) : (
                    filteredLandmarks.map((landmark) => {
                      const isSelected = selectedLandmark?.landmark_id === landmark.landmark_id;
                      const isDominant = landmark.status === "dominant";

                      return (
                        <div
                          key={landmark.landmark_id}
                          onClick={() => setSelectedLandmark(landmark)}
                          className={`cursor-pointer rounded-xl border bg-[var(--surface)] p-5 shadow-sm transition-all hover:border-[var(--border-strong)] hover:shadow-md ${
                            isSelected
                              ? "border-[var(--gold)] ring-1 ring-[var(--gold)]"
                              : "border-[var(--border-subtle)]"
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex items-center gap-2">
                              <div className="grid h-9 w-9 place-items-center rounded-lg bg-[rgba(217,160,91,0.15)] text-[var(--gold)]">
                                <Landmark className="h-5 w-5" />
                              </div>
                              <div>
                                <h3 className="font-serif text-sm font-semibold text-[var(--text-primary)]">
                                  {landmark.landmark_name}
                                </h3>
                                <p className="flex items-center gap-1 text-[11px] text-[var(--text-muted)]">
                                  <MapPin className="h-3 w-3" />
                                  <span>{landmark.region_name}</span>
                                </p>
                              </div>
                            </div>
                            <span
                              className={`rounded-full border px-2 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider ${
                                isDominant
                                  ? "border-[var(--jade)] bg-[rgba(118,170,152,0.15)] text-[var(--jade)]"
                                  : landmark.status === "contested"
                                  ? "border-[var(--cinnabar)] bg-[rgba(194,59,34,0.15)] text-[var(--cinnabar)]"
                                  : "border-[var(--border-subtle)] text-[var(--text-muted)]"
                              }`}
                            >
                              {landmark.status}
                            </span>
                          </div>

                          <div className="mt-4 flex items-center justify-between text-xs">
                            <span className="text-[var(--text-muted)]">Dominant Affinity:</span>
                            <span className="font-mono font-semibold capitalize text-[var(--gold)]">
                              {landmark.dominant_affinity}
                            </span>
                          </div>
                          <div className="mt-1 flex items-center justify-between text-xs">
                            <span className="text-[var(--text-muted)]">Prestige Gravity:</span>
                            <span className="font-mono font-semibold text-[var(--jade)]">
                              +{landmark.prestige_gravity} / season
                            </span>
                          </div>

                          {/* Top Controlling Sect */}
                          <div className="mt-4 border-t border-[var(--border-subtle)] pt-3">
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-[var(--text-muted)]">Top Influence:</span>
                              <span className="font-medium text-[var(--text-primary)]">
                                {landmark.dominant_sect_name || "Contested Territory"}
                              </span>
                            </div>

                            {/* Influence Breakdown Bar */}
                            <div className="mt-2 space-y-1">
                              {landmark.sect_influence_shares.slice(0, 2).map((share, idx) => (
                                <div key={idx} className="flex items-center justify-between text-[10px] text-[var(--text-muted)]">
                                  <span className={share.is_player ? "text-[var(--jade)] font-medium" : ""}>
                                    {share.sect_name}
                                  </span>
                                  <span className="font-mono">{share.share_percentage}%</span>
                                </div>
                              ))}
                            </div>

                            {/* Hegemony Transition Story Hook / Headline */}
                            {(() => {
                              const matchingEvent = (events.data || []).find(
                                (e) =>
                                  (e.context?.landmark_id === landmark.landmark_id ||
                                    e.context?.landmark_name === landmark.landmark_name ||
                                    (e.context?.region_name === landmark.region_name && e.event_type.includes("landmark"))) &&
                                  (e.context?.scene || e.context?.consequence || e.context?.narrative)
                              );

                              const headline =
                                (matchingEvent?.context?.narrative as string) ||
                                (matchingEvent?.context?.consequence as string) ||
                                (matchingEvent?.context?.scene as string) ||
                                (landmark.status === "dominant"
                                  ? `${landmark.dominant_sect_name || "A prevailing sect"} holds uncontested gravity across ${landmark.region_name}.`
                                  : landmark.status === "contested"
                                  ? `Rival disciples skirmish along the perimeter passes of ${landmark.landmark_name}.`
                                  : `The sanctuary remains quiet, awaiting a sect strong enough to claim its gravity.`);

                              return (
                                <div className="mt-3 rounded-lg border border-[rgba(217,160,91,0.2)] bg-[rgba(217,160,91,0.04)] p-2.5 text-[11px]">
                                  <span className="font-mono text-[9px] font-bold uppercase text-[var(--gold)] block mb-0.5">
                                    Hegemony Chronicle
                                  </span>
                                  <p className="font-serif italic text-[var(--text-primary)] leading-relaxed">
                                    &ldquo;{headline}&rdquo;
                                  </p>
                                  {matchingEvent && (
                                    <Link
                                      href={`/story-chains/${matchingEvent.id}`}
                                      className="mt-1.5 inline-flex items-center gap-1 text-[10px] font-semibold text-[var(--jade)] hover:underline"
                                    >
                                      <span>Witness transition thread</span>
                                      <ChevronRight className="h-3 w-3" />
                                    </Link>
                                  )}
                                </div>
                              );
                            })()}
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* MODAL / SHEET: PROPOSE TREATY */}
        {isProposeOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm animate-fade-in">
            <div className="w-full max-w-lg rounded-2xl border border-[var(--border-strong)] bg-[var(--surface)] p-6 shadow-2xl space-y-5">
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
                <div className="flex items-center gap-2">
                  <FileSignature className="h-5 w-5 text-[var(--gold)]" />
                  <h3 className="font-serif text-base font-semibold text-[var(--text-primary)]">
                    Draft Diplomatic Treaty
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={() => setIsProposeOpen(false)}
                  className="rounded-lg p-1 text-[var(--text-muted)] hover:bg-[var(--surface-raised)] hover:text-[var(--text-primary)]"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              {proposalSuccess && (
                <div className="flex items-center gap-2 rounded-lg bg-[rgba(118,170,152,0.2)] border border-[var(--jade)] p-3 text-xs text-[var(--jade)] font-medium">
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                  <span>{proposalSuccess}</span>
                </div>
              )}

              <div className="space-y-4 text-xs">
                {/* Target Sect Selection */}
                <div>
                  <label className="block font-medium text-[var(--text-secondary)] mb-1">
                    Target Rival Sect
                  </label>
                  <select
                    value={targetSectId}
                    onChange={(e) => {
                      setTargetSectId(e.target.value);
                      if (e.target.value === "rival-1") setTargetSectName("Azure Crane Pavilion");
                      if (e.target.value === "rival-2") setTargetSectName("Iron Lotus Sect");
                      if (e.target.value === "rival-3") setTargetSectName("Viper Nest Pavilion");
                    }}
                    className="w-full rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-primary)] focus:border-[var(--jade)] focus:outline-none"
                  >
                    <option value="rival-1">Azure Crane Pavilion (Scholarly / Commercial)</option>
                    <option value="rival-2">Iron Lotus Sect (Martial / Defensive)</option>
                    <option value="rival-3">Viper Nest Pavilion (Shadow / Cunning)</option>
                  </select>
                </div>

                {/* Treaty Type */}
                <div>
                  <label className="block font-medium text-[var(--text-secondary)] mb-1">
                    Treaty Form
                  </label>
                  <div className="grid grid-cols-2 gap-2">
                    {[
                      {
                        kind: "trade_agreement",
                        label: "Trade Agreement",
                        desc: "+15% commerce yield",
                      },
                      {
                        kind: "non_aggression_pact",
                        label: "Non-Aggression Pact",
                        desc: "Halts hostility growth",
                      },
                      {
                        kind: "research_union",
                        label: "Research Union",
                        desc: "Shared affinity synthesis",
                      },
                      {
                        kind: "defensive_alliance",
                        label: "Defensive Alliance",
                        desc: "Mutual defense & war support",
                      },
                    ].map((item) => (
                      <button
                        type="button"
                        key={item.kind}
                        onClick={() => setTreatyKind(item.kind)}
                        className={`rounded-lg border p-3 text-left transition-all ${
                          treatyKind === item.kind
                            ? "border-[var(--jade)] bg-[rgba(118,170,152,0.15)] ring-1 ring-[var(--jade)]"
                            : "border-[var(--border-subtle)] bg-[var(--surface-raised)] hover:border-[var(--border-strong)]"
                        }`}
                      >
                        <p className="font-medium text-[var(--text-primary)]">{item.label}</p>
                        <p className="text-[10px] text-[var(--text-muted)] mt-0.5">{item.desc}</p>
                      </button>
                    ))}
                  </div>
                </div>

                {/* Duration Slider */}
                <div>
                  <div className="flex justify-between font-medium text-[var(--text-secondary)] mb-1">
                    <span>Duration</span>
                    <span className="font-mono text-[var(--gold)]">{durationDays} Days</span>
                  </div>
                  <input
                    type="range"
                    min="15"
                    max="60"
                    step="15"
                    value={durationDays}
                    onChange={(e) => setDurationDays(Number(e.target.value))}
                    className="w-full accent-[var(--jade)]"
                  />
                  <div className="flex justify-between text-[10px] text-[var(--text-muted)]">
                    <span>15 Days</span>
                    <span>30 Days</span>
                    <span>45 Days</span>
                    <span>60 Days</span>
                  </div>
                </div>

                {/* Research Union specific: Shared Mastery */}
                {treatyKind === "research_union" && (
                  <div>
                    <label className="block font-medium text-[var(--text-secondary)] mb-1">
                      Joint Research Field
                    </label>
                    <select
                      value={sharedMastery}
                      onChange={(e) => setSharedMastery(e.target.value)}
                      className="w-full rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-primary)] focus:border-[var(--jade)] focus:outline-none capitalize"
                    >
                      <option value="scholar">Scholar & Scripture Archives</option>
                      <option value="alchemy">Alchemy & Pill Forging</option>
                      <option value="formation">Array Formations</option>
                      <option value="sword">Sword Dao Techniques</option>
                    </select>
                  </div>
                )}
              </div>

              {/* Action Buttons */}
              <div className="flex items-center justify-end gap-3 border-t border-[var(--border-subtle)] pt-4">
                <button
                  type="button"
                  onClick={() => setIsProposeOpen(false)}
                  className="rounded-lg border border-[var(--border-subtle)] px-4 py-2 text-xs font-semibold text-[var(--text-secondary)] hover:bg-[var(--surface-raised)]"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={proposeMutation.isPending}
                  onClick={handlePropose}
                  className="rounded-lg bg-[var(--jade)] px-5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-[#5f8f80] active:scale-95 disabled:opacity-50 transition-all"
                >
                  {proposeMutation.isPending ? "Submitting..." : "Seal & Dispatch Treaty"}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

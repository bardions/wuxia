"use client";

import React, { useId, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ChevronRight,
  Clock,
  Compass,
  Eye,
  FileCheck,
  FileSignature,
  Handshake,
  Landmark,
  MapPin,
  Mountain,
  Plus,
  Radio,
  RefreshCw,
  Scale,
  Scroll,
  Search,
  Shield,
  ShieldAlert,
  Sparkles,
  Swords,
  TrendingUp,
  Users,
  X,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { LandmarkHeatmap } from "@/components/diplomacy/landmark-heatmap";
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
import type { RegionalLandmarkInfluence, RivalSectRelation, Treaty, WorldFeedItem } from "@/lib/types";

type Tab = "treaties" | "rivals" | "world_feed" | "landmarks";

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

function dispositionBadge(disposition: string): { label: string; text: string; bg: string; border: string } {
  switch (disposition.toLowerCase()) {
    case "allied":
      return { label: "Allied", text: "text-[var(--jade)]", bg: "bg-[rgba(118,170,152,0.15)]", border: "border-[rgba(118,170,152,0.4)]" };
    case "neutral":
      return { label: "Neutral Accord", text: "text-[var(--gold)]", bg: "bg-[rgba(217,160,91,0.15)]", border: "border-[rgba(217,160,91,0.4)]" };
    case "competitive":
      return { label: "Wary Rival", text: "text-[#d89050]", bg: "bg-[rgba(216,144,80,0.15)]", border: "border-[rgba(216,144,80,0.4)]" };
    case "hostile":
      return { label: "Open Feud", text: "text-[var(--cinnabar)]", bg: "bg-[rgba(194,59,34,0.15)]", border: "border-[rgba(194,59,34,0.4)]" };
    default:
      return { label: disposition, text: "text-[var(--text-secondary)]", bg: "bg-[var(--surface-raised)]", border: "border-[var(--border-strong)]" };
  }
}

export function DiplomacyScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const treatiesQuery = useTreaties(sect?.id);
  const treaties = treatiesQuery.data || [];
  const treatiesLoading = treatiesQuery.isPending;
  const landmarksQuery = useRegionalLandmarks();
  const landmarks = landmarksQuery.data || [];
  const landmarksLoading = landmarksQuery.isPending;
  const rivalsQuery = useRivalSects(sect?.id);
  const rivals = rivalsQuery.data || [];
  const rivalsLoading = rivalsQuery.isPending;
  const worldFeedQuery = useWorldFeed(sect?.id);
  const worldFeed = worldFeedQuery.data || [];
  const worldFeedLoading = worldFeedQuery.isPending;
  const events = useEvents(sect?.id);
  const proposeMutation = useProposeTreaty();

  const [activeTab, setActiveTab] = useState<Tab>("treaties");
  const [landmarkViewMode, setLandmarkViewMode] = useState<"map" | "grid">("map");
  const [selectedRegion, setSelectedRegion] = useState<string>("all");
  const [feedFilter, setFeedFilter] = useState<string>("all");
  const [selectedLandmark, setSelectedLandmark] = useState<RegionalLandmarkInfluence | null>(null);
  const [isProposeOpen, setIsProposeOpen] = useState(false);

  const distinctRegions = Array.from(
    new Set(landmarks.map((l) => l.region_name).filter(Boolean))
  );

  const filteredLandmarks = landmarks.filter((l) => {
    if (selectedRegion === "all") return true;
    return l.region_name === selectedRegion;
  });

  const filteredWorldFeed = useMemo(() => {
    if (feedFilter === "all") return worldFeed;
    return worldFeed.filter((item) => item.feed_type === feedFilter);
  }, [worldFeed, feedFilter]);

  // Proposal form state
  const [treatyKind, setTreatyKind] = useState<string>("trade_agreement");
  const [targetSectName, setTargetSectName] = useState<string>("Azure Crane Pavilion");
  const [targetSectId, setTargetSectId] = useState<string>("rival-1");
  const [durationDays, setDurationDays] = useState<number>(30);
  const [sharedMastery, setSharedMastery] = useState<string>("scholar");
  const [proposalSuccess, setProposalSuccess] = useState<string | null>(null);
  const [proposalError, setProposalError] = useState<string | null>(null);
  const proposalAttempt = useRef<{ fingerprint: string; idempotencyKey: string } | null>(null);

  const openProposalForRival = (rival: RivalSectRelation) => {
    setTargetSectId(rival.rival_id);
    setTargetSectName(rival.rival_name);
    setIsProposeOpen(true);
  };

  const handlePropose = async () => {
    if (!sect) return;
    const sharedMasteryValue = treatyKind === "research_union" ? sharedMastery : undefined;
    const fingerprint = JSON.stringify({ sectId: sect.id, targetSectId, kind: treatyKind, durationDays, sharedMastery: sharedMasteryValue });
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
      setProposalSuccess(`Successfully enacted ${kindLabel(treatyKind)} with ${targetSectName}!`);
      setTimeout(() => {
        setProposalSuccess(null);
        setIsProposeOpen(false);
      }, 2000);
    } catch (error) {
      setProposalError(mutationMessage(error));
    }
  };

  return (
    <AppShell
      headerTitle="Diplomacy & Treaties"
      headerSubtitle="Pacts, rivals, living discovery, and regional landmark influence"
    >
      <div className="mx-auto max-w-6xl space-y-6">
        {(treatiesQuery.isError || landmarksQuery.isError || rivalsQuery.isError || worldFeedQuery.isError || events.isError) && (
          <div role="alert" className="space-y-2 rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
            {treatiesQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Treaty records could not be refreshed{treaties.length ? "; showing the last available records." : "."}</p><button type="button" onClick={() => void treatiesQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry treaties</button></div>}
            {landmarksQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Landmark records could not be refreshed{landmarks.length ? "; showing the last available records." : "."}</p><button type="button" onClick={() => void landmarksQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry landmarks</button></div>}
            {rivalsQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Rival sect records could not be refreshed{rivals.length ? "; showing the last available records." : "."}</p><button type="button" onClick={() => void rivalsQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry rivals</button></div>}
            {worldFeedQuery.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Realm discovery feed could not be refreshed{worldFeed.length ? "; showing the last available feed." : "."}</p><button type="button" onClick={() => void worldFeedQuery.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry feed</button></div>}
            {events.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Source event chronicles could not be refreshed{events.data?.length ? "; available canonical event facts remain shown." : "."}</p><button type="button" onClick={() => void events.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry events</button></div>}
          </div>
        )}
        {/* Navigation Tabs & Primary Action */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-4">
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setActiveTab("treaties")}
              className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
                activeTab === "treaties"
                  ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] border border-[var(--jade)]"
                  : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Handshake className="h-4 w-4" />
              <span>Treaties ({treatiesQuery.data ? treaties.length : treatiesQuery.isError ? "—" : "…"})</span>
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("rivals")}
              className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
                activeTab === "rivals"
                  ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] border border-[var(--gold)]"
                  : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Swords className="h-4 w-4" />
              <span>Recognized Rivals ({rivalsQuery.data ? rivals.length : rivalsQuery.isError ? "—" : "…"})</span>
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("world_feed")}
              className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
                activeTab === "world_feed"
                  ? "bg-[rgba(142,110,210,0.15)] text-[#b89eed] border border-[#a686e0]"
                  : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Compass className="h-4 w-4" />
              <span>Realm Discovery Feed ({worldFeedQuery.data ? worldFeed.length : worldFeedQuery.isError ? "—" : "…"})</span>
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("landmarks")}
              className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wider transition-all ${
                activeTab === "landmarks"
                  ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] border border-[var(--gold)]"
                  : "bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Landmark className="h-4 w-4" />
              <span>Landmarks ({landmarksQuery.data ? landmarks.length : landmarksQuery.isError ? "—" : "…"})</span>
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
              ) : treatiesQuery.isError && !treatiesQuery.data?.length ? (
                <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">Treaty state is unavailable until treaty records can be read.</div>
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
                              [e.context?.narrative, e.context?.consequence, e.context?.scene]
                                .some((value) => typeof value === "string" && value.trim().length > 0)
                          );

                          const narrativeText = [
                            matchingEvent?.context?.narrative,
                            matchingEvent?.context?.consequence,
                            matchingEvent?.context?.scene,
                          ].find((value): value is string => typeof value === "string" && value.trim().length > 0);

                          if (treaty.status === "breached") {
                            return (
                              <div className="mt-3 rounded-lg border border-[rgba(194,59,34,0.3)] bg-[rgba(194,59,34,0.06)] p-3 text-xs">
                                <span className="font-mono text-[10px] font-bold uppercase text-[var(--cinnabar)] block mb-1">
                                  Breach Chronicle
                                </span>
                                <p className="font-serif italic text-[var(--text-primary)] leading-relaxed">
                                  {narrativeText
                                    ? narrativeText
                                    : "No breach narrative is attached to this treaty record."}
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
                                  {narrativeText
                                    ? narrativeText
                                    : "No fulfillment narrative is attached to this treaty record."}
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
                                  The treaty record shows this accord expires in {treaty.days_remaining} days.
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

        {/* TAB 2: RECOGNIZED RIVALS & SECTS */}
        {activeTab === "rivals" && (
          <div className="space-y-6">
            <div className="rounded-2xl border border-[rgba(217,160,91,0.3)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-5 shadow-sm">
              <div className="flex items-center gap-2 text-[var(--gold)]">
                <Shield className="h-4 w-4" />
                <h3 className="font-serif text-sm font-bold uppercase tracking-wider">
                  Provincial Recognition &amp; Rival Balance
                </h3>
              </div>
              <p className="mt-2 text-xs text-[var(--text-secondary)] leading-relaxed">
                The Nine Provinces are populated by established sects with distinct doctrines, regional commerce ambitions, and martial vigilance. Their dispositions evolve directly from daily encounters, trade pacts, and border friction.
              </p>
            </div>

            <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
              {rivalsLoading ? (
                <div className="col-span-full py-12 text-center text-xs text-[var(--text-muted)]">
                  Gathering intelligence on provincial sects...
                </div>
              ) : rivalsQuery.isError && !rivalsQuery.data?.length ? (
                <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">Rival records are unavailable until they can be read.</div>
              ) : rivals.length === 0 ? (
                <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">
                  No recognized rival sects documented yet.
                </div>
              ) : (
                rivals.map((rival) => {
                  const badge = dispositionBadge(rival.disposition);
                  return (
                    <div
                      key={rival.rival_id}
                      className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm transition-all hover:border-[var(--border-strong)]"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-3">
                          <div>
                            <span className="font-mono text-[9px] uppercase tracking-wider text-[var(--gold)]">
                              {kindLabel(rival.tier)} Tier
                            </span>
                            <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
                              {rival.rival_name}
                            </h3>
                          </div>
                          <span
                            className={`rounded-full border px-2.5 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider ${badge.bg} ${badge.text} ${badge.border}`}
                          >
                            {badge.label}
                          </span>
                        </div>

                        <p className="mt-2.5 text-xs italic text-[var(--text-secondary)] font-serif">
                          &ldquo;{rival.doctrine}&rdquo;
                        </p>

                        {/* Stance Metrics */}
                        <div className="mt-4 grid grid-cols-3 gap-1.5 rounded-lg bg-[var(--surface-raised)] p-2.5 text-[10px] text-center font-mono">
                          <div>
                            <span className="text-[var(--text-muted)] block">Relation</span>
                            <span
                              className={`font-bold ${
                                rival.relation_score >= 0 ? "text-[var(--jade)]" : "text-[var(--cinnabar)]"
                              }`}
                            >
                              {rival.relation_score > 0 ? "+" : ""}
                              {rival.relation_score}
                            </span>
                          </div>
                          <div>
                            <span className="text-[var(--text-muted)] block">Trust</span>
                            <span className="font-bold text-[var(--gold)]">{rival.trust_score}</span>
                          </div>
                          <div>
                            <span className="text-[var(--text-muted)] block">Pressure</span>
                            <span className="font-bold text-[var(--text-primary)]">
                              {Math.round(rival.martial_pressure * 100)}%
                            </span>
                          </div>
                        </div>

                        {/* Latest Event Headline */}
                        {rival.latest_event_headline && (
                          <div className="mt-3.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs">
                            <span className="font-mono text-[9px] uppercase font-bold text-[var(--gold)] block mb-1">
                              Latest Known Dispatch
                            </span>
                            <p className="font-semibold text-[var(--text-primary)]">{rival.latest_event_headline}</p>
                            {rival.latest_event_summary && (
                              <p className="mt-1 text-[11px] text-[var(--text-secondary)]">{rival.latest_event_summary}</p>
                            )}
                          </div>
                        )}
                      </div>

                      <div className="mt-5 border-t border-[var(--border-subtle)] pt-3 flex items-center justify-between">
                        <Link
                          href="/decisions"
                          className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline"
                        >
                          <span>Respond in Decisions</span>
                          <ChevronRight className="h-3.5 w-3.5" />
                        </Link>
                        <button
                          type="button"
                          onClick={() => openProposalForRival(rival)}
                          className="rounded-md border border-[var(--border-strong)] bg-[var(--surface-raised)] px-2.5 py-1 text-[11px] font-medium text-[var(--gold)] hover:border-[var(--gold)] active:scale-95 transition-all"
                        >
                          Propose Pact
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        )}

        {/* TAB 3: REALM DISCOVERY & WORLD FEED */}
        {activeTab === "world_feed" && (
          <div className="space-y-6">
            {/* World Pressure Header */}
            <div className="rounded-2xl border border-[rgba(142,110,210,0.3)] bg-[linear-gradient(135deg,rgba(24,20,32,0.95),rgba(20,24,28,0.95))] p-5 shadow-sm">
              <div className="flex items-center gap-2 text-[#c3aef5]">
                <Compass className="h-4 w-4" />
                <h3 className="font-serif text-sm font-bold uppercase tracking-wider">
                  Living Realm Discovery &amp; World Pressure Feed
                </h3>
              </div>
              <p className="mt-2 text-xs text-[var(--text-secondary)] leading-relaxed">
                Discoveries, boundary tensions, and rival incursions that create responsive opportunities for your sect. Every dispatch links directly to canonical world state.
              </p>
            </div>

            {/* Filter Bar */}
            <div className="flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] shrink-0 flex items-center gap-1 mr-1">
                <Radio className="h-3.5 w-3.5 text-[#b89eed]" /> Filter:
              </span>
              {[
                { id: "all", label: "All Dispatches" },
                { id: "discovery", label: "Martial Discoveries" },
                { id: "rival_move", label: "Rival Moves" },
                { id: "landmark_contest", label: "Landmark Contests" },
                { id: "treaty_update", label: "Treaty Accords" },
                { id: "rumor", label: "Tensions & Rumors" },
              ].map((f) => (
                <button
                  type="button"
                  key={f.id}
                  onClick={() => setFeedFilter(f.id)}
                  className={`min-h-8 shrink-0 rounded-full border px-3 text-xs transition-all ${
                    feedFilter === f.id
                      ? "border-[#a686e0] bg-[rgba(142,110,210,0.2)] text-[#d4c2fa] font-medium"
                      : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>

            {/* Feed Items */}
            <div className="space-y-4">
              {worldFeedLoading ? (
                <div className="py-12 text-center text-xs text-[var(--text-muted)]">
                  Monitoring realm movements and discovery dispatches...
                </div>
              ) : worldFeedQuery.isError && !worldFeedQuery.data?.length ? (
                <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">The discovery feed is unavailable until it can be read.</div>
              ) : filteredWorldFeed.length === 0 ? (
                <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">
                  No dispatches found matching this filter.
                </div>
              ) : (
                filteredWorldFeed.map((item) => {
                  const typeLabel =
                    item.feed_type === "discovery"
                      ? "Discovery"
                      : item.feed_type === "rival_move"
                      ? "Rival Maneuver"
                      : item.feed_type === "landmark_contest"
                      ? "Landmark Contest"
                      : item.feed_type === "treaty_update"
                      ? "Treaty Accord"
                      : "Provincial Rumor";

                  const tagColor =
                    item.feed_type === "discovery"
                      ? "text-[var(--gold)] border-[rgba(217,160,91,0.3)] bg-[rgba(217,160,91,0.1)]"
                      : item.feed_type === "rival_move"
                      ? "text-[var(--cinnabar)] border-[rgba(194,59,34,0.3)] bg-[rgba(194,59,34,0.1)]"
                      : item.feed_type === "treaty_update"
                      ? "text-[var(--jade)] border-[rgba(118,170,152,0.3)] bg-[rgba(118,170,152,0.1)]"
                      : "text-[#b89eed] border-[rgba(142,110,210,0.3)] bg-[rgba(142,110,210,0.1)]";

                  return (
                    <article
                      key={item.id}
                      className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm transition-all hover:border-[var(--border-strong)]"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-center gap-2">
                          <span
                            className={`rounded-full border px-2.5 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider ${tagColor}`}
                          >
                            {typeLabel}
                          </span>
                          <span className="text-[10px] font-mono text-[var(--text-muted)]">
                            Provenance: {item.provenance_system}
                          </span>
                        </div>
                        <time className="text-[11px] font-mono text-[var(--text-muted)]">
                          {new Date(item.occurred_at).toLocaleDateString()}
                        </time>
                      </div>

                      <h3 className="mt-2 font-serif text-base font-bold text-[var(--text-primary)]">
                        {item.title}
                      </h3>
                      <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">
                        {item.summary}
                      </p>

                      <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3 text-xs">
                        {item.provenance_event_id ? (
                          <Link
                            href={`/story-chains/${item.provenance_event_id}`}
                            className="inline-flex items-center gap-1 font-semibold text-[var(--gold)] hover:underline"
                          >
                            <span>Inspect Provenance Thread</span>
                            <ChevronRight className="h-3.5 w-3.5" />
                          </Link>
                        ) : (
                          <span className="text-[11px] text-[var(--text-muted)]">Canonical Realm Event</span>
                        )}

                        {item.suggested_action && item.suggested_action_target && (
                          <Link
                            href={item.suggested_action_target as never}
                            className="inline-flex items-center gap-1.5 rounded-md bg-[var(--surface-raised)] border border-[var(--border-strong)] px-3 py-1.5 text-xs font-semibold text-[var(--jade)] hover:border-[var(--jade)] active:scale-95 transition-all"
                          >
                            <span>{item.suggested_action}</span>
                            <ArrowRight className="h-3 w-3" />
                          </Link>
                        )}
                      </div>
                    </article>
                  );
                })
              )}
            </div>
          </div>
        )}

        {/* TAB 4: REGIONAL LANDMARKS & INFLUENCE */}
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
                  ) : landmarksQuery.isError && !landmarksQuery.data?.length ? (
                    <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">Landmark records are unavailable until they can be read.</div>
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
                  aria-label="Close treaty proposal"
                  className="grid h-11 w-11 shrink-0 place-items-center rounded-lg text-[var(--text-muted)] hover:bg-[var(--surface-raised)] hover:text-[var(--text-primary)]"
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
              {proposalError && (
                <p role="alert" className="rounded-lg border border-[var(--cinnabar)] bg-[rgba(145,69,63,0.12)] p-3 text-xs text-[var(--cinnabar)]">
                  Treaty proposal could not be saved. {proposalError} Retry to send this same proposal safely.
                </p>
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
                    className="w-full rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-primary)] focus:border-[var(--jade)]"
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
                      className="w-full rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-primary)] focus:border-[var(--jade)] capitalize"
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

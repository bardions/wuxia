import { useEffect, useRef } from "react";
import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  ChevronRight,
  Compass,
  FileSignature,
  Handshake,
  Landmark,
  MapPin,
  Plus,
  Radio,
  Scroll,
  Shield,
  Swords,
  X,
} from "lucide-react";
import { LandmarkHeatmap } from "@/components/diplomacy/landmark-heatmap";
import { getWorldFeedEmptyState } from "@/components/diplomacy/diplomacy-view-model";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import type { Event, RegionalLandmarkInfluence, RivalSectRelation, Treaty, WorldFeedItem } from "@/lib/types";

const kindLabel = (kind: string) => kind.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function statusColor(status: string): string {
  switch (status) {
    case "active": return "text-[var(--jade)] border-[var(--jade)] bg-[rgba(118,170,152,0.1)]";
    case "fulfilled": return "text-[var(--gold)] border-[var(--gold)] bg-[rgba(217,160,91,0.1)]";
    case "breached": return "text-[var(--cinnabar)] border-[var(--cinnabar)] bg-[rgba(194,59,34,0.1)]";
    default: return "text-[var(--text-muted)] border-[var(--border-subtle)] bg-[var(--surface-raised)]";
  }
}

function dispositionBadge(disposition: string): { label: string; text: string; bg: string; border: string } {
  switch (disposition.toLowerCase()) {
    case "allied": return { label: "Allied", text: "text-[var(--jade)]", bg: "bg-[rgba(118,170,152,0.15)]", border: "border-[rgba(118,170,152,0.4)]" };
    case "neutral": return { label: "Neutral Accord", text: "text-[var(--gold)]", bg: "bg-[rgba(217,160,91,0.15)]", border: "border-[rgba(217,160,91,0.4)]" };
    case "competitive": return { label: "Wary Rival", text: "text-[var(--cinnabar)]", bg: "bg-[var(--surface-selected)]", border: "border-[var(--border-strong)]" };
    case "hostile": return { label: "Open Feud", text: "text-[var(--cinnabar)]", bg: "bg-[rgba(194,59,34,0.15)]", border: "border-[rgba(194,59,34,0.4)]" };
    default: return { label: disposition, text: "text-[var(--text-secondary)]", bg: "bg-[var(--surface-raised)]", border: "border-[var(--border-strong)]" };
  }
}

export function TreatiesPanel({ treaties, hasData, loading, error, events }: {
  treaties: Treaty[];
  hasData: boolean;
  loading: boolean;
  error: boolean;
  events: Event[];
}) {
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {loading ? (
          <div className="col-span-full py-12 text-center text-xs text-[var(--text-muted)]">Loading diplomatic contracts...</div>
        ) : error && !hasData ? (
          <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">Treaty state is unavailable until treaty records can be read.</div>
        ) : treaties.length === 0 ? (
          <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">No active or past treaties. Use the button above to propose a pact.</div>
        ) : treaties.map((treaty) => {
          const progressPct = treaty.duration_days > 0
            ? Math.round(((treaty.duration_days - treaty.days_remaining) / treaty.duration_days) * 100)
            : 100;
          const matchingEvent = events.find((event) =>
            (event.context?.treaty_id === treaty.id || (event.context?.target_sect_name === treaty.target_sect_name && event.event_type.includes("treaty")))
            && [event.context?.narrative, event.context?.consequence, event.context?.scene].some((value) => typeof value === "string" && value.trim().length > 0),
          );
          const narrativeText = [matchingEvent?.context?.narrative, matchingEvent?.context?.consequence, matchingEvent?.context?.scene]
            .find((value): value is string => typeof value === "string" && value.trim().length > 0);

          return (
            <div key={treaty.id} className="group relative flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm transition-all hover:border-[var(--border-strong)] hover:shadow-md">
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <div className="grid h-8 w-8 place-items-center rounded-lg bg-[var(--surface-raised)] text-[var(--gold)]"><Scroll className="h-4 w-4" /></div>
                    <div>
                      <h3 className="font-serif text-sm font-semibold text-[var(--text-primary)]">{kindLabel(treaty.kind)}</h3>
                      <p className="text-[11px] text-[var(--text-muted)]">With: <span className="font-medium text-[var(--text-secondary)]">{treaty.target_sect_name}</span></p>
                    </div>
                  </div>
                  <span className={`rounded-full border px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider ${statusColor(treaty.status)}`}>{treaty.status}</span>
                </div>
                <p className="mt-3 text-xs leading-relaxed text-[var(--text-secondary)]">{treaty.notes}</p>
                {(treaty.status === "breached" || treaty.status === "fulfilled") && (
                  <div className={`mt-3 rounded-lg border p-3 text-xs ${treaty.status === "breached" ? "border-[rgba(194,59,34,0.3)] bg-[rgba(194,59,34,0.06)]" : "border-[rgba(217,160,91,0.3)] bg-[rgba(217,160,91,0.06)]"}`}>
                    <span className={`mb-1 block font-mono text-[10px] font-bold uppercase ${treaty.status === "breached" ? "text-[var(--cinnabar)]" : "text-[var(--gold)]"}`}>{treaty.status === "breached" ? "Breach Chronicle" : "Fulfillment Annal"}</span>
                    <p className="font-serif italic leading-relaxed text-[var(--text-primary)]">{narrativeText || (treaty.status === "breached" ? "No breach narrative is attached to this treaty record." : "No fulfillment narrative is attached to this treaty record.")}</p>
                  </div>
                )}
                {treaty.days_remaining <= 5 && treaty.status === "active" && (
                  <div className="mt-3 rounded-lg border border-[rgba(217,160,91,0.3)] bg-[rgba(217,160,91,0.06)] p-3 text-xs">
                    <span className="mb-1 block font-mono text-[10px] font-bold uppercase text-[var(--gold)]">Impending Expiration</span>
                    <p className="text-[11px] leading-relaxed text-[var(--text-secondary)]">The treaty record shows this accord expires in {treaty.days_remaining} days.</p>
                  </div>
                )}
                <div className="mt-4 grid grid-cols-2 gap-2 rounded-lg bg-[var(--surface-raised)] p-3 text-[11px]">
                  {treaty.trade_yield_bonus > 0 && <div><span className="text-[var(--text-muted)]">Trade Yield:</span><p className="font-mono font-semibold text-[var(--jade)]">+{Math.round(treaty.trade_yield_bonus * 100)}%</p></div>}
                  {treaty.shared_mastery && <div><span className="text-[var(--text-muted)]">Shared Field:</span><p className="font-mono font-semibold text-[var(--gold)] capitalize">{treaty.shared_mastery}</p></div>}
                  <div><span className="text-[var(--text-muted)]">Breach Penalty:</span><p className="font-mono font-semibold text-[var(--cinnabar)]">-{treaty.breach_penalty_score} Trust</p></div>
                  <div><span className="text-[var(--text-muted)]">Days Remaining:</span><p className="font-mono font-semibold text-[var(--text-primary)]">{treaty.days_remaining} / {treaty.duration_days} d</p></div>
                </div>
              </div>
              <div className="mt-5 border-t border-[var(--border-subtle)] pt-3">
                <div className="flex items-center justify-between text-[10px] text-[var(--text-muted)]"><span>Treaty Duration</span><span>{progressPct}% Fulfilled</span></div>
                <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[var(--surface-raised)]"><div className={`h-full transition-all ${treaty.status === "fulfilled" ? "bg-[var(--gold)]" : treaty.status === "breached" ? "bg-[var(--cinnabar)]" : "bg-[var(--jade)]"}`} style={{ width: `${Math.min(100, Math.max(5, progressPct))}%` }} /></div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function RivalsPanel({ rivals, hasData, loading, error, onPropose }: {
  rivals: RivalSectRelation[];
  hasData: boolean;
  loading: boolean;
  error: boolean;
  onPropose: (rival: RivalSectRelation) => void;
}) {
  return (
    <div className="space-y-6">
      <div className="ink-surface rounded-2xl border border-[rgba(217,160,91,0.3)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-5 shadow-sm">
        <div className="flex items-center gap-2 text-[var(--gold)]"><Shield className="h-4 w-4" /><h3 className="font-serif text-sm font-bold uppercase tracking-wider">Provincial Recognition &amp; Rival Balance</h3></div>
        <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">The Nine Provinces are populated by established sects with distinct doctrines, regional commerce ambitions, and martial vigilance. Their dispositions evolve directly from daily encounters, trade pacts, and border friction.</p>
      </div>
      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {loading ? <div className="col-span-full py-12 text-center text-xs text-[var(--text-muted)]">Gathering intelligence on provincial sects...</div>
          : error && !hasData ? <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">Rival records are unavailable until they can be read.</div>
            : rivals.length === 0 ? <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">No recognized rival sects documented yet.</div>
              : rivals.map((rival) => {
                const badge = dispositionBadge(rival.disposition);
                return (
                  <div key={rival.rival_id} className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm transition-all hover:border-[var(--border-strong)]">
                    <div>
                      <div className="flex items-start justify-between gap-3">
                        <div><span className="font-mono text-[9px] uppercase tracking-wider text-[var(--gold)]">{kindLabel(rival.tier)} Tier</span><h3 className="font-serif text-base font-bold text-[var(--text-primary)]">{rival.rival_name}</h3></div>
                        <span className={`rounded-full border px-2.5 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider ${badge.bg} ${badge.text} ${badge.border}`}>{badge.label}</span>
                      </div>
                      <p className="mt-2.5 font-serif text-xs italic text-[var(--text-secondary)]">&ldquo;{rival.doctrine}&rdquo;</p>
                      <div className="mt-4 grid grid-cols-3 gap-1.5 rounded-lg bg-[var(--surface-raised)] p-2.5 text-center text-[10px] font-mono">
                        <div><span className="block text-[var(--text-muted)]">Relation</span><span className={`font-bold ${rival.relation_score >= 0 ? "text-[var(--jade)]" : "text-[var(--cinnabar)]"}`}>{rival.relation_score > 0 ? "+" : ""}{rival.relation_score}</span></div>
                        <div><span className="block text-[var(--text-muted)]">Trust</span><span className="font-bold text-[var(--gold)]">{rival.trust_score}</span></div>
                        <div><span className="block text-[var(--text-muted)]">Pressure</span><span className="font-bold text-[var(--text-primary)]">{Math.round(rival.martial_pressure * 100)}%</span></div>
                      </div>
                      {rival.latest_event_headline && <div className="mt-3.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs"><span className="mb-1 block font-mono text-[9px] font-bold uppercase text-[var(--gold)]">Latest Known Dispatch</span><p className="font-semibold text-[var(--text-primary)]">{rival.latest_event_headline}</p>{rival.latest_event_summary && <p className="mt-1 text-[11px] text-[var(--text-secondary)]">{rival.latest_event_summary}</p>}</div>}
                    </div>
                    <div className="mt-5 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
                      <Link href="/decisions" className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline"><span>Respond in Decisions</span><ChevronRight className="h-3.5 w-3.5" /></Link>
                      <button type="button" onClick={() => onPropose(rival)} className="rounded-md border border-[var(--border-strong)] bg-[var(--surface-raised)] px-2.5 py-1 text-[11px] font-medium text-[var(--gold)] transition-all hover:border-[var(--gold)] active:scale-95">Propose Pact</button>
                    </div>
                  </div>
                );
              })}
      </div>
    </div>
  );
}

const feedFilters = [
  { id: "all", label: "All Dispatches" },
  { id: "discovery", label: "Martial Discoveries" },
  { id: "rival_move", label: "Rival Moves" },
  { id: "landmark_contest", label: "Landmark Contests" },
  { id: "treaty_update", label: "Treaty Accords" },
  { id: "rumor", label: "Tensions & Rumors" },
];

export function WorldFeedPanel({ items, hasData, loading, error, filter, onFilterChange }: {
  items: WorldFeedItem[];
  hasData: boolean;
  loading: boolean;
  error: boolean;
  filter: string;
  onFilterChange: (filter: string) => void;
}) {
  const emptyState = getWorldFeedEmptyState({ itemCount: items.length, hasData, loading, error });

  return (
    <div className="space-y-6">
      <div className="ink-surface rounded-2xl border border-[rgba(142,110,210,0.3)] bg-[linear-gradient(135deg,rgba(24,20,32,0.95),rgba(20,24,28,0.95))] p-5 shadow-sm">
        <div className="flex items-center gap-2 text-[var(--mist)]"><Compass className="h-4 w-4" /><h3 className="font-serif text-sm font-bold uppercase tracking-wider">Living Realm Discovery &amp; World Pressure Feed</h3></div>
        <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">Discoveries, boundary tensions, and rival incursions that create responsive opportunities for your sect. Every dispatch links directly to canonical world state.</p>
      </div>
      <div className="flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar">
        <span className="mr-1 flex shrink-0 items-center gap-1 text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]"><Radio className="h-3.5 w-3.5 text-[var(--mist)]" />Filter:</span>
        {feedFilters.map((item) => <button type="button" key={item.id} onClick={() => onFilterChange(item.id)} className={`min-h-8 shrink-0 rounded-full border px-3 text-xs transition-all ${filter === item.id ? "border-[var(--mist)] bg-[var(--surface-selected)] font-medium text-[var(--mist)]" : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"}`}>{item.label}</button>)}
      </div>
      <div className="space-y-4">
        {emptyState === "loading" ? <div className="py-12 text-center text-xs text-[var(--text-muted)]">Monitoring realm movements and discovery dispatches...</div>
          : emptyState === "unavailable" ? <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">The discovery feed is unavailable until it can be read.</div>
            : emptyState === "empty" ? <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">No dispatches found matching this filter.</div>
              : items.map((item) => {
                const typeLabel = item.feed_type === "discovery" ? "Discovery" : item.feed_type === "rival_move" ? "Rival Maneuver" : item.feed_type === "landmark_contest" ? "Landmark Contest" : item.feed_type === "treaty_update" ? "Treaty Accord" : "Provincial Rumor";
                const tagColor = item.feed_type === "discovery" ? "text-[var(--gold)] border-[var(--border-strong)] bg-[var(--surface-selected)]" : item.feed_type === "rival_move" ? "text-[var(--cinnabar)] border-[var(--border-strong)] bg-[var(--surface-selected)]" : item.feed_type === "treaty_update" ? "text-[var(--jade)] border-[var(--border-strong)] bg-[var(--surface-selected)]" : "text-[var(--mist)] border-[var(--border-strong)] bg-[var(--surface-selected)]";
                return (
                  <article key={item.id} className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm transition-all hover:border-[var(--border-strong)]">
                    <div className="flex items-start justify-between gap-3"><div className="flex items-center gap-2"><span className={`rounded-full border px-2.5 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider ${tagColor}`}>{typeLabel}</span><span className="text-[10px] font-mono text-[var(--text-muted)]">Provenance: {item.provenance_system}</span></div><time className="text-[11px] font-mono text-[var(--text-muted)]">{new Date(item.occurred_at).toLocaleDateString()}</time></div>
                    <h3 className="mt-2 font-serif text-base font-bold text-[var(--text-primary)]">{item.title}</h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">{item.summary}</p>
                    <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3 text-xs">
                      {item.provenance_event_id ? <Link href={`/story-chains/${item.provenance_event_id}`} className="inline-flex items-center gap-1 font-semibold text-[var(--gold)] hover:underline"><span>Inspect Provenance Thread</span><ChevronRight className="h-3.5 w-3.5" /></Link> : <span className="text-[11px] text-[var(--text-muted)]">Canonical Realm Event</span>}
                      {item.suggested_action && item.suggested_action_target && <Link href={item.suggested_action_target as never} className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--jade)] transition-all hover:border-[var(--jade)] active:scale-95"><span>{item.suggested_action}</span><ArrowRight className="h-3 w-3" /></Link>}
                    </div>
                  </article>
                );
              })}
      </div>
    </div>
  );
}

export function LandmarksPanel({
  landmarks,
  distinctRegions,
  filteredLandmarks,
  hasData,
  loading,
  error,
  viewMode,
  onViewModeChange,
  selectedRegion,
  onRegionChange,
  selectedLandmark,
  onSelectLandmark,
  events,
  sectName,
}: {
  landmarks: RegionalLandmarkInfluence[];
  distinctRegions: string[];
  filteredLandmarks: RegionalLandmarkInfluence[];
  hasData: boolean;
  loading: boolean;
  error: boolean;
  viewMode: "map" | "grid";
  onViewModeChange: (mode: "map" | "grid") => void;
  selectedRegion: string;
  onRegionChange: (region: string) => void;
  selectedLandmark: RegionalLandmarkInfluence | null;
  onSelectLandmark: (landmark: RegionalLandmarkInfluence) => void;
  events: Event[];
  sectName?: string;
}) {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 border-b border-[var(--border-subtle)] pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2"><Compass className="h-4 w-4 text-[var(--gold)]" /><h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">Provincial Hegemony &amp; Landmarks</h3></div>
        <div className="flex shrink-0 items-center rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-1">
          <button type="button" onClick={() => onViewModeChange("map")} className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${viewMode === "map" ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] shadow-sm" : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"}`}><MapPin className="h-3.5 w-3.5" /><span>Hegemony Atlas (SVG)</span></button>
          <button type="button" onClick={() => onViewModeChange("grid")} className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${viewMode === "grid" ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] shadow-sm" : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"}`}><Landmark className="h-3.5 w-3.5" /><span>Cards Grid</span></button>
        </div>
      </div>
      {viewMode === "map" ? (
        <LandmarkHeatmap landmarks={landmarks} selectedLandmarkId={selectedLandmark?.landmark_id} onSelectLandmark={onSelectLandmark} sectName={sectName} />
      ) : (
        <div className="space-y-6">
          {distinctRegions.length > 0 && (
            <div className="flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar">
              <span className="mr-1 flex shrink-0 items-center gap-1 text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]"><MapPin className="h-3.5 w-3.5 text-[var(--gold)]" />Region:</span>
              <button type="button" onClick={() => onRegionChange("all")} className={`min-h-8 shrink-0 rounded-full border px-3 text-xs transition-all ${selectedRegion === "all" ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] font-medium text-[var(--gold)]" : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"}`}>All Regions ({landmarks.length})</button>
              {distinctRegions.map((region) => <button type="button" key={region} onClick={() => onRegionChange(region)} className={`min-h-8 shrink-0 rounded-full border px-3 text-xs transition-all ${selectedRegion === region ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] font-medium text-[var(--gold)]" : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"}`}>{region} ({landmarks.filter((landmark) => landmark.region_name === region).length})</button>)}
            </div>
          )}
          <div className="grid gap-6 lg:grid-cols-3">
            {loading ? <div className="col-span-full py-12 text-center text-xs text-[var(--text-muted)]">Analyzing provincial landmarks...</div>
              : error && !hasData ? <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">Landmark records are unavailable until they can be read.</div>
                : filteredLandmarks.length === 0 ? <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">No regional landmarks found for this filter.</div>
                  : filteredLandmarks.map((landmark) => {
                    const selected = selectedLandmark?.landmark_id === landmark.landmark_id;
                    const matchingEvent = events.find((event) =>
                      (event.context?.landmark_id === landmark.landmark_id || event.context?.landmark_name === landmark.landmark_name || (event.context?.region_name === landmark.region_name && event.event_type.includes("landmark")))
                      && [event.context?.scene, event.context?.consequence, event.context?.narrative].some(Boolean),
                    );
                    const headline = [matchingEvent?.context?.narrative, matchingEvent?.context?.consequence, matchingEvent?.context?.scene].find((value): value is string => typeof value === "string")
                      || (landmark.status === "dominant" ? `${landmark.dominant_sect_name || "A prevailing sect"} holds uncontested gravity across ${landmark.region_name}.` : landmark.status === "contested" ? `Rival disciples skirmish along the perimeter passes of ${landmark.landmark_name}.` : "The sanctuary remains quiet, awaiting a sect strong enough to claim its gravity.");
                    return (
                      <div key={landmark.landmark_id} onClick={() => onSelectLandmark(landmark)} className={`cursor-pointer rounded-xl border bg-[var(--surface)] p-5 text-left shadow-sm transition-all hover:border-[var(--border-strong)] hover:shadow-md ${selected ? "border-[var(--gold)] ring-1 ring-[var(--gold)]" : "border-[var(--border-subtle)]"}`}>
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-center gap-2"><div className="grid h-9 w-9 place-items-center rounded-lg bg-[rgba(217,160,91,0.15)] text-[var(--gold)]"><Landmark className="h-5 w-5" /></div><div><h3 className="font-serif text-sm font-semibold text-[var(--text-primary)]">{landmark.landmark_name}</h3><p className="flex items-center gap-1 text-[11px] text-[var(--text-muted)]"><MapPin className="h-3 w-3" /><span>{landmark.region_name}</span></p></div></div>
                          <span className={`rounded-full border px-2 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider ${landmark.status === "dominant" ? "border-[var(--jade)] bg-[rgba(118,170,152,0.15)] text-[var(--jade)]" : landmark.status === "contested" ? "border-[var(--cinnabar)] bg-[rgba(194,59,34,0.15)] text-[var(--cinnabar)]" : "border-[var(--border-subtle)] text-[var(--text-muted)]"}`}>{landmark.status}</span>
                        </div>
                        <div className="mt-4 flex items-center justify-between text-xs"><span className="text-[var(--text-muted)]">Dominant Affinity:</span><span className="font-mono font-semibold capitalize text-[var(--gold)]">{landmark.dominant_affinity}</span></div>
                        <div className="mt-1 flex items-center justify-between text-xs"><span className="text-[var(--text-muted)]">Prestige Gravity:</span><span className="font-mono font-semibold text-[var(--jade)]">+{landmark.prestige_gravity} / season</span></div>
                        <div className="mt-4 border-t border-[var(--border-subtle)] pt-3">
                          <div className="flex items-center justify-between text-xs"><span className="text-[var(--text-muted)]">Top Influence:</span><span className="font-medium text-[var(--text-primary)]">{landmark.dominant_sect_name || "Contested Territory"}</span></div>
                          <div className="mt-2 space-y-1">{landmark.sect_influence_shares.slice(0, 2).map((share) => <div key={share.sect_id} className="flex items-center justify-between text-[10px] text-[var(--text-muted)]"><span className={share.is_player ? "font-medium text-[var(--jade)]" : ""}>{share.sect_name}</span><span className="font-mono">{share.share_percentage}%</span></div>)}</div>
                          <div className="mt-3 rounded-lg border border-[rgba(217,160,91,0.2)] bg-[rgba(217,160,91,0.04)] p-2.5 text-[11px]"><span className="mb-0.5 block font-mono text-[9px] font-bold uppercase text-[var(--gold)]">Hegemony Chronicle</span><p className="font-serif italic leading-relaxed text-[var(--text-primary)]">&ldquo;{headline}&rdquo;</p>{matchingEvent && <Link href={`/story-chains/${matchingEvent.id}`} className="mt-1.5 inline-flex items-center gap-1 text-[10px] font-semibold text-[var(--jade)] hover:underline"><span>Witness transition thread</span><ChevronRight className="h-3 w-3" /></Link>}</div>
                        </div>
                      </div>
                    );
                  })}
          </div>
        </div>
      )}
    </div>
  );
}

export function TreatyProposalDialog({
  open,
  kind,
  targetSectName,
  targetSectId,
  isOnline,
  durationDays,
  sharedMastery,
  success,
  error,
  pending,
  onKindChange,
  onTargetChange,
  onDurationChange,
  onMasteryChange,
  onClose,
  onSubmit,
}: {
  open: boolean;
  kind: string;
  targetSectName: string;
  targetSectId: string;
  isOnline: boolean;
  durationDays: number;
  sharedMastery: string;
  success: string | null;
  error: string | null;
  pending: boolean;
  onKindChange: (kind: string) => void;
  onTargetChange: (id: string, name: string) => void;
  onDurationChange: (days: number) => void;
  onMasteryChange: (mastery: string) => void;
  onClose: () => void;
  onSubmit: () => void;
}) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open || !dialogRef.current) return;
    const dialog = dialogRef.current;
    const previouslyFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const focusableSelector = "a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex='-1'])";
    const getFocusable = () => Array.from(dialog.querySelectorAll<HTMLElement>(focusableSelector))
      .filter((element) => element.getClientRects().length > 0 && window.getComputedStyle(element).visibility !== "hidden");
    (getFocusable()[0] || dialog).focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab") return;

      const focusable = getFocusable();
      if (!focusable.length) {
        event.preventDefault();
        dialog.focus();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || !dialog.contains(document.activeElement))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !dialog.contains(document.activeElement))) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      if (previouslyFocused?.isConnected) previouslyFocused.focus();
    };
  }, [open]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm animate-fade-in">
      <div ref={dialogRef} role="dialog" aria-modal="true" aria-labelledby="treaty-proposal-title" tabIndex={-1} className="w-full max-w-lg space-y-5 rounded-2xl border border-[var(--border-strong)] bg-[var(--surface)] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3"><div className="flex items-center gap-2"><FileSignature className="h-5 w-5 text-[var(--gold)]" /><h3 id="treaty-proposal-title" className="font-serif text-base font-semibold text-[var(--text-primary)]">Draft Diplomatic Treaty</h3></div><button type="button" onClick={onClose} aria-label="Close treaty proposal" className="grid h-11 w-11 shrink-0 place-items-center rounded-lg text-[var(--text-muted)] hover:bg-[var(--surface-raised)] hover:text-[var(--text-primary)]"><X className="h-5 w-5" /></button></div>
        {success && <div className="flex items-center gap-2 rounded-lg border border-[var(--jade)] bg-[rgba(118,170,152,0.2)] p-3 text-xs font-medium text-[var(--jade)]"><CheckCircle2 className="h-4 w-4 shrink-0" /><span>{success}</span></div>}
        {error && <p role="alert" className="rounded-lg border border-[var(--cinnabar)] bg-[rgba(145,69,63,0.12)] p-3 text-xs text-[var(--cinnabar)]">Treaty proposal could not be saved. {error} Retry to send this same proposal safely.</p>}
        {!isOnline && <div className="mb-4"><AsyncStateNotice kind="offline" message="Treaty proposals cannot be sent offline. Reconnect before dispatching this pact." /></div>}
        <div className="space-y-4 text-xs">
          <div><label className="mb-1 block font-medium text-[var(--text-secondary)]">Target Rival Sect</label><select value={targetSectId} onChange={(event) => onTargetChange(event.target.value, event.target.selectedOptions[0]?.textContent?.split(" (")[0] || targetSectName)} className="w-full rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-primary)] focus:border-[var(--jade)]"><option value="rival-1">Azure Crane Pavilion (Scholarly / Commercial)</option><option value="rival-2">Iron Lotus Sect (Martial / Defensive)</option><option value="rival-3">Viper Nest Pavilion (Shadow / Cunning)</option></select></div>
          <div><label className="mb-1 block font-medium text-[var(--text-secondary)]">Treaty Form</label><div className="grid grid-cols-2 gap-2">{[{ kind: "trade_agreement", label: "Trade Agreement", desc: "+15% commerce yield" }, { kind: "non_aggression_pact", label: "Non-Aggression Pact", desc: "Halts hostility growth" }, { kind: "research_union", label: "Research Union", desc: "Shared affinity synthesis" }, { kind: "defensive_alliance", label: "Defensive Alliance", desc: "Mutual defense & war support" }].map((item) => <button type="button" key={item.kind} onClick={() => onKindChange(item.kind)} className={`rounded-lg border p-3 text-left transition-all ${kind === item.kind ? "border-[var(--jade)] bg-[rgba(118,170,152,0.15)] ring-1 ring-[var(--jade)]" : "border-[var(--border-subtle)] bg-[var(--surface-raised)] hover:border-[var(--border-strong)]"}`}><p className="font-medium text-[var(--text-primary)]">{item.label}</p><p className="mt-0.5 text-[10px] text-[var(--text-muted)]">{item.desc}</p></button>)}</div></div>
          <div><div className="mb-1 flex justify-between font-medium text-[var(--text-secondary)]"><span>Duration</span><span className="font-mono text-[var(--gold)]">{durationDays} Days</span></div><input type="range" min="15" max="60" step="15" value={durationDays} onChange={(event) => onDurationChange(Number(event.target.value))} className="w-full accent-[var(--jade)]" /><div className="flex justify-between text-[10px] text-[var(--text-muted)]"><span>15 Days</span><span>30 Days</span><span>45 Days</span><span>60 Days</span></div></div>
          {kind === "research_union" && <div><label className="mb-1 block font-medium text-[var(--text-secondary)]">Joint Research Field</label><select value={sharedMastery} onChange={(event) => onMasteryChange(event.target.value)} className="w-full rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-primary)] focus:border-[var(--jade)] capitalize"><option value="scholar">Scholar &amp; Scripture Archives</option><option value="alchemy">Alchemy &amp; Pill Forging</option><option value="formation">Array Formations</option><option value="sword">Sword Dao Techniques</option></select></div>}
        </div>
        <div className="flex items-center justify-end gap-3 border-t border-[var(--border-subtle)] pt-4"><button type="button" onClick={onClose} className="rounded-lg border border-[var(--border-subtle)] px-4 py-2 text-xs font-semibold text-[var(--text-secondary)] hover:bg-[var(--surface-raised)]">Cancel</button><button type="button" disabled={pending || !isOnline} onClick={onSubmit} className="rounded-lg bg-[var(--jade)] px-5 py-2 text-xs font-semibold text-white shadow-sm transition-all hover:bg-[#5f8f80] active:scale-95 disabled:opacity-50">{pending ? "Submitting..." : !isOnline ? "Unavailable offline" : "Seal & Dispatch Treaty"}</button></div>
      </div>
    </div>
  );
}
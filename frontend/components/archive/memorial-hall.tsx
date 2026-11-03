"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  Award,
  BookOpen,
  ChevronRight,
  Crown,
  Flame,
  Heart,
  History,
  Info,
  Medal,
  Mountain,
  Scroll,
  Search,
  Shield,
  Sparkles,
  Swords,
  Users,
} from "lucide-react";
import type { Agent } from "@/lib/types";

export interface AncestorRecord {
  id: string;
  name: string;
  posthumousTitle: string;
  category: "ascended" | "martyred" | "founding";
  realmReached: string;
  era: string;
  year?: number;
  season?: string;
  departureCause: string;
  epitaph: string;
  legacyBlessing: string;
  tributesCount: number;
}

const DEFAULT_ANCESTORS: AncestorRecord[] = [
  {
    id: "anc-1",
    name: "Patriarch Shen Feng",
    posthumousTitle: "The Grand Gale Immortal",
    category: "founding",
    realmReached: "Spirit Severing Realm (Tier VII)",
    era: "Founding Epoch, Year 1",
    year: 1,
    season: "spring",
    departureCause: "Ascended beyond the Heavenly Tribulation",
    epitaph:
      "When the mountain winds blow through the bamboo peaks, know that the path was cleared by a solitary blade.",
    legacyBlessing: "+15 Max Sect Momentum Cap & +10% Breakthrough Resonance",
    tributesCount: 42,
  },
  {
    id: "anc-2",
    name: "Elder Yue Lingxi",
    posthumousTitle: "The Iron Lotus Martyr",
    category: "martyred",
    realmReached: "Golden Core Realm (Tier IV)",
    era: "Ancient Ruins Expedition, Year 1",
    year: 1,
    season: "autumn",
    departureCause: "Fell sealing the Forbidden Beast of the Obsidian Abyss",
    epitaph:
      "A body may break into dust, but the lineage shall stand unbowed before the storm.",
    legacyBlessing: "+8% Expedition Casualty Prevention & +5 Defensive Resilience",
    tributesCount: 38,
  },
  {
    id: "anc-3",
    name: "Disciple Xiao Ran",
    posthumousTitle: "The Swift Crane Hero",
    category: "martyred",
    realmReached: "Foundation Establishment (Tier II)",
    era: "Regional Feud Defense, Year 2",
    year: 2,
    season: "summer",
    departureCause: "Held the Eastern Mountain Pass against three rival sects",
    epitaph:
      "One step backward was oblivion; one step forward was the sect's tomorrow.",
    legacyBlessing: "+5% Scout Speed & Rapid Discovery in Frontier Realms",
    tributesCount: 29,
  },
  {
    id: "anc-4",
    name: "Grand Alchemist Bo Hu",
    posthumousTitle: "The Hundred Herbs Sage",
    category: "ascended",
    realmReached: "Nascent Soul Realm (Tier V)",
    era: "Peaceful Hermitage, Year 2",
    year: 2,
    season: "winter",
    departureCause: "Refined the Celestial Elixir and passed peacefully in samadhi",
    epitaph:
      "Every bitter leaf carries a drop of truth; every patient furnace yields gold.",
    legacyBlessing: "+12% Pill Crafting Yield & Reduced Cultivation Rebound",
    tributesCount: 35,
  },
];

interface MemorialHallProps {
  sectName?: string;
  onSelectEra?: (year: number, season?: string) => void;
}

export function MemorialHall(props: MemorialHallProps) {
  if (process.env.NEXT_PUBLIC_DEMO_MODE === "true") {
    return (
      <div>
        <p role="status" className="mb-4 text-sm text-[var(--text-secondary)]">
          Demo memorial records only. Tributes are local previews; no history or gameplay bonuses are recorded.
        </p>
        <MemorialHallPreview {...props} />
      </div>
    );
  }
  return (
    <section aria-label="Memorial records unavailable" className="space-y-4 border-y border-[var(--border-subtle)] py-6">
      <h2 className="font-serif text-2xl text-[var(--text-primary)]">Memorial Hall of Ancestors</h2>
      <p className="text-sm text-[var(--text-secondary)]">
        Canonical memorial records are not available. Ancestor histories, tribute totals, and legacy bonuses cannot be shown from the current API.
      </p>
      <Link href="/archive?tab=chronicles" className="inline-flex min-h-11 items-center gap-2 text-sm text-[var(--jade)]">
        <BookOpen className="h-4 w-4" /> Read seasonal annals
      </Link>
    </section>
  );
}

function MemorialHallPreview({ sectName = "The Living Sect", onSelectEra }: MemorialHallProps) {
  const [ancestors, setAncestors] = useState<AncestorRecord[]>(DEFAULT_ANCESTORS);
  const [activeCategory, setActiveCategory] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [offeredAncestorId, setOfferedAncestorId] = useState<string | null>(null);
  const [blessingQuote, setBlessingQuote] = useState<string | null>(null);

  const handleOfferIncense = (id: string) => {
    setAncestors((prev) =>
      prev.map((anc) => (anc.id === id ? { ...anc, tributesCount: anc.tributesCount + 1 } : anc))
    );
    const target = ancestors.find((a) => a.id === id);
    setOfferedAncestorId(id);
    setBlessingQuote(target?.epitaph || "The ancestral soul receives your reverence.");

    setTimeout(() => {
      setOfferedAncestorId(null);
    }, 3000);
  };

  const filteredAncestors = ancestors.filter((anc) => {
    if (activeCategory !== "all" && anc.category !== activeCategory) return false;
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      return (
        anc.name.toLowerCase().includes(q) ||
        anc.posthumousTitle.toLowerCase().includes(q) ||
        anc.epitaph.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const categoryColor = (cat: string) => {
    switch (cat) {
      case "founding":
        return "text-[var(--gold)] border-[var(--gold)] bg-[rgba(217,160,91,0.15)]";
      case "ascended":
        return "text-[var(--jade)] border-[var(--jade)] bg-[rgba(118,170,152,0.15)]";
      case "martyred":
        return "text-[var(--cinnabar)] border-[var(--cinnabar)] bg-[rgba(194,59,34,0.15)]";
      default:
        return "text-[var(--text-muted)] border-[var(--border-subtle)] bg-[var(--surface-raised)]";
    }
  };

  return (
    <div className="space-y-6">
      {/* Shrine Memorial Hero Banner */}
      <div className="ink-surface relative overflow-hidden rounded-2xl border border-[rgba(217,160,91,0.3)] bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[rgba(28,24,18,0.95)] via-[var(--surface)] to-[var(--background)] p-6 shadow-xl sm:p-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-3 max-w-2xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-3 py-1 text-[11px] font-mono font-bold uppercase tracking-widest text-[var(--gold)]">
              <History className="h-3.5 w-3.5" />
              <span>Sanctum of Ancestral Remembrance</span>
            </div>
            <h2 className="font-serif text-2xl font-bold tracking-tight text-[var(--text-primary)] sm:text-3xl">
              Memorial Hall of Ancestors
            </h2>
            <p className="text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
              Those who forged the bedrock of {sectName}. Here lie the eternal epitaphs, posthumous honors, and persistent legacy blessings of fallen martyrs and ascended masters.
            </p>

            {blessingQuote && (
              <div className="mt-3 flex items-start gap-2.5 rounded-xl border border-[var(--gold)] bg-[rgba(217,160,91,0.1)] p-3 text-xs text-[var(--gold)] animate-fadeIn">
                <Flame className="h-4 w-4 shrink-0 mt-0.5 animate-pulse" />
                <p className="italic font-serif leading-relaxed">&ldquo;{blessingQuote}&rdquo;</p>
              </div>
            )}
          </div>

          {/* Shrine Summary Numbers */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 shrink-0">
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-center">
              <Crown className="mx-auto h-4 w-4 text-[var(--gold)] mb-1" />
              <p className="font-mono text-base font-bold text-[var(--gold)]">
                {ancestors.filter((a) => a.category === "founding").length}
              </p>
              <p className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">Patriarchs</p>
            </div>
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-center">
              <Sparkles className="mx-auto h-4 w-4 text-[var(--jade)] mb-1" />
              <p className="font-mono text-base font-bold text-[var(--jade)]">
                {ancestors.filter((a) => a.category === "ascended").length}
              </p>
              <p className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">Ascended</p>
            </div>
            <div className="col-span-2 sm:col-span-1 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-center">
              <Shield className="mx-auto h-4 w-4 text-[var(--cinnabar)] mb-1" />
              <p className="font-mono text-base font-bold text-[var(--cinnabar)]">
                {ancestors.filter((a) => a.category === "martyred").length}
              </p>
              <p className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider">Martyrs</p>
            </div>
          </div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-4">
        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
          {[
            { id: "all", label: "All Ancestors" },
            { id: "founding", label: "Founders" },
            { id: "ascended", label: "Ascended Immortals" },
            { id: "martyred", label: "Martyrs of the Sect" },
          ].map((tab) => (
            <button
              type="button"
              key={tab.id}
              onClick={() => setActiveCategory(tab.id)}
              className={`rounded-full border px-3 py-1 text-xs transition-all ${
                activeCategory === tab.id
                  ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] text-[var(--gold)] font-semibold"
                  : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Search Input */}
        <div className="relative w-full sm:w-64">
          <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-[var(--text-muted)]" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search tomb records..."
            className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--surface)] pl-9 pr-3 py-1.5 text-xs text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold)]"
          />
        </div>
      </div>

      {/* Ancestral Tomb Records Grid */}
      <div className="grid gap-6 md:grid-cols-2">
        {filteredAncestors.length === 0 ? (
          <div className="col-span-full rounded-xl border border-dashed border-[var(--border-strong)] p-12 text-center text-xs text-[var(--text-muted)]">
            No ancestral records matching your query.
          </div>
        ) : (
          filteredAncestors.map((ancestor) => {
            const isOffered = offeredAncestorId === ancestor.id;

            return (
              <div
                key={ancestor.id}
                className="ink-surface group relative flex flex-col justify-between rounded-2xl border border-[rgba(217,160,91,0.25)] bg-[linear-gradient(145deg,rgba(22,26,28,0.9),rgba(26,22,16,0.95))] p-6 shadow-md transition-all hover:border-[var(--gold)] hover:shadow-xl"
              >
                <div>
                  {/* Tomb Plaque Header */}
                  <div className="flex items-start justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
                    <div>
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider ${categoryColor(
                          ancestor.category
                        )}`}
                      >
                        {ancestor.category}
                      </span>
                      <h3 className="mt-2 font-serif text-lg font-bold text-[var(--text-primary)] group-hover:text-[var(--gold)] transition-colors">
                        {ancestor.name}
                      </h3>
                      <p className="font-serif text-xs font-semibold text-[var(--gold)] mt-0.5">
                        {ancestor.posthumousTitle}
                      </p>
                    </div>

                    <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.12)] font-serif text-lg font-bold text-[var(--gold)]">
                      {ancestor.name.slice(0, 1)}
                    </div>
                  </div>

                  {/* Life Record Details */}
                  <div className="mt-4 space-y-2 text-xs">
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="text-[var(--text-muted)] font-mono">Culmination:</span>
                      <span className="font-semibold text-[var(--jade)]">{ancestor.realmReached}</span>
                    </div>
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="text-[var(--text-muted)] font-mono">Period:</span>
                      <span className="text-[var(--text-secondary)]">{ancestor.era}</span>
                    </div>
                    <div className="text-[11px]">
                      <span className="text-[var(--text-muted)] font-mono block mb-0.5">Departure:</span>
                      <p className="text-[var(--text-secondary)] leading-relaxed">{ancestor.departureCause}</p>
                    </div>
                  </div>

                  {/* Carved Epitaph */}
                  <div className="mt-4 rounded-xl border border-[rgba(217,160,91,0.15)] bg-[rgba(217,160,91,0.04)] p-4">
                    <p className="font-serif text-xs italic leading-relaxed text-[var(--text-primary)]">
                      &ldquo;{ancestor.epitaph}&rdquo;
                    </p>
                  </div>

                  {/* Legacy Blessing */}
                  <div className="mt-4 flex items-center gap-2 rounded-lg bg-[var(--surface-raised)] p-2.5 text-xs text-[var(--jade)]">
                    <Sparkles className="h-4 w-4 shrink-0 text-[var(--gold)]" />
                    <span className="font-mono text-[11px] font-semibold leading-tight">
                      {ancestor.legacyBlessing}
                    </span>
                  </div>

                  {/* Wire to Seasonal Annals */}
                  {ancestor.year && onSelectEra && (
                    <div className="mt-3">
                      <button
                        type="button"
                        onClick={() => onSelectEra(ancestor.year!, ancestor.season)}
                        className="inline-flex min-h-11 w-full items-center justify-between rounded-lg border border-[var(--border-subtle)] bg-[var(--surface)] px-3 py-2 text-xs font-semibold text-[var(--gold)] hover:border-[var(--gold)] hover:bg-[rgba(217,160,91,0.08)] transition-all"
                      >
                        <span className="flex items-center gap-1.5">
                          <BookOpen className="h-3.5 w-3.5" />
                          <span>Read Year {ancestor.year} {ancestor.season ? `${ancestor.season} ` : ""}Annals</span>
                        </span>
                        <ChevronRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  )}
                </div>

                {/* Offering & Libation Action Footer */}
                <div className="mt-5 flex items-center justify-between border-t border-[var(--border-subtle)] pt-4">
                  <span className="text-[11px] font-mono text-[var(--text-muted)] flex items-center gap-1.5">
                    <Flame className="h-3.5 w-3.5 text-[var(--gold)]" />
                    <span>{ancestor.tributesCount} Incense Offerings</span>
                  </span>

                  <button
                    type="button"
                    onClick={() => handleOfferIncense(ancestor.id)}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition-all active:scale-95 ${
                      isOffered
                        ? "border-[var(--gold)] bg-[rgba(217,160,91,0.25)] text-[var(--gold)] shadow-sm"
                        : "border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--text-primary)] hover:border-[var(--gold)] hover:text-[var(--gold)]"
                    }`}
                  >
                    <Flame className={`h-3.5 w-3.5 ${isOffered ? "animate-bounce text-[var(--gold)]" : ""}`} />
                    <span>{isOffered ? "Incense Burning..." : "Offer Incense"}</span>
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

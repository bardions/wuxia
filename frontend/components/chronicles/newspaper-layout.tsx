"use client";

import React from "react";
import Link from "next/link";
import {
  Award,
  BookOpen,
  Calendar,
  Compass,
  Crown,
  Flame,
  Globe,
  History,
  Info,
  MapPin,
  Mountain,
  Scroll,
  Sparkles,
  Swords,
  TrendingUp,
  Users,
} from "lucide-react";
import { InteractiveNarrative } from "@/components/chronicles/interactive-narrative";
import type { Agent, Chronicle, Event, Sect } from "@/lib/types";

interface NewspaperLayoutProps {
  chronicle?: Chronicle | null;
  events?: Event[];
  agents?: Agent[];
  sect?: Sect | null;
  fontSize?: "normal" | "large";
}

function formatDate(value?: string) {
  if (!value) return "Autumn Month, Auspicious Day";
  return new Intl.DateTimeFormat("en-US", {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

export function ChronicleNewspaperLayout({
  chronicle,
  events = [],
  agents = [],
  sect,
  fontSize = "normal",
}: NewspaperLayoutProps) {
  const narrative = chronicle?.narrative || "The chronicler's ink is currently drying on the parchment...";
  const paragraphs = narrative.split(/\n+/).filter((p) => p.trim().length > 0);
  const leadParagraph = paragraphs[0] || "";
  const remainingParagraphs = paragraphs.slice(1);

  // Extract first letter for drop cap
  const dropCapLetter = leadParagraph.charAt(0);
  const leadRest = leadParagraph.slice(1);

  const recentEvents = events.slice(0, 4);
  const activeDisciplesCount = agents.length;
  const masterAgent = agents.find((a) => a.name.toLowerCase().includes("master")) || agents[0];

  return (
    <div className="mx-auto max-w-5xl rounded-2xl border-2 border-[var(--border-strong)] bg-[linear-gradient(180deg,rgba(26,22,18,0.98),rgba(18,22,24,0.98))] p-6 sm:p-10 text-[var(--text-primary)] shadow-2xl space-y-8 font-serif">
      {/* 1. BROADSHEET MASTHEAD */}
      <header className="border-b-4 border-double border-[var(--border-strong)] pb-4 text-center space-y-2">
        <div className="flex items-center justify-between text-[10px] font-mono uppercase tracking-widest text-[var(--text-muted)] border-b border-[var(--border-subtle)] pb-1.5">
          <span>Vol. IV • Jianghu Regional Annal</span>
          <span className="hidden sm:inline">The Living Realm Record • Edition No. 108</span>
          <span>Price: Two Copper Coins</span>
        </div>

        <h1 className="font-serif text-3xl font-extrabold tracking-tight uppercase sm:text-5xl lg:text-6xl text-[var(--gold)]">
          The Jianghu Chronicle
        </h1>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-1.5 text-[11px] font-mono text-[var(--text-secondary)]">
          <div className="flex items-center gap-1.5">
            <Calendar className="h-3.5 w-3.5 text-[var(--gold)]" />
            <span>{formatDate(chronicle?.generated_at)}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <Mountain className="h-3.5 w-3.5 text-[var(--jade)]" />
            <span>Realm Domain: {sect?.name || "The Unnamed Sect"}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <Compass className="h-3.5 w-3.5 text-[var(--gold)]" />
            <span>Omen: Auspicious Winds from Mount Hua</span>
          </div>
        </div>
      </header>

      {/* 2. MAIN BROADSHEET 3-COLUMN GRID */}
      <div className="grid gap-8 lg:grid-cols-[1fr_280px]">
        {/* Left / Center: Lead Headline & Multi-Column Story */}
        <div className="space-y-6">
          {/* Main Headline */}
          <div className="border-b border-[var(--border-subtle)] pb-4">
            <span className="font-mono text-[10px] font-bold uppercase tracking-widest text-[var(--cinnabar)]">
              ★ Exclusive Dispatch From The Grand Realm ★
            </span>
            <h2 className="mt-1 font-serif text-2xl font-bold leading-tight sm:text-3xl lg:text-4xl text-[var(--text-primary)]">
              {chronicle ? "What the Day Gathered in the Living Mountains" : "Waiting Upon the Chronicler's Ink"}
            </h2>
            <p className="mt-1 text-xs font-mono text-[var(--text-muted)]">
              Recorded by the Grand Scribe • Confirmed by Canonical Event Sourcing
            </p>
          </div>

          {/* Lead Paragraph with Authentic Drop Cap */}
          {leadParagraph && (
            <div
              className={`leading-relaxed text-[var(--text-primary)] ${
                fontSize === "large" ? "text-base sm:text-lg" : "text-sm sm:text-base"
              }`}
            >
              <div className="relative">
                <span className="float-left mr-3 font-serif text-4xl sm:text-5xl font-extrabold text-[var(--gold)] leading-none pt-1">
                  {dropCapLetter}
                </span>
                <InteractiveNarrative
                  text={leadRest}
                  agents={agents}
                  sectName={sect?.name}
                  className="font-serif leading-relaxed"
                />
              </div>
            </div>
          )}

          {/* Remaining Paragraphs in 2-Column Broadsheet Style */}
          {remainingParagraphs.length > 0 && (
            <div
              className={`columns-1 sm:columns-2 gap-6 space-y-4 text-[var(--text-secondary)] border-t border-[var(--border-subtle)] pt-4 leading-relaxed ${
                fontSize === "large" ? "text-sm sm:text-base" : "text-xs sm:text-sm"
              }`}
            >
              {remainingParagraphs.map((para, idx) => (
                <div key={idx} className="break-inside-avoid">
                  <InteractiveNarrative
                    text={para}
                    agents={agents}
                    sectName={sect?.name}
                    className="font-serif leading-relaxed"
                  />
                </div>
              ))}
            </div>
          )}

          {/* Chronicle Provenance Seal */}
          <div className="flex items-center justify-between rounded-xl border border-[rgba(217,160,91,0.2)] bg-[rgba(217,160,91,0.05)] p-4 text-xs font-mono">
            <div className="flex items-center gap-2 text-[var(--gold)]">
              <Sparkles className="h-4 w-4" />
              <span>Causal Fact Pipeline Verified</span>
            </div>
            <Link
              href={"/story-chains" as never}
              className="text-[var(--jade)] hover:underline font-semibold"
            >
              Inspect Story Threads →
            </Link>
          </div>
        </div>

        {/* Right Sidebar Column: Provincial Dispatches & Martial Ledger */}
        <aside className="space-y-6 border-l border-[var(--border-subtle)] lg:pl-6">
          {/* Box 1: Sect Martial Ledger */}
          <div className="rounded-xl border border-[var(--border-strong)] bg-[var(--surface-raised)] p-4 space-y-3">
            <div className="flex items-center gap-2 border-b border-[var(--border-subtle)] pb-2">
              <Crown className="h-4 w-4 text-[var(--gold)]" />
              <h3 className="font-serif text-xs font-bold uppercase tracking-wider text-[var(--gold)]">
                The Martial Ledger
              </h3>
            </div>

            <div className="space-y-2 text-xs font-mono">
              <div className="flex justify-between">
                <span className="text-[var(--text-muted)]">Sect Master:</span>
                <span className="font-semibold text-[var(--text-primary)]">{masterAgent?.name || "Founding Master"}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--text-muted)]">Roster Strength:</span>
                <span className="font-semibold text-[var(--jade)]">{activeDisciplesCount} Disciples</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--text-muted)]">Momentum:</span>
                <span className="font-semibold text-[var(--gold)]">
                  {sect?.momentum_current || 0} / {sect?.momentum_cap || 100}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--text-muted)]">Tradition Tier:</span>
                <span className="font-semibold capitalize text-[var(--text-primary)]">{sect?.tier || "Mortal"}</span>
              </div>
            </div>
          </div>

          {/* Box 2: Provincial Rumors & Dispatches */}
          <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 space-y-3">
            <div className="flex items-center gap-2 border-b border-[var(--border-subtle)] pb-2">
              <Swords className="h-4 w-4 text-[var(--cinnabar)]" />
              <h3 className="font-serif text-xs font-bold uppercase tracking-wider text-[var(--text-primary)]">
                Frontier Murmurs
              </h3>
            </div>

            <div className="space-y-3 text-xs">
              {recentEvents.length > 0 ? (
                recentEvents.map((ev) => (
                  <div key={ev.id} className="border-b border-[rgba(255,255,255,0.04)] pb-2 last:border-0 last:pb-0">
                    <p className="font-semibold text-[var(--gold)] capitalize font-mono text-[11px]">
                      {ev.event_type.replaceAll("_", " ")}
                    </p>
                    <p className="text-[11px] text-[var(--text-secondary)] mt-0.5 leading-snug">
                      Severity {ev.severity} • {new Date(ev.occurred_at).toLocaleDateString()}
                    </p>
                  </div>
                ))
              ) : (
                <p className="text-xs text-[var(--text-muted)] italic">
                  No skirmishes or omens reported in the frontier today.
                </p>
              )}
            </div>
          </div>

          {/* Box 3: Classified Notices */}
          <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-3 text-[11px] text-[var(--text-muted)] space-y-2">
            <span className="font-mono font-bold uppercase text-[var(--gold)] block">
              Notice of the Grand Hall
            </span>
            <p className="italic leading-relaxed">
              &ldquo;Disciples seeking spiritual breakthrough must present ten Spirit Jade stones before the Northern Pavilion by sunset.&rdquo;
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}

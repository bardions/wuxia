"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  BookOpen,
  ChevronLeft,
  ChevronRight,
  History,
  LayoutTemplate,
  Mountain,
  Newspaper,
  RefreshCw,
  Scroll,
  Share2,
  Sparkles,
  Type,
  Users,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { InteractiveNarrative } from "@/components/chronicles/interactive-narrative";
import { DailyAnnals } from "@/components/chronicles/daily-annals";
import { ChronicleNewspaperLayout } from "@/components/chronicles/newspaper-layout";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { estimateReadingTime } from "@/lib/reading-time";
import { useAgents, useChronicles, useEvents, usePlayer } from "@/lib/hooks";
import { useOnlineStatus } from "@/lib/use-online-status";

const formatDate = (value: string) =>
  new Intl.DateTimeFormat("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

export default function ChroniclesPage() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const chronicles = useChronicles(sect?.id);
  const events = useEvents(sect?.id);
  const agents = useAgents(sect?.id);
  const isOnline = useOnlineStatus();

  const [fontSize, setFontSize] = useState<"normal" | "large">("normal");
  const [layoutMode, setLayoutMode] = useState<"scroll" | "newspaper">("scroll");

  const chronicle = chronicles.data?.[0];
  const discovery = events.data?.find((event) => event.event_type === "discovery");
  const immediateEvent = chronicle
    ? events.data?.find((event) => event.id === chronicle.event_id)
    : events.data?.[0];
  const immediateConsequence = typeof immediateEvent?.context?.consequence === "string"
    ? immediateEvent.context.consequence.trim()
    : typeof immediateEvent?.context?.what_changed === "string"
      ? immediateEvent.context.what_changed.trim()
      : "";

  return (
    <AppShell
      headerTitle="The Daily Chronicle"
      headerSubtitle={sect?.name || "Chronicle of the Sect"}
      action={
        <div className="flex items-center gap-2">
          {/* Layout Switcher: Classical Scroll vs Regional Annal Newspaper */}
          <div className="flex items-center rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-0.5">
            <button
              type="button"
              onClick={() => setLayoutMode("scroll")}
              className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-semibold transition-all ${
                layoutMode === "scroll"
                  ? "bg-[rgba(118,170,152,0.15)] text-[var(--jade)] shadow-sm"
                  : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              }`}
              title="Classical Scroll View"
            >
              <Scroll className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Scroll</span>
            </button>
            <button
              type="button"
              onClick={() => setLayoutMode("newspaper")}
              className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-semibold transition-all ${
                layoutMode === "newspaper"
                  ? "bg-[rgba(217,160,91,0.15)] text-[var(--gold)] shadow-sm"
                  : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              }`}
              title="Regional Annal Newspaper View"
            >
              <Newspaper className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Newspaper</span>
            </button>
          </div>

          <button
            type="button"
            onClick={() => setFontSize(fontSize === "normal" ? "large" : "normal")}
            className="grid h-8 w-8 place-items-center rounded-lg border border-[var(--border-subtle)] text-[var(--text-secondary)] transition-colors hover:bg-[var(--surface-selected)] hover:text-[var(--text-primary)]"
            title="Toggle font size"
            aria-label="Toggle font size"
          >
            <Type className="h-4 w-4" />
          </button>
        </div>
      }
    >
      {events.isPending && !events.data && <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading source events…" : "Source events are not available offline."} />}
      {events.isError && <AsyncStateNotice kind={events.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={events.data !== undefined ? "Source-event refresh failed; cached results are unchanged." : isOnline ? "Source events could not be loaded." : "Source events are not available offline."} onRetry={isOnline ? () => void events.refetch() : undefined} retryLabel="Retry events" />}
      {layoutMode === "newspaper" ? (
        <ChronicleNewspaperLayout
          chronicle={chronicle}
          events={events.data || []}
          eventsHasData={events.data !== undefined}
          eventsPending={events.isPending}
          eventsError={events.isError}
          agents={agents.data || []}
          sect={sect}
          fontSize={fontSize}
          isOnline={isOnline}
          onRetryChronicle={() => void chronicles.refetch()}
          chronicleState={chronicle
            ? chronicles.isError ? "stale" : "ready"
            : chronicles.isError ? "error" : chronicles.isPending ? "loading" : "empty"}
        />
      ) : (
        <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_300px]">
          {/* Main Chronicle Article */}
          <article className="min-w-0">
            <header className="mb-8">
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-[rgba(210,170,98,0.4)] bg-[rgba(210,170,98,0.08)] px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-widest text-[var(--gold)]">
                  <BookOpen className="h-3 w-3" /> Daily Account
                </span>
                <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2 py-0.5 text-[10px] font-mono text-[var(--gold)]">
                  {estimateReadingTime(chronicle?.narrative)}
                </span>
              </div>
              <h1 className="mt-3 font-serif text-3xl font-bold leading-tight sm:text-4xl lg:text-5xl">
                {chronicle ? "What the Day Gathered" : "A Question Worth Carrying"}
              </h1>
              <p className="mt-3 font-mono text-xs text-[var(--text-muted)]">
                {chronicle ? formatDate(chronicle.generated_at) : "The archive is gathering record"}
              </p>
            </header>

            {/* Narrative Prose */}
            <div
              className={`rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 sm:p-8 shadow-sm ${
                fontSize === "large" ? "text-base sm:text-lg leading-relaxed" : "text-sm sm:text-base leading-relaxed"
              }`}
            >
                {chronicles.isError && (
                  <div role="alert" className="mb-5 border-l-2 border-[var(--cinnabar)] pl-4 text-xs text-[var(--text-secondary)]">
                    <p>{chronicles.data !== undefined ? "Chronicle refresh failed; cached results are unchanged." : "Chronicle refresh failed."}</p>
                    <button type="button" onClick={() => void chronicles.refetch()} disabled={!isOnline} className="mt-2 inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)] disabled:opacity-50">
                      <RefreshCw className="h-4 w-4" /> Retry
                    </button>
                  </div>
                )}
              {immediateEvent && (
                <div className="mb-6 border-l-2 border-[var(--jade)] bg-[rgba(118,170,152,0.08)] p-4">
                  <p className="text-[10px] font-mono uppercase tracking-[0.16em] text-[var(--jade)]">A fresh turn in the story</p>
                  <p className="mt-2 font-serif text-base leading-7 text-[var(--text-primary)]">
                    {immediateConsequence || "A canonical event is recorded, but it has no concise consequence summary yet."}
                  </p>
                  <p className="mt-2 text-xs text-[var(--text-muted)]">The full chronicle will gather this event with the rest of today&apos;s account.</p>
                </div>
              )}
              {chronicles.isPending && !chronicles.data ? (
                <div role="status" className="space-y-3 py-8 text-center text-xs text-[var(--text-secondary)]">
                  <p className="font-serif text-base text-[var(--text-primary)]">Loading the canonical chronicle…</p>
                </div>
              ) : chronicles.isError && !chronicles.data ? (
                <div role="alert" className="space-y-3 py-8 text-center text-xs text-[var(--text-secondary)]">
                  <p className="font-serif text-base text-[var(--text-primary)]">The chronicle could not be loaded.</p>
                  <p>This read failure does not establish that no chronicle exists.</p>
                  <button type="button" onClick={() => void chronicles.refetch()} disabled={!isOnline} className="mx-auto inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)] disabled:opacity-50">
                    <RefreshCw className="h-4 w-4" /> Retry
                  </button>
                </div>
              ) : chronicle ? (
                <div className="chronicle-copy space-y-6 text-[var(--text-primary)]">
                  {chronicle.narrative.split(/\n+/).map((paragraph, index) => (
                    <InteractiveNarrative
                      key={index}
                      text={paragraph}
                      agents={agents.data || []}
                      sectName={sect?.name}
                      className="leading-relaxed font-serif"
                    />
                  ))}
                </div>
              ) : events.isPending && !events.data ? (
                null
              ) : events.isError && events.data === undefined ? (
                <p role="status" className="space-y-2 py-8 text-center text-xs text-[var(--text-secondary)]">Source event state is unavailable; no conclusion can be drawn about whether events exist.</p>
              ) : events.isError && events.data?.length === 0 ? (
                <p role="status" className="space-y-2 py-8 text-center text-xs text-[var(--text-secondary)]">The cached event result is empty; current event state could not be refreshed.</p>
              ) : (
                <div className="space-y-4 py-8 text-center text-xs text-[var(--text-secondary)]">
                  <Sparkles className="mx-auto h-6 w-6 text-[var(--gold)]" />
                  <p className="font-serif text-base text-[var(--text-primary)]">
                    {events.data?.length ? "The events are recorded; the chronicle prose is still being prepared." : events.data !== undefined ? "No canonical events have entered the chronicle yet." : "Source event state is unavailable."}
                  </p>
                  <p className="max-w-md mx-auto text-xs leading-relaxed text-[var(--text-muted)]">
                    {events.data?.length ? "The event record is authoritative. Narrative prose will appear when generation completes." : events.data !== undefined ? "The archive will begin when the first canonical event is recorded." : "No conclusion can be drawn from an unavailable event read."}
                  </p>
                </div>
              )}
            </div>

            {/* Footnote / Event Tag */}
            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-[var(--gold)]" />
                <span className="text-xs text-[var(--text-secondary)]">
                  Root: {chronicle?.event ? titleCase(chronicle.event.event_type) : "Daily Cycle"}
                </span>
              </div>
              <Link
                href={"/story-chains" as never}
                className="text-xs font-medium text-[var(--jade)] hover:underline"
              >
                Inspect Story Threads →
              </Link>
            </div>
          </article>

        {/* Sidebar Highlights */}
        <aside className="space-y-6">
          <DailyAnnals sectId={sect?.id} />
          {/* Character Highlights */}
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
              Who Carried the Day
            </h3>
            <p className="mt-1 text-xs text-[var(--text-muted)]">
              Disciples prominently involved in recent events.
            </p>

            <div className="mt-4 space-y-2.5">
              {agents.data && agents.data.length > 0 ? (
                agents.data.slice(0, 3).map((agent) => (
                  <Link
                    key={agent.id}
                    href={`/agents/${agent.id}` as never}
                    className="flex items-center justify-between rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 transition-colors hover:border-[var(--jade)]"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-[var(--surface-selected)] font-serif text-xs text-[var(--jade)]">
                        {agent.name.slice(0, 1)}
                      </div>
                      <p className="truncate text-xs font-medium text-[var(--text-primary)]">
                        {agent.name}
                      </p>
                    </div>
                    <ChevronRight className="h-3.5 w-3.5 text-[var(--text-muted)]" />
                  </Link>
                ))
              ) : (
                <p className="text-xs text-[var(--text-muted)]">No disciples recorded.</p>
              )}
            </div>
          </section>

          {/* Major Discovery */}
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[var(--gold)]" />
              <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
                Major Discoveries
              </h3>
            </div>
            {events.isError && !events.data?.length ? (
              <p className="mt-3 text-xs text-[var(--text-muted)]">Discovery data is unavailable because the event read failed.</p>
            ) : discovery ? (
              <div className="mt-3 text-xs leading-relaxed text-[var(--text-secondary)]">
                <p className="font-medium text-[var(--text-primary)]">
                  {(discovery.context?.summary as string) || "A new technique or truth surfaced."}
                </p>
                <time className="mt-1 block text-[10px] text-[var(--text-muted)]">
                  {formatDate(discovery.occurred_at)}
                </time>
              </div>
            ) : (
              <p className="mt-3 text-xs text-[var(--text-muted)]">
                No major revelation in this view yet.
              </p>
            )}
          </section>

          {/* Recent Source Events List */}
          <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <div className="flex items-center justify-between">
              <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">
                Source Events
              </h3>
              <span className="font-mono text-xs text-[var(--text-muted)]">
                {events.data?.length || 0}
              </span>
            </div>
            <div className="mt-3 space-y-2">
              {events.data && events.data.length > 0 ? (
                events.data.slice(0, 4).map((evt) => (
                  <div
                    key={evt.id}
                    className="flex items-center justify-between rounded-md border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-2.5 text-xs"
                  >
                    <span className="text-[var(--text-secondary)]">
                      {titleCase(evt.event_type)}
                    </span>
                    <span className="font-mono text-[10px] text-[var(--text-muted)]">
                      {new Date(evt.occurred_at).toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </span>
                  </div>
                ))
              ) : events.isPending && !events.data ? (
                <p role="status" className="text-xs text-[var(--text-muted)]">Loading source events…</p>
              ) : events.isError && !events.data?.length ? (
                <div role="alert" className="text-xs text-[var(--text-muted)]">
                  <p>Source events could not be loaded.</p>
                  <button type="button" onClick={() => void events.refetch()} disabled={!isOnline} className="mt-2 inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)] disabled:opacity-50">
                    <RefreshCw className="h-4 w-4" /> Retry events
                  </button>
                </div>
              ) : (
                <p className="text-xs text-[var(--text-muted)]">No source events yet.</p>
              )}
            </div>
          </section>
        </aside>
      </div>
      )}
    </AppShell>
  );
}

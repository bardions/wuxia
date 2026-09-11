"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { ChevronLeft, ChevronRight, CircleHelp, Compass, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useChronicles, useEvents, usePlayer, useRelationshipHistory } from "@/lib/hooks";

function titleCase(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

function chainPressure(severity: number, relationshipChanges: number): string {
  if (relationshipChanges >= 2 || severity >= 0.8) return "High";
  if (relationshipChanges >= 1 || severity >= 0.5) return "Medium";
  return "Low";
}

export function StoryChainsIndexScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const events = useEvents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);
  const chronicles = useChronicles(sect?.id);

  const chains = useMemo(() => {
    const relationshipItems = relationships.data || [];
    const chronicleItems = chronicles.data || [];

    return (events.data || [])
      .map((event) => {
        const changes = relationshipItems.filter(
          (entry) => entry.relationship_event_id === event.id
        );
        const chronicle = chronicleItems.find((item) => item.event_id === event.id);
        return {
          event,
          relationshipChanges: changes.length,
          pressure: chainPressure(event.severity, changes.length),
          chronicle,
        };
      })
      .sort(
        (a, b) =>
          new Date(b.event.occurred_at).getTime() - new Date(a.event.occurred_at).getTime()
      );
  }, [chronicles.data, events.data, relationships.data]);

  return (
    <AppShell headerTitle="Story Threads" headerSubtitle="Causal Event Chains">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Today
      </Link>

      <header className="mb-8">
        <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Unfinished Threads</p>
        <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Story Chains</h1>
        <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
          Follow how root events generate relationship friction, disciple memories, and what tomorrow may surface.
        </p>
      </header>

      {events.isLoading && (
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="h-36 animate-pulse rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)]" />
          <div className="h-36 animate-pulse rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)]" />
        </div>
      )}

      {!events.isLoading && !chains.length && (
        <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center">
          <CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" />
          <p className="mt-3 font-serif text-lg font-semibold">No active chains</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            New story threads will emerge as daily simulations record meaningful disciple interactions.
          </p>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {chains.map((chain) => (
          <Link
            key={chain.event.id}
            href={`/story-chains/${chain.event.id}`}
            className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-all hover:border-[var(--jade)] hover:bg-[var(--surface-raised)] active:scale-[0.99]"
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <p className="text-[10px] uppercase tracking-wider text-[var(--gold)]">
                  {titleCase(chain.event.event_type)}
                </p>
                <span
                  className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${
                    chain.pressure === "High"
                      ? "border-[rgba(207,106,93,0.38)] bg-[rgba(207,106,93,0.1)] text-[var(--cinnabar)]"
                      : chain.pressure === "Medium"
                        ? "border-[rgba(210,170,98,0.38)] bg-[rgba(210,170,98,0.1)] text-[var(--gold)]"
                        : "border-[var(--border-strong)] text-[var(--text-muted)]"
                  }`}
                >
                  {chain.pressure} pressure
                </span>
              </div>
              <h2 className="mt-2 font-serif text-lg font-semibold text-[var(--text-primary)]">
                {chain.chronicle ? "Chronicle Attached" : "Thread in Motion"}
              </h2>
              <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">
                {chain.relationshipChanges} relationship change
                {chain.relationshipChanges === 1 ? "" : "s"} linked to this root.
              </p>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
              <span className="font-mono text-[10px] text-[var(--text-muted)]">
                {formatDate(chain.event.occurred_at)}
              </span>
              <span className="inline-flex items-center gap-1 text-xs font-medium text-[var(--jade)]">
                Inspect thread <ChevronRight className="h-3.5 w-3.5" />
              </span>
            </div>
          </Link>
        ))}
      </div>
    </AppShell>
  );
}

export function StoryChainDetailScreen({ eventId }: { eventId: string }) {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const events = useEvents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);
  const chronicles = useChronicles(sect?.id);

  const event = (events.data || []).find((item) => item.id === eventId);
  const relationshipChanges = (relationships.data || []).filter(
    (entry) => entry.relationship_event_id === eventId
  );
  const chronicle = (chronicles.data || []).find((item) => item.event_id === eventId);

  if (!event) {
    return (
      <AppShell headerTitle="Story Thread" headerSubtitle="Thread Not Found">
        <div className="py-16 text-center">
          <CircleHelp className="mx-auto h-8 w-8 text-[var(--gold)]" />
          <h1 className="mt-4 font-serif text-2xl">Story chain not found</h1>
          <p className="mt-2 text-xs text-[var(--text-secondary)]">
            This event no longer exists in the current sect timeline.
          </p>
          <Link className="mt-4 inline-flex text-xs font-semibold text-[var(--jade)]" href="/story-chains">
            Return to Story Chains
          </Link>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell headerTitle={`Chain: ${titleCase(event.event_type)}`} headerSubtitle="Causal Thread Detail">
      <Link
        href="/story-chains"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Story Chains
      </Link>

      <div className="max-w-3xl space-y-6">
        <header className="mb-6">
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Causal Record</p>
          <h1 className="mt-1 font-serif text-3xl font-bold">{titleCase(event.event_type)}</h1>
          <p className="mt-1 font-mono text-xs text-[var(--text-muted)]">
            Occurred at {formatDate(event.occurred_at)}
          </p>
        </header>

        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
          <div className="flex items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
            <h2 className="font-serif text-base font-bold">Event Pressure</h2>
            <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-raised)] px-2.5 py-0.5 font-mono text-[11px] text-[var(--text-muted)]">
              Severity {event.severity.toFixed(2)}
            </span>
          </div>
          <p className="mt-3 text-xs leading-relaxed text-[var(--text-secondary)]">
            Relationship impact entries linked to this event: {relationshipChanges.length}
          </p>
        </section>

        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-[var(--gold)]" />
            <h2 className="font-serif text-base font-bold">Chronicle Excerpt</h2>
          </div>
          <p className="text-xs leading-relaxed text-[var(--text-secondary)] font-serif sm:text-sm">
            {chronicle?.narrative.split(/\n+/)[0] ||
              "No chronicle text has been generated for this event yet."}
          </p>
        </section>

        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
          <h2 className="font-serif text-base font-bold">Linked Relationship Changes</h2>
          <div className="mt-3 space-y-2.5">
            {relationshipChanges.length ? (
              relationshipChanges.map((entry) => (
                <article
                  key={entry.id}
                  className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3.5"
                >
                  <p className="text-xs font-medium text-[var(--text-primary)]">{entry.story_hook}</p>
                  <p className="mt-1 text-[11px] text-[var(--text-muted)]">
                    {entry.old_type} → {entry.new_type} ({entry.delta > 0 ? "+" : ""}
                    {entry.delta})
                  </p>
                </article>
              ))
            ) : (
              <p className="text-xs text-[var(--text-muted)]">
                No relationship state transitions are currently linked to this event.
              </p>
            )}
          </div>
        </section>

        <div className="flex flex-wrap gap-3 pt-2">
          <Link
            href={`/notifications?event=${encodeURIComponent(event.id)}`}
            className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-3.5 py-2 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] hover:text-[var(--text-primary)]"
          >
            Related Notification <ChevronRight className="h-3.5 w-3.5" />
          </Link>
          <Link
            href="/chronicles"
            className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-3.5 py-2 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] hover:text-[var(--text-primary)]"
          >
            Open Chronicle <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>
    </AppShell>
  );
}

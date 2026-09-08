"use client";

import { ChevronLeft, ChevronRight, CircleHelp, Sparkles } from "lucide-react";
import { useMemo } from "react";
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
      .sort((a, b) => new Date(b.event.occurred_at).getTime() - new Date(a.event.occurred_at).getTime());
  }, [chronicles.data, events.data, relationships.data]);

  return (
    <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12">
      <div className="mx-auto max-w-5xl">
        <a
          href="/"
          className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ChevronLeft className="h-4 w-4" /> Today
        </a>

        <header className="mb-8">
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Unfinished threads</p>
          <h1 className="mt-2 font-serif text-3xl">Story chains</h1>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
            Follow pressure from canonical events into relationships, memories, and what tomorrow may surface.
          </p>
        </header>

        {events.isLoading && (
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="h-36 animate-pulse rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)]" />
            <div className="h-36 animate-pulse rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)]" />
          </div>
        )}

        {!events.isLoading && !chains.length && (
          <div className="rounded-panel border border-dashed border-[var(--border-strong)] p-8 text-center">
            <CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" />
            <p className="mt-3 font-serif text-lg">No active chains</p>
            <p className="mt-2 text-sm text-[var(--text-secondary)]">
              New events will appear here once the simulation records a fresh pressure source.
            </p>
          </div>
        )}

        <div className="grid gap-3 sm:grid-cols-2">
          {chains.map((chain) => (
            <a
              key={chain.event.id}
              href={`/story-chains/${chain.event.id}`}
              className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-colors hover:border-[var(--jade)]"
            >
              <div className="flex items-center justify-between gap-2">
                <p className="text-xs uppercase tracking-[0.14em] text-[var(--gold)]">{titleCase(chain.event.event_type)}</p>
                <span
                  className={`rounded-full border px-2 py-1 text-[10px] ${
                    chain.pressure === "High"
                      ? "border-[rgba(207,106,93,0.38)] text-[var(--cinnabar)]"
                      : chain.pressure === "Medium"
                        ? "border-[rgba(210,170,98,0.38)] text-[var(--gold)]"
                        : "border-[var(--border-strong)] text-[var(--text-muted)]"
                  }`}
                >
                  {chain.pressure} pressure
                </span>
              </div>
              <p className="mt-2 font-serif text-xl">{chain.chronicle ? "Chronicle attached" : "Waiting for chronicle"}</p>
              <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                {chain.relationshipChanges} relationship change{chain.relationshipChanges === 1 ? "" : "s"} linked.
              </p>
              <p className="mt-3 text-xs text-[var(--text-muted)]">{formatDate(chain.event.occurred_at)}</p>
              <span className="mt-3 inline-flex items-center gap-1 text-xs text-[var(--jade)]">
                Open chain <ChevronRight className="h-3 w-3" />
              </span>
            </a>
          ))}
        </div>
      </div>
    </main>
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
      <main className="grid min-h-screen place-items-center bg-[var(--background)] p-5 text-center text-[var(--text-primary)] lg:ml-60">
        <div>
          <CircleHelp className="mx-auto h-8 w-8 text-[var(--gold)]" />
          <h1 className="mt-4 font-serif text-2xl">Story chain not found</h1>
          <p className="mt-2 text-sm text-[var(--text-secondary)]">
            This event no longer exists in the current sect timeline.
          </p>
          <a className="mt-4 inline-flex text-sm text-[var(--jade)]" href="/story-chains">
            Return to story chains
          </a>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12">
      <div className="mx-auto max-w-4xl">
        <a
          href="/story-chains"
          className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ChevronLeft className="h-4 w-4" /> Story chains
        </a>

        <header className="mb-8">
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Causal record</p>
          <h1 className="mt-2 font-serif text-3xl">{titleCase(event.event_type)}</h1>
          <p className="mt-2 text-sm text-[var(--text-muted)]">Source event at {formatDate(event.occurred_at)}</p>
        </header>

        <section className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-serif text-xl">Event pressure</h2>
            <span className="rounded-full border border-[var(--border-strong)] px-2 py-1 text-xs text-[var(--text-muted)]">
              Severity {event.severity.toFixed(2)}
            </span>
          </div>
          <p className="mt-2 text-sm text-[var(--text-secondary)]">
            Relationship impact entries linked to this event: {relationshipChanges.length}
          </p>
        </section>

        <section className="mt-6 rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-[var(--gold)]" />
            <h2 className="font-serif text-xl">Chronicle excerpt</h2>
          </div>
          <p className="text-sm leading-6 text-[var(--text-secondary)]">
            {chronicle?.narrative.split(/\n+/)[0] || "No chronicle text has been generated for this event yet."}
          </p>
        </section>

        <section className="mt-6 rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
          <h2 className="font-serif text-xl">Linked relationship changes</h2>
          <div className="mt-4 space-y-3">
            {relationshipChanges.length ? (
              relationshipChanges.map((entry) => (
                <article key={entry.id} className="rounded border border-[var(--border-subtle)] p-3">
                  <p className="text-sm text-[var(--text-primary)]">{entry.story_hook}</p>
                  <p className="mt-1 text-xs text-[var(--text-muted)]">
                    {entry.old_type} → {entry.new_type} ({entry.delta > 0 ? "+" : ""}
                    {entry.delta})
                  </p>
                </article>
              ))
            ) : (
              <p className="text-sm text-[var(--text-secondary)]">
                No relationship state transitions are currently linked to this event.
              </p>
            )}
          </div>
        </section>

        <div className="mt-6 flex flex-wrap gap-3">
          <a
            href={`/notifications?event=${encodeURIComponent(event.id)}`}
            className="inline-flex items-center gap-1 rounded border border-[var(--border-strong)] px-3 py-2 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)]"
          >
            Open related notification <ChevronRight className="h-3 w-3" />
          </a>
          <a
            href="/chronicles"
            className="inline-flex items-center gap-1 rounded border border-[var(--border-strong)] px-3 py-2 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)]"
          >
            Read chronicles <ChevronRight className="h-3 w-3" />
          </a>
        </div>
      </div>
    </main>
  );
}

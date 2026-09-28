"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { ChevronLeft, ChevronRight, CircleHelp, Compass, RefreshCw, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAgents, useChronicles, useEvents, usePlayer, useRelationshipHistory } from "@/lib/hooks";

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

      {events.isError && (
        <div role="alert" className="rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-5 text-sm text-[var(--text-secondary)]">
          <p>Story thread refresh failed{events.data ? "; showing the last available event list." : "."}</p>
          <button type="button" onClick={() => void events.refetch()} className="mt-3 inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">
            <RefreshCw className="h-4 w-4" /> Retry
          </button>
        </div>
      )}

      {!events.isLoading && !events.isError && !chains.length && (
        <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center">
          <CircleHelp className="mx-auto h-6 w-6 text-[var(--gold)]" />
          <p className="mt-3 font-serif text-lg font-semibold">No active chains</p>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            New story threads emerge as meaningful disciple interactions leave their mark on the sect.
          </p>
        </div>
      )}

      {events.isError && (
        <div role="alert" className="rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-5 text-sm text-[var(--text-secondary)]">
          <p>Story threads could not be loaded. No conclusion can be drawn from this read failure.</p>
          <button type="button" onClick={() => void events.refetch()} className="mt-3 inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">
            <RefreshCw className="h-4 w-4" /> Retry
          </button>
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
  const agents = useAgents(sect?.id);

  const event = (events.data || []).find((item) => item.id === eventId);
  const relationshipChanges = (relationships.data || []).filter(
    (entry) => entry.relationship_event_id === eventId
  );
  const chronicle = (chronicles.data || []).find((item) => item.event_id === eventId);
  const allAgents = agents.data || [];

  if (!event && events.isPending) {
    return (
      <AppShell headerTitle="Story Thread" headerSubtitle="Loading Record">
        <p role="status" className="py-16 text-center text-sm text-[var(--text-secondary)]">
          Loading canonical event record…
        </p>
      </AppShell>
    );
  }

  if (!event && events.isError) {
    return (
      <AppShell headerTitle="Story Thread" headerSubtitle="Record Unavailable">
        <div role="alert" className="py-16 text-center">
          <CircleHelp className="mx-auto h-8 w-8 text-[var(--gold)]" />
          <h1 className="mt-4 font-serif text-2xl">Event record unavailable</h1>
          <p className="mt-2 text-xs text-[var(--text-secondary)]">
            The event could not be read. This does not mean it is absent from the sect timeline.
          </p>
          <button type="button" onClick={() => void events.refetch()} className="mt-5 inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]">
            <RefreshCw className="h-4 w-4" /> Retry
          </button>
        </div>
      </AppShell>
    );
  }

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

  const rawMemories = Array.isArray(event.context?.memories) ? (event.context?.memories as Record<string, unknown>[]) : [];
  const participants = event.participants || [];
  const scene = typeof event.context?.scene === "string" ? event.context.scene : undefined;
  const tension = typeof event.context?.tension === "string" ? event.context.tension : undefined;
  const consequence = typeof event.context?.consequence === "string" ? event.context.consequence : undefined;
  const nextQuestion = typeof event.context?.next_question === "string" ? event.context.next_question : undefined;

  const memoryTraces = rawMemories.flatMap((memory) => {
        const description =
          typeof memory.description === "string" && memory.description.trim()
            ? memory.description
            : typeof memory.summary === "string" && memory.summary.trim()
              ? memory.summary
              : undefined;
        if (!description) return [];
        const ag = allAgents.find((a) => a.id === memory.agent_id);
        return {
          agentId: typeof memory.agent_id === "string" ? memory.agent_id : "",
          agentName: ag?.name || (typeof memory.agent_name === "string" ? memory.agent_name : "Disciple"),
          memoryType: typeof memory.memory_type === "string" ? memory.memory_type : "Recorded Memory",
          description,
          importance: typeof memory.importance === "number" ? memory.importance : 0.7,
        };
      });

  const chronicleParagraphs = chronicle?.narrative
    ? chronicle.narrative.split(/\n\n+/).filter((p) => p.trim().length > 0)
    : [];

  return (
    <AppShell headerTitle={`Chain: ${titleCase(event.event_type)}`} headerSubtitle="Causal Thread Detail">
      <Link
        href="/story-chains"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Story Chains
      </Link>

      <div className="max-w-3xl space-y-6">
        {events.isError && event && (
          <div role="alert" className="rounded-lg border border-[var(--cinnabar)] p-3 text-xs text-[var(--text-secondary)]">
            Event refresh failed. The event details shown below are the last available record.
            <button type="button" onClick={() => void events.refetch()} className="ml-2 inline-flex min-h-10 items-center gap-1 font-semibold text-[var(--jade)]">
              <RefreshCw className="h-3.5 w-3.5" /> Retry
            </button>
          </div>
        )}
        <header className="mb-6">
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Causal Record</p>
          <h1 className="mt-1 font-serif text-3xl font-bold">{titleCase(event.event_type)}</h1>
          <p className="mt-1 font-mono text-xs text-[var(--text-muted)]">
            Occurred at {formatDate(event.occurred_at)}
          </p>
        </header>

        {/* Scene & Pressure Context */}
        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-3">
          <div className="flex items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
            <h2 className="font-serif text-base font-bold">Event Pressure &amp; Situation</h2>
            <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-raised)] px-2.5 py-0.5 font-mono text-[11px] text-[var(--text-muted)]">
              Severity {event.severity.toFixed(2)}
            </span>
          </div>
          {scene && (
            <p className="font-serif text-sm leading-relaxed text-[var(--text-primary)]">
              {scene}
            </p>
          )}
          {tension && (
            <p className="border-l-2 border-[var(--gold)] pl-3 text-xs italic text-[var(--gold)] leading-relaxed">
              {tension}
            </p>
          )}
          {consequence && (
            <div className="rounded-lg bg-[var(--surface-raised)] p-3 text-xs leading-relaxed text-[var(--text-secondary)]">
              <span className="font-semibold text-[var(--text-primary)] block mb-0.5">Consequence:</span>
              {consequence}
            </div>
          )}
          {nextQuestion && (
            <p className="font-serif text-xs italic text-[var(--jade)]">
              Unfolding Question: {nextQuestion}
            </p>
          )}
        </section>

        {/* Chronicle Excerpt Snapshots */}
        <section className="rounded-xl border border-[rgba(217,160,91,0.25)] bg-[linear-gradient(145deg,rgba(26,22,18,0.95),rgba(18,22,24,0.95))] p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between gap-2 border-b border-[var(--border-subtle)] pb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[var(--gold)]" />
              <h2 className="font-serif text-base font-bold text-[var(--text-primary)]">
                Chronicle Excerpt Snapshot
              </h2>
            </div>
            {chronicle && (
              <span className="text-[10px] font-mono text-[var(--text-muted)]">
                Recorded {formatDate(chronicle.generated_at)}
              </span>
            )}
          </div>

          {chronicles.isError && (
            <div role="alert" className="mb-3 text-xs text-[var(--text-secondary)]">
              Chronicle refresh failed{chronicles.data ? "; showing the last available projection." : "."}
              <button type="button" onClick={() => void chronicles.refetch()} className="ml-2 inline-flex min-h-10 items-center gap-1 font-semibold text-[var(--jade)]">
                <RefreshCw className="h-3.5 w-3.5" /> Retry
              </button>
            </div>
          )}
          {chronicles.isPending && !chronicles.data ? (
            <p role="status" className="text-xs text-[var(--text-secondary)]">Loading chronicle excerpt…</p>
          ) : chronicles.isError && !chronicle?.narrative ? (
            <p className="text-xs text-[var(--text-secondary)]">The chronicle excerpt could not be loaded.</p>
          ) : chronicleParagraphs.length > 0 ? (
            <div className="space-y-3 font-serif text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
              {chronicleParagraphs.map((para, idx) => (
                <p key={idx} className="italic text-[var(--text-primary)] leading-6">
                  &ldquo;{para}&rdquo;
                </p>
              ))}
            </div>
          ) : (
            <p className="text-xs leading-relaxed text-[var(--text-secondary)] font-serif italic">
              {chronicle?.narrative || "No chronicle text has been generated for this event yet."}
            </p>
          )}
        </section>

        {/* Disciple Memory Traces */}
        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-3">
          <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
            <h2 className="font-serif text-base font-bold text-[var(--text-primary)]">
              Disciple Memories &amp; Impressions
            </h2>
            <span className="text-[11px] font-mono text-[var(--text-muted)]">
              {memoryTraces.length} recorded
            </span>
          </div>

          {memoryTraces.length > 0 ? (
            <div className="grid gap-3 sm:grid-cols-2">
              {memoryTraces.map((m, idx) => (
                <article
                  key={idx}
                  className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3.5 space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    {m.agentId ? (
                      <Link
                        href={`/agents/${m.agentId}`}
                        className="font-serif text-xs font-bold text-[var(--text-primary)] hover:text-[var(--jade)] hover:underline"
                      >
                        {m.agentName}
                      </Link>
                    ) : (
                      <span className="font-serif text-xs font-bold text-[var(--text-primary)]">
                        {m.agentName}
                      </span>
                    )}
                    <span className="rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2 py-0.5 text-[9px] font-mono text-[var(--gold)]">
                      {m.memoryType}
                    </span>
                  </div>
                  <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                    {m.description}
                  </p>
                </article>
              ))}
            </div>
          ) : (
            <p className="text-xs text-[var(--text-muted)] italic">
              No disciples carry explicit memories from this moment yet.
            </p>
          )}
        </section>

        {/* Linked Relationship Changes */}
        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
          <h2 className="font-serif text-base font-bold">Linked Relationship Changes</h2>
          <div className="mt-3 space-y-2.5">
            {relationships.isError && (
              <div role="alert" className="mb-3 text-xs text-[var(--text-secondary)]">
                Relationship refresh failed{relationships.data ? "; showing the last available projection." : "."}
                <button type="button" onClick={() => void relationships.refetch()} className="ml-2 inline-flex min-h-10 items-center gap-1 font-semibold text-[var(--jade)]">
                  <RefreshCw className="h-3.5 w-3.5" /> Retry
                </button>
              </div>
            )}
            {relationships.isPending && !relationships.data ? (
              <p role="status" className="text-xs text-[var(--text-secondary)]">Loading relationship transitions…</p>
              ) : relationships.isError && relationshipChanges.length === 0 ? (
                <p className="text-xs text-[var(--text-secondary)]">Relationship transitions could not be loaded.</p>
            ) : relationshipChanges.length ? (
              relationshipChanges.map((entry) => {
                const source = allAgents.find((a) => a.id === entry.source_agent_id);
                const target = allAgents.find((a) => a.id === entry.target_agent_id);
                return (
                  <article
                    key={entry.id}
                    className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3.5"
                  >
                    <div className="flex items-center justify-between text-xs font-medium text-[var(--text-primary)] mb-1">
                      <div className="flex items-center gap-1.5">
                        <Link href={`/agents/${entry.source_agent_id}`} className="hover:text-[var(--jade)] hover:underline">
                          {source?.name || "Cultivator"}
                        </Link>
                        <span className="text-[var(--text-muted)]">&amp;</span>
                        <Link href={`/agents/${entry.target_agent_id}`} className="hover:text-[var(--jade)] hover:underline">
                          {target?.name || "Cultivator"}
                        </Link>
                      </div>
                      <span className="text-[11px] font-mono text-[var(--jade)]">
                        {entry.old_type} → {entry.new_type} ({entry.delta > 0 ? "+" : ""}{entry.delta})
                      </span>
                    </div>
                    <p className="text-xs italic text-[var(--text-secondary)] font-serif">&ldquo;{entry.story_hook}&rdquo;</p>
                  </article>
                );
              })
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
            className="inline-flex min-h-11 items-center gap-1.5 rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-3.5 py-2 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] hover:text-[var(--text-primary)]"
          >
            Related Notification <ChevronRight className="h-3.5 w-3.5" />
          </Link>
          <Link
            href="/chronicles"
            className="inline-flex min-h-11 items-center gap-1.5 rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-3.5 py-2 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] hover:text-[var(--text-primary)]"
          >
            Open Chronicle <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>
    </AppShell>
  );
}

import React from "react";
import Link from "next/link";
import { ChevronRight, History } from "lucide-react";
import { ChronicleSection } from "@/components/chronicles/chronicle-section";
import { getArchiveEventCategory, getArchiveEventMeaning } from "@/components/archive/archive-view-model";
import { compareEventChronology, formatSimulationDate } from "@/lib/event-chronology";
import type { Event } from "@/lib/types";

export function ArchiveMilestoneTimeline({ events, agents }: { events: Event[]; agents: { id: string; name: string }[] }) {
  const orderedEvents = [...events].sort((left, right) => compareEventChronology(right, left));

  return (
    <ChronicleSection
      eyebrow="What the sect remembers"
      title="The Living Timeline"
      action={<span className="text-[11px] font-mono text-[var(--text-muted)]">{orderedEvents.length} recorded turning points</span>}
    >
      {orderedEvents.length > 0 ? (
        <div className="relative ml-2 border-l border-[var(--border-strong)] pl-6 sm:pl-8">
          <div className="space-y-7">
            {orderedEvents.map((event) => {
              const participants = (event.participants || [])
                .map((participant) => agents.find((agent) => agent.id === participant.agent_id))
                .filter((agent): agent is { id: string; name: string } => Boolean(agent));
              return (
                <article key={event.id} className="relative" data-testid="annals-turning-point">
                  <span className="absolute -left-[2rem] top-0 grid h-6 w-6 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)]">
                    <History className="h-3 w-3" />
                  </span>
                  <div className="flex flex-wrap items-center gap-2 text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)]">
                    <time dateTime={event.simulation_date || undefined}>{formatSimulationDate(event.simulation_date)}</time>
                    <span className="text-[var(--gold)]">{getArchiveEventCategory(event)}</span>
                  </div>
                  <h3 className="mt-1 font-serif text-lg font-bold text-[var(--text-primary)]">
                    {typeof event.context?.headline === "string" ? event.context.headline : getArchiveEventCategory(event)}
                  </h3>
                  <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-secondary)]">{getArchiveEventMeaning(event)}</p>
                  {participants.length > 0 && (
                    <p className="mt-2 flex flex-wrap items-center gap-x-2 text-xs text-[var(--jade)]">
                      <span>People:</span>
                      {participants.map((agent, index) => (
                        <React.Fragment key={agent.id}>
                          {index > 0 && <span aria-hidden="true">·</span>}
                          <Link href={`/agents/${agent.id}`} className="font-semibold hover:underline">{agent.name}</Link>
                        </React.Fragment>
                      ))}
                    </p>
                  )}
                  <Link href={`/story-chains/${event.id}`} className="mt-2 inline-flex min-h-9 items-center gap-1 text-xs font-semibold text-[var(--gold)] hover:underline">
                    <span>Read source thread</span>
                    <ChevronRight className="h-3 w-3" />
                  </Link>
                </article>
              );
            })}
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-sm text-[var(--text-muted)]">
          No canonical turning points have entered the sect&apos;s record yet. This timeline will begin when a recorded event changes its course.
        </div>
      )}
    </ChronicleSection>
  );
}
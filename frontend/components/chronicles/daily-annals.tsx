"use client";

import React from "react";
import Link from "next/link";
import { BookOpen } from "lucide-react";
import { useDailyChronicles } from "@/lib/hooks";
import { EventSourceLink } from "@/components/events/consequence-timeline";

const formatDay = (value: string) =>
  new Intl.DateTimeFormat("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" }).format(
    new Date(`${value}T00:00:00Z`),
  );

export function DailyAnnals({ sectId, limit = 3 }: { sectId?: string; limit?: number }) {
  const query = useDailyChronicles(sectId);
  const days = (query.data || []).slice(0, limit);

  return (
    <section
      aria-labelledby="daily-annals-heading"
      className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5"
    >
      <h3 id="daily-annals-heading" className="flex items-center gap-2 font-serif text-base font-bold text-[var(--text-primary)]">
        <BookOpen className="h-4 w-4 text-[var(--gold)]" /> From the Annals
      </h3>
      {query.isPending && sectId ? (
        <p role="status" className="mt-2 text-xs text-[var(--text-secondary)]">Reading the annals…</p>
      ) : query.isError ? (
        <p role="alert" className="mt-2 text-xs text-[var(--text-secondary)]">
          The annals could not be read. No conclusion can be drawn from this failure.
        </p>
      ) : days.length === 0 ? (
        <p className="mt-2 text-xs italic text-[var(--text-secondary)]">No day has been written into the annals yet.</p>
      ) : (
        <div className="mt-3 space-y-5">
          {days.map((day) => (
            <article key={day.id} data-testid="daily-annal" className="space-y-2">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-[var(--text-muted)]">
                {formatDay(day.simulation_date)}
              </p>
              <p className="font-serif text-sm leading-6 text-[var(--text-primary)]">{day.narrative}</p>
              {day.used_fallback && (
                <p className="text-[11px] italic text-[var(--text-muted)]">Set down from the record alone.</p>
              )}
              {day.journals.length > 0 && (
                <details className="text-xs text-[var(--text-secondary)]">
                  <summary className="cursor-pointer font-semibold text-[var(--jade)]">
                    What people wrote down ({day.journals.length})
                  </summary>
                  <ul className="mt-2 space-y-2">
                    {day.journals.map((entry) => (
                      <li key={`${day.id}-${entry.agent_id}`}>
                        <Link href={`/agents/${entry.agent_id}`} className="font-semibold text-[var(--jade)]">{entry.agent_name}:</Link> {entry.text}
                        <div><EventSourceLink eventId={entry.linked_event_id}>Account source</EventSourceLink></div>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

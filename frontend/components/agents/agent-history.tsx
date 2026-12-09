import Link from "next/link";
import { ChevronRight, Compass, History, Sparkles, Swords, Users } from "lucide-react";
import { RelationshipReason } from "@/components/events/consequence-timeline";
import { StoryStatus } from "@/components/chronicles/story-status";
import { deriveRelationshipMeaning } from "@/lib/agent-identity";
import { compareEventChronology, formatSimulationDate } from "@/lib/event-chronology";
import type { Agent, Event, RelationshipHistoryEntry } from "@/lib/types";

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function SectionHeading({ eyebrow, title, icon: Icon }: { eyebrow: string; title: string; icon: typeof History }) {
  return (
    <div className="mb-4 flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
      <div>
        <p className="text-[10px] font-mono uppercase tracking-widest text-[var(--gold)]">{eyebrow}</p>
        <h2 className="mt-0.5 flex items-center gap-2 font-serif text-lg font-bold text-[var(--text-primary)]">
          <Icon className="h-4 w-4 text-[var(--gold)]" />
          <span>{title}</span>
        </h2>
      </div>
    </div>
  );
}

export function AgentEventTimeline({ events }: { events: Event[] }) {
  const orderedEvents = [...events].sort((left, right) => compareEventChronology(right, left));
  return (
    <section>
      <SectionHeading eyebrow="Recent Participant History" title="Event Record" icon={History} />
      <p className="mb-4 text-xs leading-5 text-[var(--text-muted)]">
        This is the recent sect event feed available here, not a complete lifetime history.
      </p>
      <div className="relative ml-3 space-y-6 border-l border-[var(--border-strong)] pl-7">
        {orderedEvents.length ? (
          orderedEvents.map((event) => (
            <article className="relative" key={event.id}>
              <span className="absolute -left-[2.1rem] top-0 grid h-7 w-7 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--gold)] shadow-sm">
                {event.event_type === "discovery" ? (
                  <Sparkles className="h-3.5 w-3.5" />
                ) : event.event_type.includes("expedition") ? (
                  <Compass className="h-3.5 w-3.5 text-[var(--cinnabar)]" />
                ) : (
                  <Swords className="h-3.5 w-3.5 text-[var(--jade)]" />
                )}
              </span>
              <div className="flex items-center justify-between gap-2">
                <p className="font-mono text-[10px] text-[var(--text-muted)]">{formatSimulationDate(event.simulation_date)}</p>
                <Link href={`/story-chains/${event.id}`} className="inline-flex min-h-11 items-center gap-1 text-[11px] font-semibold text-[var(--gold)] hover:underline">
                  <span>Read story chain</span>
                  <ChevronRight className="h-3 w-3" />
                </Link>
              </div>
              <h3 className="mt-0.5 text-sm font-bold text-[var(--text-primary)]">{titleCase(event.event_type)}</h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                {typeof event.context?.consequence === "string"
                  ? event.context.consequence
                  : typeof event.context?.story_hook === "string"
                    ? event.context.story_hook
                    : "No account of this deed has been written yet."}
              </p>
            </article>
          ))
        ) : (
          <p className="text-xs italic text-[var(--text-secondary)]">
            No event naming this person as a participant is available in this record.
          </p>
        )}
      </div>
    </section>
  );
}

export function AgentRelationships({
  agent,
  agents,
  relationships,
}: {
  agent: Agent;
  agents: Agent[];
  relationships: RelationshipHistoryEntry[];
}) {
  const related = relationships;

  return (
    <section className="space-y-3">
      <SectionHeading eyebrow="Between Cultivators" title="Social Bonds" icon={Users} />
      {related.length ? (
        <div className="space-y-3">
          {related.map((item) => {
            const otherId = item.source_agent_id === agent.id ? item.target_agent_id : item.source_agent_id;
            const other = agents.find((candidate) => candidate.id === otherId);
            const meaning = deriveRelationshipMeaning(item);
            return (
              <article className="space-y-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4" key={item.id}>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <Link href={`/agents/${other?.id || otherId}`} className="inline-flex min-h-11 items-center text-xs font-bold text-[var(--text-primary)] transition-colors hover:text-[var(--jade)]">
                      {other?.name || "Fellow Cultivator"}
                    </Link>
                    <div className="mt-1 flex flex-wrap items-center gap-2">
                      <StoryStatus label={meaning.directionLabel} tone={meaning.directionTone === "negative" ? "caution" : meaning.directionTone} />
                      <span className="text-[11px] text-[var(--text-secondary)]">{titleCase(item.old_type)} to {titleCase(item.new_type)}</span>
                    </div>
                  </div>
                  <Link href={`/story-chains/${item.relationship_event_id}`} className="inline-flex min-h-11 items-center gap-1 text-[10px] font-mono font-medium text-[var(--gold)] hover:underline" title="View cause in story thread">
                    <span>View cause</span>
                    <ChevronRight className="h-3 w-3" />
                  </Link>
                </div>
                <RelationshipReason change={item} />
                <p className="font-serif text-xs italic leading-relaxed text-[var(--text-secondary)]">&ldquo;{meaning.meaningText}&rdquo;</p>
                <div className="flex items-center justify-end border-t border-[var(--border-subtle)] pt-2 text-[10px] font-mono text-[var(--text-muted)]">
                  <span>{formatSimulationDate(item.simulation_date)}</span>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <p className="text-xs italic text-[var(--text-secondary)]">
          No relationship change involving this person is recorded here. This history does not establish whether a bond exists.
        </p>
      )}
    </section>
  );
}
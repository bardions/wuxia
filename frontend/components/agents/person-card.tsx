import Link from "next/link";
import { ChevronRight, Crown } from "lucide-react";
import { StoryStatus } from "@/components/chronicles/story-status";
import { deriveAgentVignette, deriveRelationshipMeaning } from "@/lib/agent-identity";
import { titleCase } from "@/components/dashboard/today-view-model";
import { EventSourceLink } from "@/components/events/consequence-timeline";
import { formatSimulationDate } from "@/lib/event-chronology";
import type { PersonCardModel } from "@/components/agents/people-view-model";

export function PersonCard({ model }: { model: PersonCardModel }) {
  const { agent, leader, roleLabel, latestEvent, latestRelationship, relatedAgentName } = model;
  const vignette = deriveAgentVignette(agent);
  const eventContext = latestEvent?.context || {};
  const recordedAccount =
    [eventContext.what_changed, eventContext.consequence, eventContext.scene].find(
      (value): value is string => typeof value === "string" && value.trim().length > 0,
    );
  const unresolvedHook = [eventContext.future_hook, eventContext.next_question, eventContext.story_hook].find(
    (value): value is string => typeof value === "string" && value.trim().length > 0,
  );
  const participantRole = latestEvent?.participants?.find((participant) => participant.agent_id === agent.id)?.role;
  const relationshipMeaning = latestRelationship
    ? deriveRelationshipMeaning(latestRelationship)
    : undefined;

  return (
    <article className={`${leader ? "ink-surface" : ""} group flex flex-col justify-between rounded-xl border p-5 transition-all ${
      leader
        ? "border-[rgba(217,160,91,0.4)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(28,24,18,0.9))] shadow-md hover:border-[var(--gold)] hover:bg-[var(--surface-raised)]"
        : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--jade)] hover:bg-[var(--surface-raised)]"
    }`}>
      <Link
        href={`/agents/${agent.id}`}
        className="block rounded-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--jade)]"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3">
            <div className={`grid h-12 w-12 shrink-0 place-items-center rounded-full border font-serif text-lg font-semibold ${
              leader
                ? "border-[var(--gold)] bg-[rgba(217,160,91,0.15)] text-[var(--gold)]"
                : "border-[rgba(118,170,152,0.2)] bg-[var(--surface-selected)] text-[var(--jade)]"
            }`}>
              {agent.name.slice(0, 1)}
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <p className="truncate font-serif text-lg font-semibold text-[var(--text-primary)] transition-colors group-hover:text-[var(--jade)]">
                  {agent.name}
                </p>
                {leader && (
                  <span className="inline-flex items-center gap-1 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2 py-0.5 text-[9px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
                    <Crown className="h-2.5 w-2.5" />
                    {roleLabel}
                  </span>
                )}
              </div>
              <p className="mt-0.5 text-xs text-[var(--text-muted)]">
                Realm: <span className="font-medium text-[var(--jade)]">{agent.cultivation_stage}</span>
              </p>
            </div>
          </div>
          <ChevronRight className="mt-1 h-4 w-4 shrink-0 text-[var(--text-muted)] transition-transform group-hover:translate-x-1 group-hover:text-[var(--jade)]" />
        </div>

        <div className="mt-5 space-y-1.5 border-t border-[var(--border-subtle)] pt-3 text-xs text-[var(--text-secondary)]">
          {latestEvent ? (
            <>
              <p className="font-mono text-[10px] uppercase tracking-wider text-[var(--gold)]">Latest returned participant record</p>
              <p className="font-medium text-[var(--text-primary)]">
                {titleCase(latestEvent.event_type)} · {formatSimulationDate(latestEvent.simulation_date)}
                {participantRole ? ` · ${titleCase(participantRole)}` : ""}
              </p>
              {recordedAccount ? (
                <p className="leading-relaxed text-[var(--text-secondary)]">{recordedAccount}</p>
              ) : (
                <p className="italic text-[var(--text-muted)]">No additional account is recorded for this event.</p>
              )}
            </>
          ) : (
            <>
              <p className="font-mono text-[10px] uppercase tracking-wider text-[var(--gold)]">Recorded person</p>
              <p className="italic text-[var(--text-muted)]">No participant-linked event is available in this record.</p>
              {vignette.summary && <p className="font-medium text-[var(--text-primary)]">{vignette.summary}</p>}
            </>
          )}
          {unresolvedHook && (
            <p className="border-l-2 border-[var(--gold)] pl-2 font-serif italic text-[var(--text-secondary)]">{unresolvedHook}</p>
          )}
          {vignette.openingLine && !latestEvent && (
            <p className="font-serif italic leading-relaxed text-[var(--text-muted)]">&ldquo;{vignette.openingLine}&rdquo;</p>
          )}
        </div>
      </Link>
      {latestRelationship && (
        <div className="mt-3 border-t border-[var(--border-subtle)] pt-3">
          <StoryStatus
            label={relationshipMeaning?.directionLabel || "Relationship recorded"}
            tone={relationshipMeaning?.directionTone === "negative" ? "caution" : relationshipMeaning?.directionTone || "neutral"}
          />
          <p className="mt-1 text-xs font-semibold text-[var(--text-primary)]">
            {relatedAgentName || "Another cultivator"}: {titleCase(latestRelationship.old_type)} to {titleCase(latestRelationship.new_type)}
          </p>
          <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">{latestRelationship.story_hook}</p>
        </div>
      )}
      {latestEvent?.id && <EventSourceLink eventId={latestEvent.id}>Open recent event</EventSourceLink>}
      {latestRelationship && latestRelationship.relationship_event_id !== latestEvent?.id && (
        <EventSourceLink eventId={latestRelationship.relationship_event_id}>Open relationship event</EventSourceLink>
      )}
    </article>
  );
}
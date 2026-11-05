"use client";

import Link from "next/link";
import { ArrowRight, ExternalLink } from "lucide-react";
import { formatSimulationDate } from "@/lib/event-chronology";
import type { Agent, EventConsequences, RelationshipHistoryEntry } from "@/lib/types";

const label = (value: string) => value.replaceAll("_", " ");

export function EventSourceLink({ eventId, children = "Source event" }: {
  eventId?: string | null; children?: React.ReactNode;
}) {
  return eventId ? (
    <Link href={`/story-chains/${encodeURIComponent(eventId)}`} className="inline-flex min-h-11 items-center gap-1 text-xs font-medium text-[var(--jade)] underline-offset-4 hover:underline">
      {children}<ExternalLink aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
    </Link>
  ) : <p className="text-xs text-[var(--text-muted)]">Source event unavailable.</p>;
}

export function RelationshipReason({ change }: { change: RelationshipHistoryEntry }) {
  return (
    <div className="space-y-1 text-xs leading-5 text-[var(--text-secondary)]">
      <p className="capitalize">Reason: {label(change.interaction_kind)}</p>
      <p>{change.story_hook}</p>
      <p className="flex flex-wrap items-center gap-1 font-mono">
        <span>{change.score_before}</span><ArrowRight aria-label="to" className="h-3 w-3" />
        <span>{change.score_after} ({change.delta > 0 ? "+" : ""}{change.delta})</span>
        <span className="font-sans">{label(change.old_type)} to {label(change.new_type)}</span>
      </p>
      <EventSourceLink eventId={change.relationship_event_id} />
    </div>
  );
}

export function ConsequenceTimeline({ record, agents }: { record: EventConsequences; agents: Agent[] }) {
  const { event } = record;
  const name = (id: string) => agents.find((agent) => agent.id === id)?.name || "Sect member";
  const sources = [event, ...record.linked_events];
  const discoveries = sources.filter((source) => source.context?.system === "sect_evolution" || source.event_type === "discovery");
  const decision = typeof event.context?.response_kind === "string" ? event.context.response_kind
    : typeof event.context?.action === "string" ? event.context.action : null;
  return (
    <section aria-labelledby="consequence-timeline-title" className="border-y border-[var(--border-subtle)] py-5">
      <h2 id="consequence-timeline-title" className="font-serif text-xl font-semibold">Cause and Effect Timeline</h2>
      <p className="mt-1 text-xs text-[var(--text-muted)]">Only materialized events and saved memories appear here; scheduled steps are not exposed in this view.</p>
      {record.truncated && <p role="status" className="mt-2 text-xs text-[var(--gold)]">Showing a bounded set of linked records. More history exists.</p>}
      <ol className="mt-4 space-y-6 border-l-2 border-[var(--border-strong)] pl-4">
        <li className="space-y-1">
          <h3 className="font-semibold text-sm">Recorded cause</h3>
          <p className="text-sm capitalize">{decision ? label(decision) : label(event.event_type)}</p>
          <time className="text-xs text-[var(--text-muted)]" dateTime={event.simulation_date || undefined}>{formatSimulationDate(event.simulation_date)}</time>
          {!decision && <p className="text-xs text-[var(--text-secondary)]">No player decision is attributed to this record.</p>}
          {event.participants?.length ? (
            <ul aria-label="Recorded participant roles" className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-[var(--text-secondary)]">
              {event.participants.map((participant) => (
                <li key={`${event.id}-${participant.agent_id}`}>
                  <Link href={`/agents/${participant.agent_id}`} className="text-[var(--jade)] hover:underline">{name(participant.agent_id)}</Link>
                  <span> · {label(participant.role)}</span>
                </li>
              ))}
            </ul>
          ) : <p className="text-xs text-[var(--text-muted)]">Participant roles are not recorded for this event.</p>}
          <EventSourceLink eventId={event.id}>Event record</EventSourceLink>
          {record.linked_events.filter((item) => item.context?.system !== "sect_evolution").map((source) => (
            <div key={source.id}><EventSourceLink eventId={source.id}>Linked {label(source.event_type)} record</EventSourceLink></div>
          ))}
        </li>
        <li className="space-y-3">
          <h3 className="font-semibold text-sm">Relationship changes</h3>
          {record.relationships.length ? record.relationships.map((change) => (
            <div key={change.id} className="space-y-1">
              <p className="text-sm"><Link href={`/agents/${change.source_agent_id}`} className="text-[var(--jade)]">{name(change.source_agent_id)}</Link> toward <Link href={`/agents/${change.target_agent_id}`} className="text-[var(--jade)]">{name(change.target_agent_id)}</Link></p>
              <RelationshipReason change={change} />
            </div>
          )) : <p className="text-xs text-[var(--text-secondary)]">No relationship change is recorded against these source events.</p>}
        </li>
        <li className="space-y-3">
          <h3 className="font-semibold text-sm">Memories created</h3>
          {record.memories.length ? record.memories.map((memory) => (
            <div key={memory.id} className="space-y-1">
              <Link href={`/agents/${memory.agent_id}`} className="text-sm text-[var(--jade)]">{name(memory.agent_id)}</Link>
              <p className="font-serif text-sm leading-6">{memory.summary}</p>
              <p className="text-xs text-[var(--text-muted)]">
                {label(memory.memory_type)} · {formatSimulationDate(sources.find((source) => source.id === (memory.source_event_id || memory.event_id))?.simulation_date)}
              </p>
              <EventSourceLink eventId={memory.source_event_id || memory.event_id} />
            </div>
          )) : <p className="text-xs text-[var(--text-secondary)]">No persisted memory is linked to these source events yet.</p>}
        </li>
        <li className="space-y-3">
          <h3 className="font-semibold text-sm">Identity and discoveries</h3>
          {discoveries.length ? discoveries.map((source) => (
            <div key={source.id}>
              <p className="text-sm capitalize">{source.context?.system === "sect_evolution" && typeof source.context?.discovery_type === "string" ? label(source.context.discovery_type) : "Recorded discovery"}</p>
              <EventSourceLink eventId={source.id}>Discovery record</EventSourceLink>
              <div><EventSourceLink eventId={typeof source.context?.source_event_id === "string" && sources.some((item) => item.id === source.context?.source_event_id) ? source.context.source_event_id : null}>Originating event</EventSourceLink></div>
            </div>
          )) : <p className="text-xs text-[var(--text-secondary)]">No identity change or discovery is explicitly linked in this record.</p>}
        </li>
        <li className="space-y-3">
          <h3 className="font-semibold text-sm">Chronicle and personal accounts</h3>
          {record.chronicles.map((entry) => (
            <div key={entry.id}>
              <p className="font-serif text-sm leading-6">{entry.narrative}</p>
              <EventSourceLink eventId={entry.event_id}>Chronicle source</EventSourceLink>
            </div>
          ))}
          {(record.daily_chronicles || []).map(({ chronicle, source_event_ids }) => (
            <div key={chronicle.id}>
              <p className="font-serif text-sm leading-6">{chronicle.narrative}</p>
              <p className="text-xs text-[var(--text-muted)]">Daily Chronicle · {formatSimulationDate(chronicle.simulation_date)}</p>
              {source_event_ids.length ? (
                <ul className="flex flex-wrap gap-x-3">
                  {source_event_ids.map((sourceEventId) => (
                    <li key={sourceEventId}><EventSourceLink eventId={sourceEventId}>Included event</EventSourceLink></li>
                  ))}
                </ul>
              ) : <p className="text-xs text-[var(--text-muted)]">Source events unavailable.</p>}
            </div>
          ))}
          {record.journals.map((entry, index) => (
            <div key={`${entry.agent_id}-${index}`}>
              <Link href={`/agents/${entry.agent_id}`} className="text-sm text-[var(--jade)]">{entry.agent_name}</Link>
              <p className="font-serif text-sm leading-6">{entry.text}</p>
              <EventSourceLink eventId={entry.linked_event_id}>Account source</EventSourceLink>
            </div>
          ))}
          {!record.chronicles.length && !record.daily_chronicles?.length && !record.journals.length && <p className="text-xs text-[var(--text-secondary)]">No Chronicle or personal account is linked to these events yet.</p>}
        </li>
      </ol>
    </section>
  );
}
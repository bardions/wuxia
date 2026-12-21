"use client";

import { useEffect, useState } from "react";
import { EventSourceLink } from "@/components/events/consequence-timeline";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { useAgentDevelopment } from "@/lib/hooks";
import { useOnlineStatus } from "@/lib/use-online-status";
import { RESEARCH_FOCUS_OPTIONS, type AgentDevelopment, type AgentWisdom } from "@/lib/types";
import { SESSION_DATA_RESET_EVENT } from "@/lib/purge-user-cache";
import { ApiClientError } from "@/lib/api-client";

const ATTRIBUTES: {
  key: keyof AgentDevelopment;
  name: string;
  activity: string;
  sourceLabel: string;
  effect: string;
}[] = [
  {
    key: "wisdom", name: "Wisdom",
    activity: "Only completed assigned research contributes. Gains diminish as Wisdom rises and stop at the cap; repeating eligible research may still contribute.",
    sourceLabel: "Assigned research completed",
    effect: "Eligible research schedules can use recorded pre-award Wisdom for a bounded duration reduction when the timing rule is enabled. Only a committed timing audit records the applied scheduling effect; it is not a universal speed bonus.",
  },
  {
    key: "discovery", name: "Discovery",
    activity: "Only qualifying committed artifact recovery with an explicitly recorded investigator contributes. Pending expeditions, attendance and generic discoveries do not qualify.",
    sourceLabel: "Qualifying artifact recovery recorded",
    effect: "A profiled expedition can record an investigator's bounded Discovery contribution. Its multiplier is not a probability, equipment bonus or universal combat power.",
  },
  {
    key: "exploration", name: "Exploration",
    activity: "Only first successful traversals of a recorded route contribute. Waiting or repeating a known route does not earn another first-traversal award.",
    sourceLabel: "First route traversal completed",
    effect: "When enabled, route traversal uses recorded Exploration inputs and a group duration rule. Only the committed route snapshot records the scheduled time saved; this does not change combat, skills or cultivation.",
  },
  {
    key: "perception", name: "Perception",
    activity: "Only qualifying committed detection by the recorded detector contributes. Misses and already-known facts do not earn a new detection award.",
    sourceLabel: "Qualifying detection recorded",
    effect: "When enabled, detection compares recorded Perception with canonical source difficulty. Finding a clue or hazard does not mitigate the hazard or grant recovery.",
  },
  {
    key: "survival", name: "Survival",
    activity: "Only a qualifying first successful safe retreat from a canonical hazard source contributes to the recorded responder. Failure, waiting and other roster members do not qualify.",
    sourceLabel: "Successful safe retreat recorded",
    effect: "When enabled, safe retreat consumes the recorded responder's Survival and immutable exposure inputs. A committed retreat result records success or failure; Survival is not general invulnerability.",
  },
  {
    key: "strength", name: "Strength",
    activity: "Only a qualifying successful physical challenge contributes, up to one increase per simulation date and a cap of 100. Each challenge may be attempted once that date; further attempts after success are blocked without charge. Failed accepted attempts still cost Momentum.",
    sourceLabel: "Successful physical challenge recorded",
    effect: "When enabled, physical challenges use pre-award Strength to contribute bounded force. The committed challenge records achieved and required force. This is not a combat bonus, skill level or Endurance award.",
  },
];

const formatTimestamp = (value: string) =>
  new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));

function AttributeRecord({ definition, record }: {
  definition: typeof ATTRIBUTES[number]; record: AgentWisdom;
}) {
  const { key, name, activity, sourceLabel, effect } = definition;
  const status = record.status === "not_started" ? "Not yet recorded"
    : record.value === record.max_value ? "At cap" : "Recorded development";
  return (
    <section aria-labelledby={`development-${key}`} className="space-y-3 border-t border-[var(--border-subtle)] pt-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 id={`development-${key}`} className="font-serif text-lg font-semibold text-[var(--text-primary)]">{name}</h3>
        <span className="text-sm text-[var(--text-secondary)]">{status}</span>
      </div>
      {record.status === "available" ? (
        <p className="font-mono text-sm text-[var(--text-primary)]">
          Permanent recorded value: {record.value} / {record.max_value}
        </p>
      ) : (
        <p className="text-sm leading-6 text-[var(--text-secondary)]">
          No starting score is assumed. Tracking begins after a qualifying outcome is committed.
        </p>
      )}
      <p className="text-sm leading-6 text-[var(--text-secondary)]">{activity}</p>
      <details>
        <summary className="min-h-11 cursor-pointer py-3 text-sm font-semibold text-[var(--text-primary)]">
          What {name} can change
        </summary>
        <p className="pb-3 text-sm leading-6 text-[var(--text-secondary)]">{effect}</p>
        <p className="pb-3 text-sm leading-6 text-[var(--text-secondary)]">
          Historical growth does not prove the rule is enabled now. Open a source record to inspect its committed facts;
          previews and pending receipts are not applied effects. No current effective score is inferred here.
        </p>
      </details>
      <h4 className="text-sm font-semibold text-[var(--text-primary)]">Recent sourced changes</h4>
      {record.recent_changes.length === 0 ? (
        <p className="text-sm text-[var(--text-secondary)]">No growth changes are returned in this record.</p>
      ) : (
        <ul className="space-y-3">
          {record.recent_changes.map((change) => (
            <li key={`${change.source_event_id}-${change.ruleset_version}`}
              className="space-y-1 border-l-2 border-[var(--border-strong)] pl-3">
              <p className="text-sm font-semibold text-[var(--text-primary)]">{sourceLabel}</p>
              <p className="text-sm text-[var(--text-secondary)]">
                {change.previous_value} to {change.new_value} (+{change.gained_value})
              </p>
              <time dateTime={change.source_occurred_at} className="block text-sm text-[var(--text-secondary)]">
                {formatTimestamp(change.source_occurred_at)}
              </time>
              {change.research_focus && (
                <p className="text-sm text-[var(--text-secondary)]">
                  Declared focus · {RESEARCH_FOCUS_OPTIONS.find((option) => option.value === change.research_focus)?.label ?? "Recorded focus"}
                </p>
              )}
              <EventSourceLink eventId={change.source_event_id}>Open source event</EventSourceLink>
            </li>
          ))}
        </ul>
      )}
      {record.history_truncated && (
        <p className="text-sm text-[var(--text-secondary)]">
          Showing the 10 most recent changes; older records are not shown here.
        </p>
      )}
    </section>
  );
}

function AttributeAtAGlance({ definition, record }: {
  definition: typeof ATTRIBUTES[number]; record: AgentWisdom;
}) {
  const recentChange = record.recent_changes[0];
  return (
    <div className="min-w-0 border-l-2 border-[var(--border-strong)] pl-3">
      <h4 className="font-semibold text-sm text-[var(--text-primary)]">{definition.name}</h4>
      <p className="mt-1 text-xs text-[var(--text-secondary)]">
        {record.status === "available"
          ? `Recorded value ${record.value} / ${record.max_value}`
          : "Not yet recorded"}
      </p>
      {recentChange ? (
        <>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            {recentChange.previous_value} to {recentChange.new_value}
            {" "}({recentChange.gained_value > 0 ? "+" : ""}{recentChange.gained_value})
          </p>
          <EventSourceLink eventId={recentChange.source_event_id}>Open source event</EventSourceLink>
        </>
      ) : (
        <p className="mt-1 text-xs text-[var(--text-muted)]">No sourced change returned.</p>
      )}
    </div>
  );
}

export function CharacterDevelopmentPanel({ agentId, playerId }: { agentId: string; playerId: string }) {
  const isOnline = useOnlineStatus();
  const [sessionReset, setSessionReset] = useState(false);
  const development = useAgentDevelopment(agentId, playerId, isOnline && !sessionReset);
  const accessUnavailable = development.error instanceof ApiClientError
    && [401, 403, 404].includes(development.error.status);
  useEffect(() => {
    const reset = () => setSessionReset(true);
    window.addEventListener(SESSION_DATA_RESET_EVENT, reset);
    return () => window.removeEventListener(SESSION_DATA_RESET_EVENT, reset);
  }, []);
  return (
    <section aria-labelledby="character-development-heading"
      className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
      <h2 id="character-development-heading" className="font-serif text-xl font-semibold text-[var(--text-primary)]">
        Attribute Development
      </h2>
      <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
        Permanent learning and its sources, separate from skills and cultivation. Only supported attributes returned by the server appear.
      </p>
      {sessionReset ? (
        <div className="mt-4"><AsyncStateNotice kind="error"
          message="The session changed. Reload to view this account's development."
          onRetry={() => window.location.reload()} /></div>
      ) : !isOnline ? (
        <div className="mt-4"><AsyncStateNotice kind="offline"
          message="Character development is private and not available offline. Reconnect to view recorded values and sources." /></div>
      ) : (
        <>
          {development.isPending && !development.data && (
            <div className="mt-4"><AsyncStateNotice kind="loading" message="Loading recorded development…" /></div>
          )}
          {development.isError && (
            <div className="mt-4"><AsyncStateNotice kind={development.data && !accessUnavailable ? "stale" : "error"}
              message={accessUnavailable ? "This development record is no longer available to this account."
                : development.data ? "Development could not be refreshed. The available record is preserved."
                : "Character development could not be loaded."}
              onRetry={() => void development.refetch()} /></div>
          )}
          {development.data && !accessUnavailable && (
            <>
              <div className="mt-4">
                <h3 className="mb-3 text-sm font-semibold text-[var(--text-primary)]">Supported development at a glance</h3>
                <div className="grid gap-4 sm:grid-cols-2">
                  {ATTRIBUTES.map((definition) => {
                    const record = development.data[definition.key];
                    return record ? <AttributeAtAGlance key={definition.key} definition={definition} record={record} /> : null;
                  })}
                </div>
              </div>
              <details className="mt-3">
                <summary className="min-h-11 cursor-pointer py-3 text-sm font-semibold text-[var(--text-primary)]">
                  View recorded development details
                </summary>
                <button type="button" disabled={development.isFetching} onClick={() => void development.refetch()}
                  className="mb-3 min-h-11 px-2 text-sm text-[var(--text-primary)] underline disabled:opacity-50">
                  Refresh development
                </button>
                <div className="space-y-5">
                  {ATTRIBUTES.map((definition) => {
                    const record = development.data[definition.key];
                    return record ? <AttributeRecord key={definition.key} definition={definition} record={record} /> : null;
                  })}
                </div>
              </details>
            </>
          )}
        </>
      )}
    </section>
  );
}

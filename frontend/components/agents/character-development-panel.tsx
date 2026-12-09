"use client";

import { EventSourceLink } from "@/components/events/consequence-timeline";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { useAgentDevelopment } from "@/lib/hooks";
import { useOnlineStatus } from "@/lib/use-online-status";
import { RESEARCH_FOCUS_OPTIONS } from "@/lib/types";

const formatTimestamp = (value: string) =>
  new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));

export function CharacterDevelopmentPanel({ agentId }: { agentId: string }) {
  const development = useAgentDevelopment(agentId);
  const isOnline = useOnlineStatus();
  const wisdom = development.data?.wisdom;

  return (
    <section
      aria-labelledby="character-development-heading"
      className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm"
    >
      <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">
        Character Development
      </p>
      <h2
        id="character-development-heading"
        className="mt-1 font-serif text-xl font-bold text-[var(--text-primary)]"
      >
        Wisdom
      </h2>
      <p className="mt-1 text-xs text-[var(--text-secondary)]">
        A sourced record of learning, separate from skill level and cultivation.
      </p>

      {development.isPending && !development.data && (
        <div className="mt-4">
          <AsyncStateNotice
            kind={isOnline ? "loading" : "offline"}
            message={
              isOnline
                ? "Loading recorded development…"
                : "Character development is not available offline."
            }
          />
        </div>
      )}
      {development.isError && !development.data && (
        <div className="mt-4">
          <AsyncStateNotice
            kind={isOnline ? "error" : "offline"}
            message={
              isOnline
                ? "Character development could not be loaded."
                : "Character development is not available offline."
            }
            onRetry={isOnline ? () => void development.refetch() : undefined}
          />
        </div>
      )}
      {development.isError && development.data && (
        <div className="mt-4">
          <AsyncStateNotice
            kind="stale"
            message="Development could not be refreshed. The available record is preserved."
            onRetry={isOnline ? () => void development.refetch() : undefined}
          />
        </div>
      )}
      {!isOnline && development.data && (
        <div className="mt-4">
          <AsyncStateNotice
            kind="stale"
            message="Offline; showing the last available development record."
          />
        </div>
      )}

      {wisdom && (
        <div className="mt-5 space-y-4">
          <div className="flex items-baseline justify-between gap-3">
            <span className="text-sm font-semibold text-[var(--text-primary)]">Wisdom</span>
            {wisdom.status === "available" && wisdom.value !== null ? (
              <span className="font-mono text-sm text-[var(--jade)]">
                {wisdom.value} / {wisdom.max_value}
              </span>
            ) : (
              <span className="text-xs text-[var(--text-muted)]">Not yet recorded</span>
            )}
          </div>

          {wisdom.status === "available" && wisdom.value !== null && (
            <div
              aria-label={`Wisdom ${wisdom.value} of ${wisdom.max_value}`}
              aria-valuemax={wisdom.max_value}
              aria-valuemin={0}
              aria-valuenow={wisdom.value}
              className="h-2 overflow-hidden rounded-full bg-[var(--surface-raised)]"
              role="progressbar"
            >
              <div
                className="h-full rounded-full bg-[var(--jade)]"
                style={{ width: `${(wisdom.value / wisdom.max_value) * 100}%` }}
              />
            </div>
          )}

          {wisdom.status === "not_started" && (
            <p className="text-xs leading-5 text-[var(--text-secondary)]">
              No starting score is assumed. Tracking begins after an explicitly assigned research
              task is completed and recorded.
            </p>
          )}

          <p className="text-xs leading-5 text-[var(--text-secondary)]">
            Only completed assigned research contributes. Repeated work gives less as Wisdom rises,
            up to a cap of 100. This pilot does not change action outcomes, skills, cultivation, or
            the sect economy; other attributes are not tracked.
          </p>

          {wisdom.recent_changes.length > 0 && (
            <div className="border-t border-[var(--border-subtle)] pt-4">
              <h3 className="text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)]">
                Recent sourced changes
              </h3>
              <ul className="mt-3 space-y-3">
                {wisdom.recent_changes.map((change) => (
                  <li
                    key={`${change.source_event_id}-${change.ruleset_version}`}
                    className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3"
                  >
                    <p className="text-xs font-semibold text-[var(--text-primary)]">
                      {change.previous_value} to {change.new_value} (+{change.gained_value})
                    </p>
                    <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
                      Assigned research · {formatTimestamp(change.source_occurred_at)}
                    </p>
                    {change.research_focus && (
                      <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
                        Declared focus · {RESEARCH_FOCUS_OPTIONS.find(
                          (option) => option.value === change.research_focus,
                        )?.label ?? "Recorded focus"}
                      </p>
                    )}
                    <div className="mt-1">
                      <EventSourceLink eventId={change.source_event_id}>
                        Open source event
                      </EventSourceLink>
                    </div>
                  </li>
                ))}
              </ul>
              {wisdom.history_truncated && (
                <p className="mt-3 text-[11px] text-[var(--text-muted)]">
                  Showing the 10 most recent changes; older records are not shown here.
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}

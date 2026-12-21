"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Check,
  ChevronLeft,
  Clock,
  Compass,
  Search,
  Swords,
  Trophy,
  Users,
  X,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { buttonVariants } from "@/components/ui/button";
import { PhysicalChallengePanel } from "@/components/decisions/physical-challenge-panel";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { ApiClientError } from "@/lib/api-client";
import { mutationMessage, useAgents, useExecuteSectAction, usePlayer, useSectActionPreview, useSectActionStatus } from "@/lib/hooks";
import { RESEARCH_FOCUS_OPTIONS, type ResearchFocus, type ResearchTimingEffect, type SectActionPreview, type SectActionResult } from "@/lib/types";
import { EventSourceLink } from "@/components/events/consequence-timeline";
import { useOnlineStatus } from "@/lib/use-online-status";
import {
  clearPendingResearchAttempt,
  readPendingResearchAttempt,
  savePendingResearchAttempt,
  type PendingResearchAttempt,
} from "@/lib/research-action-attempt";

const researchFocusEnabled = process.env.NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED === "true";

const decisions = [
  {
    id: "sword-hall",
    title: "Train a Disciple",
    family: "train_disciple",
    icon: Swords,
    summary: "Submit a disciple-training action and review its server-recorded result.",
  },
  {
    id: "beast-pavilion",
    title: "Send an Expedition",
    family: "expedition",
    icon: Compass,
    summary: "Submit an expedition action; its outcome is recorded separately.",
  },
  {
    id: "split-expedition",
    title: "Split Expedition Teams",
    family: "split_expedition",
    icon: Search,
    summary: "Submit the split-expedition action and follow its recorded outcome.",
  },
  {
    id: "grouped-expedition",
    title: "Grouped Cohort",
    family: "grouped_expedition",
    icon: Users,
    summary: "Submit the grouped-expedition action and follow its recorded outcome.",
  },
  {
    id: "prestige-contest",
    title: "Host Prestige Contest",
    family: "prestige_contest",
    icon: Trophy,
    summary: "Invite public rivals to a formal challenge that strengthens the sect's reputation and exercises the realm's social pressure.",
  },
  {
    id: "support-research",
    title: "Support Archive Research",
    family: "research",
    icon: BookOpen,
    summary: "Strengthens archive work, scripture doctrine, and discovery pressure.",
  },
] as const;

type Decision = (typeof decisions)[number];

function MomentumHeader({ current }: { current: number }) {
  return (
    <section aria-label="Momentum budget" className="rounded-xl border border-[rgba(118,170,152,0.3)] bg-[var(--surface)] p-3 sm:p-4 shadow-sm">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-[10px] uppercase tracking-widest text-[var(--text-muted)]">
            Momentum Available
          </p>
          <p className="font-mono text-xl font-bold text-[var(--text-primary)]">
            {Math.round(current)}
            <span className="text-sm font-normal text-[var(--text-muted)]">%</span>
          </p>
        </div>
        <span className="rounded-full border border-[rgba(118,170,152,0.4)] bg-[rgba(118,170,152,0.1)] px-3 py-1 text-xs font-semibold text-[var(--jade)]">
          Sect budget
        </span>
      </div>
      <div
        className="mt-2 meter-track h-1.5"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={current}
        aria-label={`Current Momentum ${Math.round(current)} percent`}
      >
        <div
          className="meter-fill"
          style={{ width: `${Math.max(0, Math.min(100, current))}%` }}
        />
      </div>
    </section>
  );
}

function DecisionCard({
  decision,
  onSelect,
}: {
  decision: Decision;
  onSelect: (decision: Decision) => void;
}) {
  const Icon = decision.icon;
  return (
    <button
      type="button"
      onClick={() => onSelect(decision)}
      className="group flex w-full flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 text-left transition-all hover:border-[var(--jade)] hover:bg-[var(--surface-raised)] active:scale-[0.99] focus-visible:border-[var(--jade)]"
    >
      <div className="flex items-start gap-4">
        <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] text-[var(--gold)]">
          <Icon className="h-5 w-5" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <h3 className="font-serif text-lg font-semibold text-[var(--text-primary)] group-hover:text-[var(--jade)] transition-colors">
              {decision.title}
            </h3>
            <span className="text-[11px] text-[var(--text-muted)]">Review action</span>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
            {decision.summary}
          </p>
          <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
            <span className="text-[11px] font-medium text-[var(--text-secondary)]">Review server preview</span>
            <ArrowRight className="h-4 w-4 text-[var(--text-muted)] transition-transform group-hover:translate-x-1 group-hover:text-[var(--jade)]" />
          </div>
        </div>
      </div>
    </button>
  );
}

function formatResearchDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const remaining = seconds % 60;
  return [
    hours ? `${hours}h` : "",
    minutes ? `${minutes}m` : "",
    remaining || seconds === 0 ? `${remaining}s` : "",
  ].filter(Boolean).join(" ");
}

function ResearchTimingFeedback({ effect, completed }: { effect: ResearchTimingEffect; completed: boolean }) {
  return (
    <div className="space-y-1 text-xs text-[var(--text-secondary)]">
      <p className="font-semibold">{completed ? "Research completed" : "Research scheduled"}</p>
      <dl className="grid grid-cols-2 gap-x-3 gap-y-1">
        <dt>Base duration</dt><dd>{formatResearchDuration(effect.base_duration_seconds)}</dd>
        <dt>Researcher Wisdom</dt><dd>{effect.wisdom_snapshot ?? (effect.wisdom_state === "missing" ? "Not recorded" : "Unassigned")}</dd>
        <dt>Wisdom benefit</dt><dd>{effect.reduction_basis_points / 100}% nominal</dd>
        <dt>Time saved</dt><dd>{formatResearchDuration(effect.saved_duration_seconds)}</dd>
        <dt>Effective duration</dt><dd>{formatResearchDuration(effect.effective_duration_seconds)}</dd>
      </dl>
      {!effect.effect_enabled && <p>Wisdom timing effect is disabled for this schedule.</p>}
      {!completed && <p>The persisted return time is completion eligibility. The worker must still commit the outcome.</p>}
      {completed && !effect.effect_enabled && <p>The Wisdom timing effect was disabled when this schedule was committed; baseline duration was used.</p>}
      {completed && effect.effect_enabled && effect.wisdom_state === "recorded" && effect.effect_applied && <p>This duration used the recorded pre-award Wisdom snapshot.</p>}
      {completed && effect.effect_enabled && effect.wisdom_state === "recorded" && !effect.effect_applied && <p>Wisdom was recorded, but whole-second rounding did not shorten this schedule.</p>}
      {completed && effect.effect_enabled && effect.wisdom_state === "missing" && <p>No Wisdom value was recorded when scheduled; baseline duration was used.</p>}
      {completed && effect.effect_enabled && effect.wisdom_state === "unassigned" && <p>No researcher was assigned; baseline duration was used.</p>}
    </div>
  );
}

function formatReturnTiming(expectedReturnAt?: string): {
  timestamp: string;
  label: string;
  countdown: string | null;
  overdue: boolean;
} | null {
  if (!expectedReturnAt) return null;
  const targetDate = new Date(expectedReturnAt);
  if (!Number.isFinite(targetDate.getTime())) return null;

  const diffMs = targetDate.getTime() - Date.now();
  const overdue = diffMs <= 0;
  const remainingMs = Math.max(0, diffMs);
  const diffHours = Math.floor(remainingMs / (1000 * 60 * 60));
  const diffMinutes = Math.floor((remainingMs % (1000 * 60 * 60)) / (1000 * 60));

  const countdown = overdue
    ? null
    : diffHours > 0
      ? `${diffHours}h ${diffMinutes}m remaining`
      : `${diffMinutes}m remaining`;
  const label = new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(targetDate);

  return { timestamp: expectedReturnAt, countdown, label, overdue };
}

function DecisionSheet({
  decision,
  isOnline,
  pending,
  result,
  preview,
  previewReady,
  previewLoading,
  previewError,
  error,
  agents,
  agentsLoading,
  agentsError,
  actingAgentId,
  onActingAgentChange,
  researchFocus,
  researchFocusEnabled,
  researchAttemptUncertain,
  onResearchFocusChange,
  onClose,
  onConfirm,
  onRetry,
  onPreviewRetry,
}: {
  decision: Decision;
  isOnline: boolean;
  pending: boolean;
  result?: SectActionResult;
  preview?: SectActionPreview;
  previewReady: boolean;
  previewLoading: boolean;
  previewError: boolean;
  error?: string;
  agents: { id: string; name: string }[];
  agentsLoading: boolean;
  agentsError: boolean;
  actingAgentId: string;
  onActingAgentChange: (agentId: string) => void;
  researchFocus: ResearchFocus | null;
  researchFocusEnabled: boolean;
  researchAttemptUncertain: boolean;
  onResearchFocusChange: (focus: ResearchFocus | null) => void;
  onClose: () => void;
  onConfirm: () => void;
  onRetry: () => void;
  onPreviewRetry: () => void;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = dialogRef.current;
    const previousFocus = document.activeElement;
    dialog?.showModal();
    return () => {
      dialog?.close();
      if (previousFocus instanceof HTMLElement && previousFocus.isConnected) previousFocus.focus();
    };
  }, []);
  const actionStatus = useSectActionStatus(result?.action_id ?? undefined);
  const latestStatus = actionStatus.data;
  const currentResult = result && latestStatus
    ? {
        ...result,
        status: latestStatus.status,
        completed_at: latestStatus.completed_at,
        event_id: latestStatus.event_id ?? result.event_id,
        expected_return_at: latestStatus.expected_return_at,
        research_timing_effect: latestStatus.research_timing_effect ?? result.research_timing_effect,
      }
    : result;
  const currentlyCompleted = currentResult?.status === "resolved" || Boolean(currentResult?.completed_at);
  const returnInfo = result
    ? currentlyCompleted ? null : formatReturnTiming(currentResult?.expected_return_at ?? result.expected_return_at ?? undefined)
    : formatReturnTiming(preview?.estimated_return_at || undefined);
  const previewExpired = !result && returnInfo?.overdue === true;
  const displayedCost = result?.cost ?? preview?.cost;
  const displayedMomentumBefore = result?.momentum_before ?? preview?.momentum_before;
  const displayedMomentumAfter = result?.momentum_after ?? preview?.momentum_after;

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="decision-title"
      onCancel={(event) => { event.preventDefault(); onClose(); }}
      className="fixed inset-0 m-0 h-full max-h-none w-full max-w-none border-0 bg-transparent p-0 text-[var(--text-primary)] backdrop:bg-black/70 backdrop:backdrop-blur-sm"
    >
    <div className="flex h-full items-end justify-center sm:items-center sm:p-5">
      <section
        className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-t-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 sm:rounded-2xl sm:p-7 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4 border-b border-[var(--border-subtle)] pb-4">
          <div>
            <p className="text-[10px] uppercase tracking-widest text-[var(--gold)]">
              Decision Review
            </p>
            <h2 id="decision-title" className="mt-1 font-serif text-2xl font-bold">
              {decision.title}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close decision review"
            title="Close decision review"
            className="grid h-11 w-11 place-items-center rounded-full text-[var(--text-secondary)] hover:bg-[var(--surface-selected)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {!isOnline && <div className="mt-4"><AsyncStateNotice kind="offline" message="Decisions are read-only offline. Reconnect before confirming or retrying an action." /></div>}
        {previewLoading && !preview && (
          <p role="status" className="mt-4 text-xs text-[var(--text-secondary)]">Loading server preview…</p>
        )}
        {previewError && (
          <div role="alert" className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs text-[var(--cinnabar)]">
            <span>Decision preview could not be loaded.</span>
            <button type="button" onClick={onPreviewRetry} disabled={!isOnline} className="min-h-11 font-semibold text-[var(--jade)] underline disabled:opacity-50">Retry preview</button>
          </div>
        )}
        {preview && !result && !preview.can_execute && (
          <p role="status" className="mt-4 text-xs text-[var(--text-secondary)]">
            {preview.blocking_reason || "This decision is not available."}
          </p>
        )}

        <div className={`mt-5 grid gap-3 ${returnInfo ? "sm:grid-cols-2" : ""}`}>
          <div className="rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] p-3.5">
            <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              Momentum Cost
            </p>
            <p className="mt-1 font-mono text-xl font-bold text-[var(--jade)]">
              {displayedCost === undefined || displayedCost === null ? "Unavailable" : `${displayedCost}%`}
            </p>
            {displayedMomentumBefore !== undefined && displayedMomentumAfter !== null && displayedMomentumAfter !== undefined && (
              <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
                {Math.round(displayedMomentumBefore)}% → {Math.round(displayedMomentumAfter)}% remaining
              </p>
            )}
          </div>
          {returnInfo && (
            <div className="rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] p-3.5">
              <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                {currentResult ? currentResult.research_timing_effect ? "Completion eligible at" : "Expected Return" : "Estimated Return if committed"}
              </p>
              <time
                dateTime={returnInfo.timestamp}
                className="mt-1 block text-xs font-mono font-medium text-[var(--gold)]"
              >
                {returnInfo.label}
              </time>
              {returnInfo.overdue ? (
                currentResult ? (
                  <p className="mt-0.5 text-[10px] text-[var(--text-muted)]">
                    Expected return time has passed; the outcome is still pending.
                  </p>
                ) : (
                  <div className="mt-1 flex flex-wrap items-center justify-between gap-2">
                    <p className="text-[10px] text-[var(--text-muted)]">Preview estimate expired; refresh before committing.</p>
                    <button type="button" onClick={onPreviewRetry} disabled={previewLoading || !isOnline} className="min-h-10 text-[10px] font-semibold text-[var(--jade)] underline disabled:opacity-60">
                      Refresh preview
                    </button>
                  </div>
                )
              ) : returnInfo.countdown ? (
                <p className="mt-0.5 text-[10px] font-mono text-[var(--text-muted)]">
                  {returnInfo.countdown}
                </p>
              ) : null}
            </div>
          )}
        </div>

        <div className="mt-6 space-y-5 text-xs">
          {decision.family === "research" && (
            <div className="rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] p-4">
              <label
                htmlFor="research-actor"
                className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]"
              >
                Research led by
              </label>
              <select
                id="research-actor"
                value={actingAgentId}
                onChange={(event) => onActingAgentChange(event.target.value)}
                disabled={pending || Boolean(result) || agentsLoading || researchAttemptUncertain}
                className="mt-2 min-h-11 w-full rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-3 text-sm text-[var(--text-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--jade)] disabled:opacity-60"
              >
                <option value="">No person assigned</option>
                {agents.map((agent) => (
                  <option key={agent.id} value={agent.id}>{agent.name}</option>
                ))}
              </select>
              <p className="mt-2 text-[11px] leading-relaxed text-[var(--text-secondary)]">
                Assign a sect member to record who leads the research. Leaving this blank keeps the action unassigned.
              </p>
              {agentsLoading && (
                <p role="status" className="mt-2 text-[11px] text-[var(--text-muted)]">
                  Loading sect members...
                </p>
              )}
              {agentsError && (
                <p role="alert" className="mt-2 text-[11px] text-[var(--cinnabar)]">
                  Sect members could not be loaded. You can continue without assigning a researcher.
                </p>
              )}
              {researchFocusEnabled && (
                <div className="mt-4 border-t border-[var(--border-subtle)] pt-4">
                  <label
                    htmlFor="research-focus"
                    className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]"
                  >
                    Research focus (optional)
                  </label>
                  <select
                    id="research-focus"
                    value={researchFocus ?? ""}
                    onChange={(event) =>
                      onResearchFocusChange(
                        (RESEARCH_FOCUS_OPTIONS.find(
                          (option) => option.value === event.target.value,
                        )?.value ?? null),
                      )
                    }
                    disabled={pending || Boolean(result) || researchAttemptUncertain}
                    className="mt-2 min-h-11 w-full rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-3 text-sm text-[var(--text-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--jade)] disabled:opacity-60"
                  >
                    <option value="">No focus selected</option>
                    {RESEARCH_FOCUS_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>{option.label}</option>
                    ))}
                  </select>
                  <p className="mt-2 text-[11px] leading-relaxed text-[var(--text-secondary)]">
                    This records your chosen topic only; it does not affect the research outcome or Wisdom award.
                  </p>
                </div>
              )}
              {!researchFocusEnabled && researchAttemptUncertain && researchFocus && (
                <p className="mt-3 text-[11px] text-[var(--text-secondary)]">
                  Saved focus: {RESEARCH_FOCUS_OPTIONS.find((option) => option.value === researchFocus)?.label ?? "Recorded topic"}.
                  Retry uses the original submission.
                </p>
              )}
            </div>
          )}

          {preview?.expected_outcomes.length ? (
            <div>
              <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)] font-medium">Expected Outcomes</p>
              <ul className="mt-2.5 space-y-2">
                {preview.expected_outcomes.map((outcome) => (
                  <li className="flex items-start gap-2 leading-5 text-[var(--text-secondary)]" key={outcome}>
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--jade)]" />
                    <span>{outcome}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {preview?.risks.length ? (
            <div>
              <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)] font-medium">Risks & Tradeoffs</p>
              <ul className="mt-2.5 space-y-2">
                {preview.risks.map((risk) => (
                  <li className="flex items-start gap-2 leading-5 text-[var(--text-secondary)]" key={risk}>
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--gold)]" />
                    <span>{risk}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {preview?.impacted_factions.length ? (
            <div>
              <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)] font-medium">Impacted Factions & Groups</p>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {preview.impacted_factions.map((faction) => (
                  <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px] text-[var(--text-secondary)]" key={faction}>
                    {faction}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
        </div>

        {error && (
          <p
            role="alert"
            className="mt-5 rounded-lg border border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.12)] p-3 text-xs leading-5 text-[var(--cinnabar)]"
          >
            {error}
          </p>
        )}

        {result && (
          <div
            role="status"
            className="mt-5 rounded-lg border border-[rgba(118,170,152,0.35)] bg-[rgba(61,118,104,0.12)] p-4 space-y-2"
          >
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold text-[var(--text-primary)]">
                {currentResult?.status === "resolved" ? "Decision resolved." : "Decision recorded."}
              </p>
              {returnInfo?.countdown && (
                <span className="inline-flex items-center gap-1 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2.5 py-0.5 font-mono text-[10px] text-[var(--gold)]">
                  <Clock className="h-3 w-3" />
                  {returnInfo.countdown}
                </span>
              )}
            </div>
            <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed">
              {currentResult?.what_changed || currentResult?.consequence || (currentlyCompleted ? "The recorded outcome is available." : "Work is pending. No completed outcome is recorded yet.")}
            </p>
            <p className="text-[11px] text-[var(--text-muted)] font-mono">
              Attention {Math.round(result.momentum_before)}% → {Math.round(result.momentum_after)}%.{" "}
              {currentlyCompleted ? "The recorded outcome is available." : "Return to see what changed."}
            </p>
            {currentResult?.relationship_consequence && <p className="text-xs text-[var(--text-secondary)]">{currentResult.relationship_consequence}</p>}
            {currentResult?.research_timing_effect && <ResearchTimingFeedback effect={currentResult.research_timing_effect} completed={currentlyCompleted} />}
            {currentResult?.completed_at && <p className="text-xs text-[var(--text-muted)]">Worker completed at <time dateTime={currentResult.completed_at}>{new Date(currentResult.completed_at).toLocaleString()}</time>.</p>}
            {currentlyCompleted ? <EventSourceLink eventId={currentResult?.event_id}>View recorded consequence</EventSourceLink> : <p className="text-xs text-[var(--text-muted)]">Outcome event pending.</p>}
            {currentResult?.relationship_event_id && <div><EventSourceLink eventId={currentResult.relationship_event_id}>Why the relationship changed</EventSourceLink></div>}
          </div>
        )}

        <div className="mt-6 flex gap-3">
          <button
            type="button"
            onClick={onClose}
            className="h-11 flex-1 rounded-md border border-[var(--border-strong)] text-xs font-medium text-[var(--text-secondary)] hover:border-[var(--jade)] active:scale-95 transition-all"
          >
            {result ? "Close" : "Cancel"}
          </button>
          {!result && (
            <button
              type="button"
              onClick={error ? onRetry : onConfirm}
              disabled={
                !isOnline ||
                pending ||
                (!researchAttemptUncertain &&
                  (!previewReady || previewExpired || !preview?.can_execute))
              }
              className={buttonVariants({ size: "sm", className: "flex-1" })}
            >
              {pending
                ? "Recording..."
                : !isOnline
                  ? "Unavailable offline"
                  : researchAttemptUncertain
                    ? "Retry same submission"
                    : previewLoading
                      ? "Refreshing preview..."
                      : previewError
                        ? "Preview unavailable"
                        : previewExpired
                          ? "Estimate expired"
                          : previewReady && preview?.can_execute
                            ? "Confirm decision"
                            : "Not available yet"}
            </button>
          )}
        </div>
      </section>
    </div>
    </dialog>
  );
}

export function DailyDecisionsScreen() {
  const isOnline = useOnlineStatus();
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const [selected, setSelected] = useState<Decision | null>(null);
  const [requestKey, setRequestKey] = useState("");
  const [actingAgentId, setActingAgentId] = useState("");
  const [researchFocus, setResearchFocus] = useState<ResearchFocus | null>(null);
  const [pendingResearchAttempt, setPendingResearchAttempt] =
    useState<PendingResearchAttempt | null>(null);
  const [researchAttemptUncertain, setResearchAttemptUncertain] = useState(false);
  const [researchStorageAvailable, setResearchStorageAvailable] = useState(true);
  const [result, setResult] = useState<SectActionResult>();
  const [error, setError] = useState("");
  const restoredScope = useRef("");
  const currentMomentum = sect?.momentum_current || 0;
  const mutation = useExecuteSectAction(sect?.id);
  const agentsQuery = useAgents(sect?.id);
  const previewQuery = useSectActionPreview(sect?.id, selected?.family);

  const makeRequestKey = (decision: Decision) =>
    globalThis.crypto?.randomUUID?.() || `${Date.now()}-${decision.id}`;

  useEffect(() => {
    const playerId = player.data?.id;
    const sectId = sect?.id;
    if (!player.isSuccess || !playerId || !sectId) return;
    const scope = `${playerId}:${sectId}`;
    if (restoredScope.current === scope) return;
    restoredScope.current = scope;

    const stored = readPendingResearchAttempt(playerId, sectId);
    if (stored.status === "unavailable") {
      setResearchStorageAvailable(false);
      setError("This browser cannot access the saved research retry state.");
      return;
    }
    setResearchStorageAvailable(true);
    if (stored.status === "invalid") {
      setError("A previous research retry record was invalid and was cleared; no request was resumed.");
      return;
    }
    if (!stored.attempt) return;

    setPendingResearchAttempt(stored.attempt);
    setSelected(decisions.find((decision) => decision.family === "research") ?? null);
    setRequestKey(stored.attempt.idempotencyKey);
    setActingAgentId(stored.attempt.actingAgentId ?? "");
    setResearchFocus(stored.attempt.researchFocus);
    setResearchAttemptUncertain(true);
    setError("A previous research submission has no confirmed response. Retry the same submission; do not make a new decision.");
  }, [player.data?.id, player.isSuccess, sect?.id]);

  const commitDecision = (decision: Decision) => {
    if (!isOnline) return;
    const reusedAttempt =
      decision.family === "research" && researchAttemptUncertain
        ? pendingResearchAttempt
        : null;
    if (
      !reusedAttempt &&
      (!previewQuery.data?.can_execute || !previewQuery.isSuccess || previewQuery.isFetching)
    ) return;

    let attempt = reusedAttempt ?? undefined;
    const shouldPersistResearch = decision.family === "research";
    if (shouldPersistResearch && !attempt) {
      const playerId = player.data?.id;
      const sectId = sect?.id;
      if (!playerId || !sectId || !researchStorageAvailable) {
        setError("Research was not sent because its retry state could not be saved.");
        return;
      }
      attempt = {
        playerId,
        sectId,
        actingAgentId: actingAgentId || null,
        researchFocus: researchFocusEnabled ? researchFocus : null,
        idempotencyKey: requestKey || makeRequestKey(decision),
      };
      if (!savePendingResearchAttempt(attempt)) {
        setResearchStorageAvailable(false);
        setError("Research was not sent because this browser could not save its retry state.");
        return;
      }
      setPendingResearchAttempt(attempt);
    }

    const nextKey = attempt?.idempotencyKey || requestKey || makeRequestKey(decision);
    const nextActorId = attempt?.actingAgentId ?? actingAgentId;
    const nextResearchFocus = attempt?.researchFocus ??
      (researchFocusEnabled ? researchFocus : null);
    setRequestKey(nextKey);
    setError("");
    setResearchAttemptUncertain(false);
    mutation.mutate(
      {
        action: decision.family,
        actingAgentId: decision.family === "research" ? nextActorId || undefined : undefined,
        researchFocus: decision.family === "research" ? nextResearchFocus ?? undefined : undefined,
        idempotencyKey: nextKey,
      },
      {
        onSuccess: (nextResult) => {
          setResult(nextResult);
          setError("");
          setRequestKey("");
          if (attempt) {
            if (!clearPendingResearchAttempt(nextKey)) {
              console.warn("The completed research retry record could not be cleared.");
            }
            setPendingResearchAttempt(null);
            setResearchAttemptUncertain(false);
          }
        },
        onError: (mutationError) => {
          const nextError = mutationMessage(mutationError);
          const definitelyRejected =
            mutationError instanceof ApiClientError &&
            mutationError.status >= 400 &&
            mutationError.status < 500 &&
            ![408, 409, 429].includes(mutationError.status);
          if (attempt && definitelyRejected) {
            if (!clearPendingResearchAttempt(nextKey)) {
              console.warn("The rejected research retry record could not be cleared.");
            }
            setPendingResearchAttempt(null);
            setResearchAttemptUncertain(false);
            setRequestKey("");
          } else if (attempt) {
            setResearchAttemptUncertain(true);
          }
          setError(attempt && !definitelyRejected
            ? "The result is uncertain. Retry this same submission; do not make a new decision."
            : nextError);
          setResult(undefined);
          void previewQuery.refetch();
        },
      }
    );
  };

  function openDecision(decision: Decision) {
    setSelected(decision);
    const pending = pendingResearchAttempt;
    const savedAttempt =
      decision.family === "research" &&
      pending?.playerId === player.data?.id &&
      pending?.sectId === sect?.id
        ? pending
        : null;
    setRequestKey(savedAttempt?.idempotencyKey ?? makeRequestKey(decision));
    setActingAgentId(savedAttempt?.actingAgentId ?? "");
    setResearchFocus(savedAttempt?.researchFocus ?? null);
    setResearchAttemptUncertain(Boolean(savedAttempt));
    setResult(undefined);
    setError(savedAttempt
      ? "A previous research submission has no confirmed response. Retry the same submission; do not make a new decision."
      : "");
  }

  function closeDecision() {
    if (!mutation.isPending) {
      setSelected(null);
      if (!pendingResearchAttempt) setRequestKey("");
    }
  }

  return (
    <AppShell headerTitle="Daily Decisions" headerSubtitle="Direct the Sect's Attention">
      <Link
        href={"/" as never}
        className="mb-3 inline-flex min-h-11 items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Today
      </Link>
      {process.env.NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED === "true" && (
        <Link
          href={"/historical-sites" as never}
          className="mb-3 ml-5 inline-flex min-h-11 items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ArrowRight className="h-4 w-4" /> Historical Sites
        </Link>
      )}

      <header className="mb-4">
        <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Sect Attention</p>
        <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Daily Decisions</h1>
        <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
          Choose an action, review its server preview, then confirm.
        </p>
      </header>

      <MomentumHeader current={currentMomentum} />
      <section aria-label="Available decisions" className="mt-4 grid gap-4 md:grid-cols-2">
        {decisions.map((decision) => (
          <DecisionCard decision={decision} onSelect={openDecision} key={decision.id} />
        ))}
      </section>
      {player.data && sect && (
        <PhysicalChallengePanel key={`${player.data.id}:${sect.id}`} playerId={player.data.id}
          sectId={sect.id} agents={agentsQuery.data ?? []} />
      )}
      <Link href={"/diplomacy" as never} className="mt-4 inline-flex min-h-11 items-center gap-2 text-sm text-[var(--jade)] hover:underline">
        <Compass className="h-4 w-4" aria-hidden="true" /> View Realm Feed
      </Link>

      {selected && (
        <DecisionSheet
          decision={selected}
          isOnline={isOnline}
          pending={mutation.isPending}
          result={result}
          preview={previewQuery.data}
          previewReady={previewQuery.isSuccess && !previewQuery.isFetching && !previewQuery.isError}
          previewLoading={previewQuery.isFetching}
          previewError={previewQuery.isError}
          error={error}
          agents={agentsQuery.data ?? []}
          agentsLoading={agentsQuery.isLoading}
          agentsError={agentsQuery.isError}
          actingAgentId={actingAgentId}
          onActingAgentChange={setActingAgentId}
          researchFocus={researchFocus}
          researchFocusEnabled={researchFocusEnabled}
          researchAttemptUncertain={researchAttemptUncertain}
          onResearchFocusChange={setResearchFocus}
          onClose={closeDecision}
          onConfirm={() => commitDecision(selected)}
          onRetry={() => commitDecision(selected)}
          onPreviewRetry={() => void previewQuery.refetch()}
        />
      )}
    </AppShell>
  );
}

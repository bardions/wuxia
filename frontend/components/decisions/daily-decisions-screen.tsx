"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Check,
  ChevronLeft,
  Clock,
  Compass,
  Handshake,
  Search,
  Swords,
  Trophy,
  Users,
  X,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { mutationMessage, useAgents, useExecuteSectAction, usePlayer } from "@/lib/hooks";
import type { SectActionResult } from "@/lib/types";
import { EventSourceLink } from "@/components/events/consequence-timeline";

const decisions = [
  {
    id: "sword-hall",
    title: "Fund Sword Hall",
    family: "train_disciple",
    cost: 10,
    icon: Swords,
    summary: "Strengthens martial training and sword-focused forms.",
    outcomes: [
      "Creates a canonical training action",
      "Supports sword mastery signals",
      "Gives training-focused disciples more attention",
    ],
    risks: ["Other traditions receive less relative attention today"],
    factions: ["Sword Hall", "Training disciples"],
    supported: true,
  },
  {
    id: "beast-pavilion",
    title: "Fund Beast Pavilion",
    family: "expedition",
    cost: 15,
    icon: Compass,
    summary: "Sends the sect's attention toward wild expeditions and beast taming.",
    outcomes: [
      "Creates a canonical expedition action",
      "Supports expedition and survival signals",
      "May surface field-related discovery events",
    ],
    risks: ["Indoor research receives less relative attention today"],
    factions: ["Beast Pavilion", "Expedition disciples"],
    supported: true,
  },
  {
    id: "split-expedition",
    title: "Split Expedition Teams",
    family: "split_expedition",
    cost: 18,
    icon: Search,
    summary: "Break the sect into small scouting pairs to widen map coverage and uncover multiple opportunities at once.",
    outcomes: [
      "Creates a split-team expedition strategy action",
      "Improves discovery coverage and risk-taking signals",
      "Raises the odds of rare terrain, herb, or ruin hooks",
    ],
    risks: ["High danger and ambush exposure; disciples may be isolated or injured"],
    factions: ["Exploration pairs", "Terrain scouts", "Rival tracks"],
    supported: true,
  },
  {
    id: "grouped-expedition",
    title: "Grouped Cohort",
    family: "grouped_expedition",
    cost: 12,
    icon: Users,
    summary: "Keep the sect together for a focused assault, better survival, and stronger kinship under pressure.",
    outcomes: [
      "Creates a grouped expedition strategy action",
      "Supports cohesion and survival signals",
      "Raises success odds for a single dangerous target or ruins push",
    ],
    risks: ["Narrower territory coverage and fewer simultaneous opportunities"],
    factions: ["Elder guard", "Disciples", "Peak defenders"],
    supported: true,
  },
  {
    id: "prestige-contest",
    title: "Host Prestige Contest",
    family: "prestige_contest",
    cost: 22,
    icon: Trophy,
    summary: "Invite public rivals to a formal challenge that strengthens the sect's reputation and exercises the realm's social pressure.",
    outcomes: [
      "Creates a public prestige challenge action",
      "Raises recognition pressure and rivalry signals",
      "May improve future recruitment reach while public recognition is sustained",
    ],
    risks: ["A public challenge can draw attention, scrutiny, and rival counterplay"],
    factions: ["Public audience", "Rival sects", "Recognition networks"],
    supported: true,
  },
  {
    id: "support-research",
    title: "Support Archive Research",
    family: "research",
    cost: 20,
    icon: BookOpen,
    summary: "Strengthens archive work, scripture doctrine, and discovery pressure.",
    outcomes: [
      "Creates a canonical research action",
      "Supports scholarly and alchemy mastery signals",
      "May create future discovery events",
    ],
    risks: ["Research consumes a meaningful share of today's Momentum"],
    factions: ["Archive", "Research scholars"],
    supported: true,
  },
  {
    id: "promote-disciple",
    title: "Promote Disciple",
    family: "promotion",
    cost: null,
    icon: Users,
    summary: "Changes a disciple's standing and future influence.",
    outcomes: ["Candidate selection and outcome preview are required"],
    risks: ["Promotion can alter goals, loyalties, and expectations"],
    factions: ["Candidate's school", "Mentors", "Elders"],
    supported: false,
  },
  {
    id: "assign-mentor",
    title: "Assign Mentor",
    family: "mentor",
    cost: null,
    icon: Handshake,
    summary: "Creates or changes a formal Mentor and Disciple bond.",
    outcomes: ["Candidate selection and relationship validation are required"],
    risks: ["Existing loyalties may become strained"],
    factions: ["Mentor's school", "Disciple's peers"],
    supported: false,
  },
  {
    id: "conduct-diplomacy",
    title: "Conduct Diplomacy",
    family: "diplomacy",
    cost: null,
    icon: Handshake,
    summary: "Changes an existing relationship or external sect counterpart pressure.",
    outcomes: ["Counterpart selection and relationship preview are required"],
    risks: ["An exchange can strengthen or strain a relationship"],
    factions: ["Selected counterpart", "Diplomacy emissaries"],
    supported: false,
  },
  {
    id: "investigate-conflict",
    title: "Investigate Conflict",
    family: "conflict",
    cost: null,
    icon: Search,
    summary: "Directs attention toward an unresolved conflict and its consequences.",
    outcomes: ["Conflict selection and investigation preview are required"],
    risks: ["Investigation may deepen faction tension"],
    factions: ["Conflicting disciples", "Witnesses"],
    supported: false,
  },
] as const;

type Decision = (typeof decisions)[number];

function MomentumHeader({ current }: { current: number }) {
  return (
    <section className="rounded-xl border border-[rgba(118,170,152,0.3)] bg-[var(--surface)] p-5 sm:p-6 shadow-sm">
      <div className="flex items-end justify-between gap-4">
        <div>
          <p className="text-[10px] uppercase tracking-widest text-[var(--text-muted)]">
            Momentum Available
          </p>
          <p className="mt-1 font-mono text-3xl font-bold text-[var(--text-primary)]">
            {Math.round(current)}
            <span className="text-sm font-normal text-[var(--text-muted)]">%</span>
          </p>
        </div>
        <span className="rounded-full border border-[rgba(118,170,152,0.4)] bg-[rgba(118,170,152,0.1)] px-3 py-1 text-xs font-semibold text-[var(--jade)]">
          Daily Energy Budget
        </span>
      </div>
      <div
        className="mt-4 meter-track h-2"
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
      <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
        Choose which traditions and endeavors receive the sect&apos;s attention today.
      </p>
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
            {decision.cost ? (
              <span className="font-mono text-xs font-bold text-[var(--jade)]">
                {decision.cost}% Momentum
              </span>
            ) : (
              <span className="text-[11px] text-[var(--text-muted)]">Target required</span>
            )}
          </div>
          <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
            {decision.summary}
          </p>
          <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
            <span
              className={`text-[11px] font-medium ${
                decision.supported ? "text-[var(--jade)]" : "text-[var(--text-muted)]"
              }`}
            >
              {decision.supported ? "Available to commit" : "Specialized preview required"}
            </span>
            <ArrowRight className="h-4 w-4 text-[var(--text-muted)] transition-transform group-hover:translate-x-1 group-hover:text-[var(--jade)]" />
          </div>
        </div>
      </div>
    </button>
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
  currentMomentum,
  pending,
  result,
  error,
  agents,
  agentsLoading,
  agentsError,
  actingAgentId,
  onActingAgentChange,
  onClose,
  onConfirm,
  onRetry,
}: {
  decision: Decision;
  currentMomentum: number;
  pending: boolean;
  result?: SectActionResult;
  error?: string;
  agents: { id: string; name: string }[];
  agentsLoading: boolean;
  agentsError: boolean;
  actingAgentId: string;
  onActingAgentChange: (agentId: string) => void;
  onClose: () => void;
  onConfirm: () => void;
  onRetry: () => void;
}) {
  const remaining =
    decision.cost === null ? null : Math.max(0, currentMomentum - decision.cost);

  const actionAtmosphere: Record<string, string> = {
    train_disciple: "The training yard is already stirring.",
    expedition: "Scouts are gathering at the mountain gate.",
    split_expedition: "Pairs are checking their packs and choosing their paths.",
    grouped_expedition: "The cohort is forming beneath the expedition standard.",
    prestige_contest: "Messengers are carrying the challenge beyond the valley.",
    research: "Lamps are being lit in the archive hall.",
  };

  const isCompleted = result?.status === "resolved" || Boolean(result?.completed_at);
  const returnInfo = result && !isCompleted ? formatReturnTiming(result.expected_return_at) : null;

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/70 p-0 sm:items-center sm:p-5 backdrop-blur-sm">
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="decision-title"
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

        <div className={`mt-5 grid gap-3 ${returnInfo ? "sm:grid-cols-2" : ""}`}>
          <div className="rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] p-3.5">
            <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              Momentum Cost
            </p>
            <p className="mt-1 font-mono text-xl font-bold text-[var(--jade)]">
              {decision.cost === null ? "Target dependent" : `${decision.cost}%`}
            </p>
            {remaining !== null && (
              <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
                {Math.round(currentMomentum)}% → {Math.round(remaining)}% remaining
              </p>
            )}
          </div>
          {returnInfo && (
            <div className="rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] p-3.5">
              <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                Expected Return
              </p>
              <time
                dateTime={returnInfo.timestamp}
                className="mt-1 block text-xs font-mono font-medium text-[var(--gold)]"
              >
                {returnInfo.label}
              </time>
              {returnInfo.overdue ? (
                <p className="mt-0.5 text-[10px] text-[var(--text-muted)]">
                  Expected return time has passed; the outcome is still pending.
                </p>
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
                disabled={pending || Boolean(result) || agentsLoading}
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
            </div>
          )}

          <div>
            <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)] font-medium">
              Expected Outcomes
            </p>
            <ul className="mt-2.5 space-y-2">
              {decision.outcomes.map((outcome) => (
                <li className="flex items-start gap-2 leading-5 text-[var(--text-secondary)]" key={outcome}>
                  <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--jade)]" />
                  <span>{outcome}</span>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)] font-medium">
              Risks & Tradeoffs
            </p>
            <ul className="mt-2.5 space-y-2">
              {decision.risks.map((risk) => (
                <li className="flex items-start gap-2 leading-5 text-[var(--text-secondary)]" key={risk}>
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--gold)]" />
                  <span>{risk}</span>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)] font-medium">
              Impacted Factions & Groups
            </p>
            <div className="mt-2.5 flex flex-wrap gap-1.5">
              {decision.factions.map((faction) => (
                <span
                  className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px] text-[var(--text-secondary)]"
                  key={faction}
                >
                  {faction}
                </span>
              ))}
            </div>
          </div>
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
                {result.status === "resolved" ? "Decision resolved." : "Decision recorded."}
              </p>
              {returnInfo?.countdown && (
                <span className="inline-flex items-center gap-1 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2.5 py-0.5 font-mono text-[10px] text-[var(--gold)]">
                  <Clock className="h-3 w-3" />
                  {returnInfo.countdown}
                </span>
              )}
            </div>
            <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed">
              {result.what_changed || result.consequence || (result.status === "resolved" ? "The recorded outcome is available." : "Work is pending. No completed outcome is recorded yet.")}
            </p>
            <p className="text-[11px] text-[var(--text-muted)] font-mono">
              Attention {Math.round(result.momentum_before)}% → {Math.round(result.momentum_after)}%.{" "}
              {isCompleted ? "The recorded outcome is available." : "Return to see what changed."}
            </p>
            {result.relationship_consequence && <p className="text-xs text-[var(--text-secondary)]">{result.relationship_consequence}</p>}
            {result.status === "resolved" || result.completed_at ? <EventSourceLink eventId={result.event_id}>View recorded consequence</EventSourceLink> : <p className="text-xs text-[var(--text-muted)]">Outcome event pending.</p>}
            {result.relationship_event_id && <div><EventSourceLink eventId={result.relationship_event_id}>Why the relationship changed</EventSourceLink></div>}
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
                pending ||
                !decision.supported ||
                (decision.cost !== null && currentMomentum < decision.cost)
              }
              className="h-11 flex-1 rounded-md bg-[var(--jade-deep)] text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--jade)] active:scale-95 transition-all disabled:cursor-not-allowed disabled:opacity-50"
            >
              {pending
                ? "Recording..."
                : decision.supported
                  ? "Confirm decision"
                  : "Not available yet"}
            </button>
          )}
        </div>
      </section>
    </div>
  );
}

export function DailyDecisionsScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const [selected, setSelected] = useState<Decision | null>(null);
  const [requestKey, setRequestKey] = useState("");
  const [actingAgentId, setActingAgentId] = useState("");
  const [result, setResult] = useState<SectActionResult>();
  const [error, setError] = useState("");
  const currentMomentum = sect?.momentum_current || 0;
  const mutation = useExecuteSectAction(sect?.id);
  const agentsQuery = useAgents(sect?.id);

  const makeRequestKey = (decision: Decision) =>
    globalThis.crypto?.randomUUID?.() || `${Date.now()}-${decision.id}`;

  const commitDecision = (decision: Decision) => {
    const nextKey = requestKey || makeRequestKey(decision);
    setRequestKey(nextKey);
    setError("");
    mutation.mutate(
      {
        action: decision.family,
        actingAgentId: decision.family === "research" ? actingAgentId || undefined : undefined,
        idempotencyKey: nextKey,
      },
      {
        onSuccess: (nextResult) => {
          setResult(nextResult);
          setError("");
          setRequestKey("");
        },
        onError: (mutationError) => {
          const nextError = mutationMessage(mutationError);
          setError(
            nextError.startsWith("Request failed with status")
              ? "The decision was not committed. No Momentum was spent."
              : nextError
          );
          setResult(undefined);
        },
      }
    );
  };

  function openDecision(decision: Decision) {
    setSelected(decision);
    setRequestKey(makeRequestKey(decision));
    setActingAgentId("");
    setResult(undefined);
    setError("");
  }

  function closeDecision() {
    if (!mutation.isPending) {
      setSelected(null);
      setRequestKey("");
    }
  }

  return (
    <AppShell headerTitle="Daily Decisions" headerSubtitle="Direct the Sect's Attention">
      <Link
        href={"/" as never}
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Today
      </Link>
      {process.env.NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED === "true" && (
        <Link
          href={"/historical-sites" as never}
          className="mb-6 ml-5 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ArrowRight className="h-4 w-4" /> Historical Sites
        </Link>
      )}

      <header className="mb-8">
        <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Sect Attention</p>
        <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Daily Decisions</h1>
        <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
          Every decision gives one part of the sect more attention. Review the tradeoffs and spend your Momentum thoughtfully.
        </p>
      </header>

      <MomentumHeader current={currentMomentum} />

      <section className="mt-6 rounded-xl border border-[rgba(217,160,91,0.3)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-4 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-[rgba(217,160,91,0.15)] text-[var(--gold)]">
            <Compass className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-serif text-sm font-bold text-[var(--text-primary)]">
              Provincial Pressures &amp; Realm Discovery
            </h2>
            <p className="text-xs text-[var(--text-secondary)]">
              Dispatches from rival sects, ancient discoveries, and landmark contests are unfolding across the realm.
            </p>
          </div>
        </div>
        <Link
          href={"/diplomacy" as never}
          className="inline-flex min-h-9 items-center justify-center gap-1.5 rounded-lg border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-3 py-1.5 text-xs font-semibold text-[var(--gold)] hover:bg-[rgba(217,160,91,0.25)] transition-all shrink-0"
        >
          <span>View Realm Feed</span>
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </section>

      <section className="mt-6 grid gap-4 md:grid-cols-2">
        {decisions.map((decision) => (
          <DecisionCard decision={decision} onSelect={openDecision} key={decision.id} />
        ))}
      </section>

      {selected && (
        <DecisionSheet
          decision={selected}
          currentMomentum={currentMomentum}
          pending={mutation.isPending}
          result={result}
          error={error}
          agents={agentsQuery.data ?? []}
          agentsLoading={agentsQuery.isLoading}
          agentsError={agentsQuery.isError}
          actingAgentId={actingAgentId}
          onActingAgentChange={setActingAgentId}
          onClose={closeDecision}
          onConfirm={() => commitDecision(selected)}
          onRetry={() => commitDecision(selected)}
        />
      )}
    </AppShell>
  );
}

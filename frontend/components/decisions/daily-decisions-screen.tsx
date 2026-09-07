"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Check,
  ChevronLeft,
  Compass,
  Handshake,
  Search,
  Swords,
  Users,
  X,
} from "lucide-react";
import { useState } from "react";
import { executeSectAction } from "@/lib/api";
import { usePlayer } from "@/lib/hooks";
import { queryKeys } from "@/lib/query-keys";
import type { SectActionResult } from "@/lib/types";

const decisions = [
  {
    id: "sword-hall",
    title: "Fund Sword Hall",
    family: "train_disciple",
    cost: 10,
    icon: Swords,
    summary: "Strengthens martial training and sword-focused practice.",
    outcomes: [
      "Creates a canonical training action",
      "Supports sword mastery signals",
      "Gives training-focused agents more attention",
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
    summary: "Sends the sect's attention toward field practice and wild terrain.",
    outcomes: [
      "Creates a canonical expedition action",
      "Supports expedition and survival signals",
      "May surface field-related events",
    ],
    risks: ["Indoor research receives less relative attention today"],
    factions: ["Beast Pavilion", "Expedition agents"],
    supported: true,
  },
  {
    id: "promote-disciple",
    title: "Promote Disciple",
    family: "promotion",
    cost: null,
    icon: Users,
    summary: "Changes an agent's standing and future influence.",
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
    id: "support-research",
    title: "Support Research",
    family: "research",
    cost: 20,
    icon: BookOpen,
    summary: "Strengthens archive work, doctrine, and discovery pressure.",
    outcomes: [
      "Creates a canonical research action",
      "Supports scholarly mastery signals",
      "May create future discovery events",
    ],
    risks: ["Research consumes a meaningful share of today's Momentum"],
    factions: ["Archive", "Research agents"],
    supported: true,
  },
  {
    id: "conduct-diplomacy",
    title: "Conduct Diplomacy",
    family: "diplomacy",
    cost: null,
    icon: Handshake,
    summary: "Changes an existing relationship or external counterpart pressure.",
    outcomes: ["Counterpart selection and relationship preview are required"],
    risks: ["An exchange can strengthen or strain a relationship"],
    factions: ["Selected counterpart", "Diplomacy agents"],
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
    factions: ["Conflicting agents", "Witnesses"],
    supported: false,
  },
] as const;

type Decision = (typeof decisions)[number];

function MomentumHeader({ current }: { current: number }) {
  return (
    <section className="rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6">
      <div className="flex items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">
            Momentum available
          </p>
          <p className="mt-1 font-mono text-3xl text-[var(--text-primary)]">
            {Math.round(current)}
            <span className="text-sm text-[var(--text-muted)]">%</span>
          </p>
        </div>
        <span className="rounded-full border border-[rgba(118,170,152,0.35)] px-3 py-1.5 text-xs text-[var(--jade)]">
          Daily budget
        </span>
      </div>
      <div
        className="mt-4 meter-track"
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
      <p className="mt-2 text-xs leading-5 text-[var(--text-secondary)]">
        Choose which part of the sect receives its attention today.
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
      className="group w-full rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5 text-left transition-colors hover:border-[var(--jade)] focus-visible:border-[var(--jade)]"
    >
      <div className="flex items-start gap-4">
        <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full border border-[var(--border-strong)] text-[var(--gold)]">
          <Icon className="h-5 w-5" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <h2 className="font-serif text-lg text-[var(--text-primary)]">{decision.title}</h2>
            {decision.cost ? (
              <span className="font-mono text-xs text-[var(--jade)]">{decision.cost}% Momentum</span>
            ) : (
              <span className="text-xs text-[var(--text-muted)]">Review required</span>
            )}
          </div>
          <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{decision.summary}</p>
          <div className="mt-4 flex items-center justify-between">
            <span
              className={`text-xs ${
                decision.supported ? "text-[var(--jade)]" : "text-[var(--text-muted)]"
              }`}
            >
              {decision.supported ? "Available to review" : "Action contract pending"}
            </span>
            <ArrowRight className="h-4 w-4 text-[var(--text-muted)] transition-transform group-hover:translate-x-1 group-hover:text-[var(--jade)]" />
          </div>
        </div>
      </div>
    </button>
  );
}

function DecisionSheet({
  decision,
  currentMomentum,
  pending,
  result,
  error,
  onClose,
  onConfirm,
  onRetry,
}: {
  decision: Decision;
  currentMomentum: number;
  pending: boolean;
  result?: SectActionResult;
  error?: string;
  onClose: () => void;
  onConfirm: () => void;
  onRetry: () => void;
}) {
  const remaining =
    decision.cost === null ? null : Math.max(0, currentMomentum - decision.cost);

  return (
    <div className="fixed inset-0 z-30 flex items-end justify-center bg-black/60 p-0 sm:items-center sm:p-5">
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="decision-title"
        className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-t-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:rounded-panel sm:p-7"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.16em] text-[var(--gold)]">Decision review</p>
            <h2 id="decision-title" className="mt-2 font-serif text-2xl">
              {decision.title}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close decision review"
            title="Close decision review"
            className="grid h-10 w-10 place-items-center rounded-full text-[var(--text-secondary)] hover:bg-[var(--surface-selected)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          <div className="rounded border border-[var(--border-strong)] p-4">
            <p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Momentum cost</p>
            <p className="mt-2 font-mono text-xl text-[var(--jade)]">
              {decision.cost === null ? "Not calculated" : `${decision.cost}%`}
            </p>
            {remaining !== null && (
              <p className="mt-1 text-xs text-[var(--text-secondary)]">
                {Math.round(currentMomentum)}% to {Math.round(remaining)}% remaining
              </p>
            )}
          </div>
          <div className="rounded border border-[var(--border-strong)] p-4">
            <p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">State</p>
            <p className="mt-2 text-sm text-[var(--text-primary)]">
              {decision.supported
                ? "Canonical action available"
                : "Review projection unavailable"}
            </p>
          </div>
        </div>

        <div className="mt-7 space-y-6">
          <div>
            <p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Expected outcomes</p>
            <ul className="mt-3 space-y-2">
              {decision.outcomes.map((outcome) => (
                <li className="flex gap-2 text-sm leading-6 text-[var(--text-secondary)]" key={outcome}>
                  <Check className="mt-1 h-4 w-4 shrink-0 text-[var(--jade)]" />
                  {outcome}
                </li>
              ))}
            </ul>
          </div>

          <div>
            <p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Risks and tradeoffs</p>
            <ul className="mt-3 space-y-2">
              {decision.risks.map((risk) => (
                <li className="flex gap-2 text-sm leading-6 text-[var(--text-secondary)]" key={risk}>
                  <AlertTriangle className="mt-1 h-4 w-4 shrink-0 text-[var(--gold)]" />
                  {risk}
                </li>
              ))}
            </ul>
          </div>

          <div>
            <p className="text-xs uppercase tracking-[0.14em] text-[var(--text-muted)]">Existing factions impacted</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {decision.factions.map((faction) => (
                <span
                  className="rounded-full border border-[var(--border-strong)] px-3 py-1.5 text-xs text-[var(--text-secondary)]"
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
            className="mt-6 rounded border border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.12)] p-3 text-sm leading-5 text-[var(--cinnabar)]"
          >
            {error}
          </p>
        )}

        {result && (
          <div
            role="status"
            className="mt-6 rounded border border-[rgba(118,170,152,0.35)] bg-[rgba(61,118,104,0.12)] p-4"
          >
            <p className="text-sm text-[var(--text-primary)]">Decision recorded.</p>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              Momentum {Math.round(result.momentum_before)}% to {Math.round(result.momentum_after)}%.
              The Chronicle will reflect committed results when available.
            </p>
          </div>
        )}

        <div className="mt-7 flex gap-3">
          <button
            type="button"
            onClick={onClose}
            className="h-11 flex-1 rounded border border-[var(--border-strong)] text-sm text-[var(--text-secondary)] hover:border-[var(--jade)]"
          >
            {result ? "Close" : "Cancel"}
          </button>
          {!result && (
            <>
              {error ? (
                <button
                  type="button"
                  onClick={onRetry}
                  disabled={pending}
                  className="h-11 flex-1 rounded bg-[var(--gold)] text-sm font-medium text-[var(--background)] hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {pending ? "Retrying..." : "Retry action"}
                </button>
              ) : (
                <button
                  type="button"
                  onClick={onConfirm}
                  disabled={
                    pending ||
                    !decision.supported ||
                    (decision.cost !== null && currentMomentum < decision.cost)
                  }
                  className="h-11 flex-1 rounded bg-[var(--jade-deep)] text-sm font-medium text-[var(--text-primary)] hover:bg-[var(--jade)] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {pending
                    ? "Recording..."
                    : decision.supported
                      ? "Confirm decision"
                      : "Not available yet"}
                </button>
              )}
            </>
          )}
        </div>
      </section>
    </div>
  );
}

export function DailyDecisionsScreen() {
  const queryClient = useQueryClient();
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const [selected, setSelected] = useState<Decision | null>(null);
  const [requestKey, setRequestKey] = useState("");
  const [result, setResult] = useState<SectActionResult>();
  const [error, setError] = useState("");
  const currentMomentum = sect?.momentum_current || 0;

  const mutation = useMutation({
    mutationFn: async ({ decision, key }: { decision: Decision; key: string }) =>
      executeSectAction({
        sectId: sect!.id,
        action: decision.family,
        idempotencyKey: key,
      }),
    onSuccess: (nextResult) => {
      setResult(nextResult);
      setError("");
      queryClient.invalidateQueries({ queryKey: queryKeys.player });
      queryClient.invalidateQueries({ queryKey: queryKeys.events(sect?.id) });
      queryClient.invalidateQueries({ queryKey: queryKeys.chronicles(sect?.id) });
      queryClient.invalidateQueries({ queryKey: queryKeys.notifications });
      queryClient.invalidateQueries({ queryKey: queryKeys.evolution(sect?.id) });
    },
    onError: (mutationError) => {
      const nextError =
        mutationError instanceof Error && mutationError.message
          ? mutationError.message
          : "The decision was not committed. No Momentum was spent.";
      setError(nextError);
      setResult(undefined);
    },
  });

  function makeRequestKey(decision: Decision) {
    return globalThis.crypto?.randomUUID?.() || `${Date.now()}-${decision.id}`;
  }

  function openDecision(decision: Decision) {
    setSelected(decision);
    setRequestKey(makeRequestKey(decision));
    setResult(undefined);
    setError("");
  }

  function closeDecision() {
    if (!mutation.isPending) {
      setSelected(null);
    }
  }

  return (
    <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12">
      <div className="mx-auto max-w-5xl">
        <a
          href="/"
          className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ChevronLeft className="h-4 w-4" /> Today
        </a>

        <header className="mb-8">
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Sect attention</p>
          <h1 className="mt-2 font-serif text-3xl sm:text-4xl">Daily Decisions</h1>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
            Every decision gives one part of the sect more attention. Review the tradeoff before
            you commit its history.
          </p>
        </header>

        <MomentumHeader current={currentMomentum} />

        <section className="mt-8 grid gap-4 md:grid-cols-2">
          {decisions.map((decision) => (
            <DecisionCard decision={decision} onSelect={openDecision} key={decision.id} />
          ))}
        </section>
      </div>

      {selected && (
        <DecisionSheet
          decision={selected}
          currentMomentum={currentMomentum}
          pending={mutation.isPending}
          result={result}
          error={error}
          onClose={closeDecision}
          onConfirm={() => {
            const nextKey = makeRequestKey(selected);
            setRequestKey(nextKey);
            setError("");
            mutation.mutate({ decision: selected, key: nextKey });
          }}
          onRetry={() => {
            const nextKey = makeRequestKey(selected);
            setRequestKey(nextKey);
            setError("");
            mutation.mutate({ decision: selected, key: nextKey });
          }}
        />
      )}
    </main>
  );
}

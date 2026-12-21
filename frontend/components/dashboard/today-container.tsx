"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  ChevronRight,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { NewPlayerGuide } from "@/components/onboarding/new-player-guide";
import { InteractiveNarrative } from "@/components/chronicles/interactive-narrative";
import { ChronicleSection } from "@/components/chronicles/chronicle-section";
import { StoryStatus } from "@/components/chronicles/story-status";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import {
  useAgents,
  useActiveSectActions,
  useChronicles,
  mutationMessage,
  useEvents,
  useCompleteArrivalLetter,
  useExecuteSectAction,
  useNotifications,
  useNotificationSummary,
  usePlayer,
  useRelationshipHistory,
  useSectCulture,
  useSectEvolution,
} from "@/lib/hooks";
import { useOnlineStatus } from "@/lib/use-online-status";
import type { Agent, Chronicle, SectActionResult } from "@/lib/types";
import { canReveal, getSectDay, type MilestoneState } from "@/lib/early-game";
import { dedupeRelationshipHistory, deriveAgentVignette, deriveRelationshipMeaning } from "@/lib/agent-identity";
import {
  deriveKeyRole,
  eventText,
  getTodayViewModel,
  titleCase,
  type TodayViewModel,
} from "@/components/dashboard/today-view-model";

function Situation({
  viewModel,
  chronicle,
  chronicleHasData,
  chronicleLoading,
  chronicleError,
  onRetryChronicle,
  isOnline,
  result,
  agents,
  sect,
}: {
  viewModel: TodayViewModel;
  chronicle?: Chronicle;
  chronicleHasData: boolean;
  chronicleLoading: boolean;
  chronicleError: boolean;
  onRetryChronicle: () => void;
  isOnline: boolean;
  result?: SectActionResult;
  agents: Agent[];
  sect?: { name?: string };
}) {
  const whatChanged = result?.what_changed || eventText(viewModel.currentEvent, "what_changed") || result?.consequence || viewModel.eventConsequence;
  const whoChanged = result?.who_changed || eventText(viewModel.currentEvent, "who_changed");
  const whyItMatters = result?.why_it_matters || eventText(viewModel.currentEvent, "why_it_matters");
  const whatHappensNext = result?.what_happens_next || eventText(viewModel.currentEvent, "what_happens_next") || viewModel.eventQuestion;
  const actorReaction = result?.actor_reaction || eventText(viewModel.currentEvent, "actor_reaction");
  const witnessReaction = result?.witness_reaction || eventText(viewModel.currentEvent, "witness_reaction");
  const socialPressure = result?.social_pressure || eventText(viewModel.currentEvent, "social_pressure");
  const futureHook = result?.future_hook || eventText(viewModel.currentEvent, "future_hook");

  return (
    <ChronicleSection eyebrow="The Situation Now" title="What happened today?">
      {chronicleError && <AsyncStateNotice kind={chronicleHasData ? "stale" : isOnline ? "error" : "offline"} message={chronicleHasData ? "Chronicle refresh failed; keeping the cached response." : isOnline ? "Chronicle prose could not be loaded." : "Chronicle prose is not available offline."} onRetry={isOnline ? onRetryChronicle : undefined} retryLabel="Retry Chronicle" />}
      <article className="border-l-2 border-[var(--gold)] pl-5 sm:pl-7">
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <StoryStatus label={result ? "Choice recorded" : viewModel.responseOptions.length ? "Response needed" : "Account recorded"} tone={result ? "positive" : "neutral"} />
          {result?.consequence && <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--jade)]">Entered into the founding record</span>}
        </div>
        <p className="mt-3 max-w-3xl font-serif text-lg leading-8 text-[var(--text-primary)]">
          {viewModel.eventScene || viewModel.eventTension || chronicle?.narrative || (chronicleError
            ? "Chronicle prose could not be loaded."
            : chronicleLoading
              ? "Loading Chronicle prose…"
              : "No Chronicle prose is recorded for this entry yet.")}
        </p>
        {result?.consequence && <p className="mt-2 text-[10px] font-mono uppercase tracking-wider text-[var(--jade)]">Freshly entered into the founding record</p>}
        {!result && viewModel.eventTension && viewModel.eventTension !== viewModel.eventScene && (
          <p className="mt-3 max-w-3xl text-sm leading-6 text-[var(--text-secondary)]">{viewModel.eventTension}</p>
        )}
        {result?.consequence && <p className="mt-3 max-w-3xl text-sm leading-6 text-[var(--text-primary)]">{result.consequence}</p>}
        {!result && viewModel.eventQuestion && (
          <p className="mt-4 max-w-3xl border-l-2 border-[var(--gold)] pl-4 text-sm leading-6 text-[var(--text-secondary)]">
            <span className="font-semibold text-[var(--gold)]">Still unresolved:</span> {viewModel.eventQuestion}
          </p>
        )}
        {(whatChanged || whyItMatters || whatHappensNext || actorReaction || witnessReaction || socialPressure || futureHook) && (
          <details className="mt-4 border-t border-[var(--border-subtle)] pt-3">
            <summary className="min-h-10 cursor-pointer text-xs font-semibold text-[var(--jade)]">More from this account</summary>
            <div className="space-y-3 pb-2 pt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
              {whatChanged && <p><span className="font-semibold text-[var(--text-primary)]">What changed:</span> {whatChanged}</p>}
              {whyItMatters && <p><span className="font-semibold text-[var(--text-primary)]">Why it matters:</span> {whyItMatters}</p>}
              {whatHappensNext && <p><span className="font-semibold text-[var(--text-primary)]">What happens next:</span> {whatHappensNext}</p>}
              {actorReaction && <p><span className="font-semibold text-[var(--text-primary)]">Actor:</span> {actorReaction}</p>}
              {witnessReaction && <p><span className="font-semibold text-[var(--text-primary)]">Witness:</span> {witnessReaction}</p>}
              {socialPressure && <p><span className="font-semibold text-[var(--text-primary)]">Social pressure:</span> {socialPressure}</p>}
              {futureHook && <p><span className="font-semibold text-[var(--text-primary)]">Future pressure:</span> {futureHook}</p>}
            </div>
          </details>
        )}
        {chronicle?.narrative && (
          <details className="mt-4 border-t border-[var(--border-subtle)] pt-3" data-testid="today-chronicle-disclosure">
            <summary className="flex min-h-10 cursor-pointer list-none flex-wrap items-center justify-between gap-2 text-xs font-semibold text-[var(--jade)] [&::-webkit-details-marker]:hidden">
              <span>Read today&apos;s Chronicle</span>
              <StoryStatus
                label={chronicle.generation_mode === "llm" && chronicle.used_fallback === false
                  ? "Storyteller-rendered"
                  : chronicle.used_fallback === true || chronicle.generation_mode?.startsWith("deterministic")
                    ? "Deterministic account"
                    : "Recorded account"}
                tone="neutral"
              />
            </summary>
            <div className="mt-3 border-l-2 border-[var(--gold)] pl-4 font-serif text-sm leading-7 text-[var(--text-secondary)]">
              <InteractiveNarrative text={chronicle.narrative} agents={agents} sectName={sect?.name} />
            </div>
          </details>
        )}

        <Link href="/chronicles" className="mt-4 inline-flex min-h-11 items-center text-sm font-semibold text-[var(--jade)] hover:underline">
          Read the full chronicle <ChevronRight className="ml-1 h-4 w-4" />
        </Link>
      </article>
    </ChronicleSection>
  );
}

export function ArrivalLetter({
  sectName,
  agents,
  onEnter,
  isOnline,
  pending,
  error,
}: {
  sectName?: string;
  agents: Agent[];
  onEnter: () => void;
  isOnline: boolean;
  pending: boolean;
  error: string;
}) {
  const foundingCast = [...agents]
    .sort((left, right) => {
      const order = (agent: Agent) => Number(
        (agent.traits || []).find((trait) => Number.isInteger(trait.founding_order))?.founding_order ?? Number.MAX_SAFE_INTEGER,
      );
      return order(left) - order(right) || left.name.localeCompare(right.name);
    })
    .slice(0, 5);

  return (
    <section className="ink-surface mb-8 border border-[rgba(217,160,91,0.4)] bg-[linear-gradient(145deg,rgba(29,25,19,0.98),rgba(20,26,28,0.98))] p-6 shadow-lg sm:p-8">
      <div className="max-w-3xl">
        <p className="text-[10px] font-mono uppercase tracking-[0.2em] text-[var(--gold)]">Arrival Letter</p>
        <h2 className="mt-3 font-serif text-3xl font-bold leading-tight text-[var(--text-primary)]">Your sect has a roof, a gate, and five names.</h2>
        <p className="mt-4 font-serif text-base leading-7 text-[var(--text-secondary)]">
          {sectName || "This young sect"} is still entering its first record. Its people and their choices will determine what the chronicle can say next.
        </p>
      </div>

      <div className="mt-7 grid gap-3 sm:grid-cols-2">
        {foundingCast.map((agent) => {
          const vignette = deriveAgentVignette(agent);
          return (
            <div key={agent.id} className="border-t border-[var(--border-subtle)] pt-3">
              <div className="flex items-center justify-between">
                <p className="font-serif text-lg font-semibold text-[var(--text-primary)]">{agent.name}</p>
                <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--gold)]">{vignette.title}</span>
              </div>
              <p className="mt-1 text-xs leading-5 text-[var(--text-secondary)]">
                {vignette.dilemma || "No personal history has entered the record yet."}
              </p>
              {vignette.openingLine && (
                <p className="mt-1.5 font-serif text-[11px] italic text-[var(--text-muted)]">&ldquo;{vignette.openingLine}&rdquo;</p>
              )}
            </div>
          );
        })}
      </div>

      <div className="mt-7 flex flex-col gap-4 border-t border-[var(--border-subtle)] pt-5 sm:flex-row sm:items-center sm:justify-between">
        <p className="max-w-xl text-sm leading-6 text-[var(--text-muted)]">The first situation is waiting for your attention. Today, you will listen before you lead.</p>
        <div className="flex shrink-0 flex-col items-start gap-2 sm:items-end">
          {error && <AsyncStateNotice kind="error" message={error} />}
          {!isOnline && <AsyncStateNotice kind="offline" message="Arrival cannot be recorded offline. Reconnect before entering Today." />}
          <button type="button" onClick={onEnter} disabled={pending || !isOnline} aria-busy={pending || undefined} className="min-h-11 rounded-md bg-[var(--gold)] px-5 text-sm font-semibold text-[var(--background)] hover:bg-[#e5ae6c] disabled:cursor-not-allowed disabled:opacity-60">
            {pending ? "Recording arrival…" : error ? "Retry arrival completion" : "Enter Today"}
          </button>
        </div>
      </div>
    </section>
  );
}

export function PeoplePresent({ peopleToday, hasCanonicalPeople }: { peopleToday: Agent[]; hasCanonicalPeople: boolean }) {
  return (
    <ChronicleSection
      eyebrow={hasCanonicalPeople ? "People in today's account" : "Founding Circle"}
      title="Those Present"
      action={<Link href="/agents" className="text-sm font-semibold text-[var(--jade)] hover:underline">Meet everyone</Link>}
    >
      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {peopleToday.map((agent) => (
          <Link key={agent.id} href={`/agents/${agent.id}`} className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 hover:border-[var(--jade)] transition-all shadow-sm">
            <p className="font-serif text-base font-semibold text-[var(--text-primary)]">{agent.name}</p>
            <p className="mt-1 text-xs text-[var(--gold)] font-medium">{deriveKeyRole(agent).title}</p>
            <p className="mt-2 text-xs leading-5 text-[var(--text-muted)]">{hasCanonicalPeople ? "Named in the account of today." : "One of the people beginning this story with you."}</p>
          </Link>
        ))}
      </div>
    </ChronicleSection>
  );
}

export function Response({
  viewModel,
  chosenAgent,
  responseKind,
  setChosenAgent,
  setResponseKind,
  responseOptions,
  mutationPending,
  mutationError,
  isOnline,
  onCommit,
}: {
  viewModel: TodayViewModel;
  chosenAgent?: Agent;
  responseKind: string;
  setChosenAgent: (agent: Agent) => void;
  setResponseKind: (kind: string) => void;
  responseOptions: { kind: string; label: string; description: string }[];
  mutationPending: boolean;
  mutationError?: string;
  isOnline: boolean;
  onCommit: () => void;
}) {
  const isFoundingSituation = Boolean(viewModel.foundingSituationRootEventId);
  const responseAgent = isFoundingSituation
    ? viewModel.peopleToday.find((agent) => agent.id === viewModel.foundingSituationClaimantId)
    : chosenAgent;
  const canRespond = Boolean(responseAgent);
  const responsePeople = isFoundingSituation
    ? viewModel.peopleToday.filter((agent) => agent.id === viewModel.foundingSituationClaimantId)
    : viewModel.peopleToday.filter((agent) => !deriveKeyRole(agent).isElder).slice(0, 3);

  return (
    <div className="space-y-5">
      {!isOnline && <AsyncStateNotice kind="offline" message="Today responses cannot be recorded offline. Reconnect before submitting." />}
      <div>
        <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)] mb-3">
          {isFoundingSituation
            ? "Correction raised by"
            : responseOptions.length
              ? "Who will you stand with?"
              : "Select Disciple to Train"}
        </p>
        {!isFoundingSituation && <div className="grid gap-3 sm:grid-cols-3">
          {responsePeople.map((agent) => {
            const isSelected = responseAgent?.id === agent.id;
            const vignette = deriveAgentVignette(agent);
            return (
              <button
                key={agent.id}
                type="button"
                onClick={() => setChosenAgent(agent)}
                className={`min-h-20 rounded-xl border p-4 text-left transition-all ${
                  isSelected
                    ? "border-[var(--gold)] bg-[rgba(217,160,91,0.15)] ring-1 ring-[var(--gold)] shadow-md"
                    : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--border-strong)]"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-serif font-bold text-[var(--text-primary)] block">{agent.name}</span>
                  <span className="text-[10px] font-mono text-[var(--gold)]">{vignette.title}</span>
                </div>
                <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)] line-clamp-2">
                  {vignette.dilemma}
                </p>
                <span className="mt-2 block text-xs font-semibold text-[var(--jade)]">
                  {isSelected ? "✓ Selected Disciple" : "Select this disciple"}
                </span>
              </button>
            );
          })}
        </div>}
        {isFoundingSituation && responseAgent && (
          <p className="text-sm font-semibold text-[var(--text-primary)]">{responseAgent.name}</p>
        )}
      </div>

      {responseOptions.length > 0 && (
        <div className="border-t border-[var(--border-subtle)] pt-5">
          <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)] mb-3">
            {isFoundingSituation ? "How should the record handle the correction?" : "How will you respond?"}
          </p>
          <div className="grid gap-3 sm:grid-cols-3">
            {responseOptions.map(({ kind, label, description }) => {
              const isSelected = responseKind === kind;
              return (
                <button
                  key={kind}
                  type="button"
                  onClick={() => setResponseKind(kind)}
                  className={`min-h-20 rounded-xl border p-4 text-left transition-all ${
                    isSelected
                      ? "border-[var(--jade)] bg-[rgba(118,170,152,0.15)] ring-1 ring-[var(--jade)] shadow-md"
                      : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--border-strong)]"
                  }`}
                >
                  <span className="font-serif font-bold text-[var(--text-primary)] block">{label}</span>
                  <span className="mt-1 block text-xs leading-5 text-[var(--text-muted)]">{description}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      <div className="flex flex-col gap-4 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:flex-row sm:items-end sm:justify-between shadow-sm">
        <div className="space-y-1 text-xs">
          <p><span className="text-[var(--text-muted)]">Expected return:</span> immediate consequence</p>
          <p>
            <span className="text-[var(--text-muted)]">Focus:</span> {isFoundingSituation ? "preserving what was said without deciding what is true" : responseAgent ? `${responseAgent.name} • ${deriveAgentVignette(responseAgent).dilemma}` : "the chosen disciple's martial cultivation"}
          </p>
        </div>
        <button
          type="button"
          onClick={onCommit}
          disabled={!isOnline || !canRespond || mutationPending}
          className="min-h-11 rounded-lg bg-[var(--jade)] px-6 text-xs font-bold text-white shadow-lg hover:bg-[#5f8f80] active:scale-95 disabled:opacity-50 transition-all"
        >
          {mutationPending
            ? "Recording your response..."
            : isFoundingSituation
              ? "Record this decision"
              : responseOptions.length > 0
              ? `Respond to ${responseAgent?.name || "the situation"}`
              : `Train ${responseAgent?.name || "Disciple"}`}
        </button>
      </div>

      {mutationError && <p role="alert" className="mt-3 text-sm text-[var(--cinnabar)]">{mutationError}</p>}
    </div>
  );
}

export function Consequence({
  result,
  selectedAgent,
  relationshipHistory,
  agents,
  viewModel,
  setResult,
}: {
  result: SectActionResult;
  selectedAgent?: Agent;
  relationshipHistory: ReturnType<typeof useRelationshipHistory>;
  agents: Agent[];
  viewModel: TodayViewModel;
  setResult: (result?: SectActionResult) => void;
}) {
  const committedRelationshipChange = result?.relationship_event_id
    ? (relationshipHistory.data || []).find((item) => item.relationship_event_id === result.relationship_event_id)
    : undefined;
  const relationshipCounterpart = committedRelationshipChange
    ? agents.find((agent) =>
        agent.id === (committedRelationshipChange.source_agent_id === result?.target_agent_id
          ? committedRelationshipChange.target_agent_id
          : committedRelationshipChange.source_agent_id),
      )
    : undefined;
  const relationshipHighlights = React.useMemo(
    () =>
      dedupeRelationshipHistory(relationshipHistory.data || [])
        .filter((item) => item.delta !== 0)
        .slice(0, 3)
        .map((item) => ({
          ...item,
          sourceName: agents.find((agent) => agent.id === item.source_agent_id)?.name || "A cultivator",
          targetName: agents.find((agent) => agent.id === item.target_agent_id)?.name || "another cultivator",
        })),
    [agents, relationshipHistory.data],
  );
  const whatChanged = result?.what_changed || eventText(viewModel.currentEvent, "what_changed");
  const whyItMatters = result?.why_it_matters || eventText(viewModel.currentEvent, "why_it_matters");
  const whatHappensNext = result?.what_happens_next || eventText(viewModel.currentEvent, "what_happens_next") || viewModel.eventQuestion;
  const actorReaction = result?.actor_reaction || eventText(viewModel.currentEvent, "actor_reaction");
  const witnessReaction = result?.witness_reaction || eventText(viewModel.currentEvent, "witness_reaction");
  const socialPressure = result?.social_pressure || eventText(viewModel.currentEvent, "social_pressure");
  const futureHook = result?.future_hook || eventText(viewModel.currentEvent, "future_hook");

  return (
    <div className="rounded-2xl border border-[var(--jade)] bg-[rgba(118,170,152,0.1)] p-6 shadow-xl space-y-4">
      <div className="flex items-center gap-2 text-[var(--jade)]">
        <Sparkles className="h-5 w-5" />
        <h3 className="font-serif text-lg font-bold text-[var(--text-primary)]">Chapter {viewModel.foundingChapter} Consequence</h3>
      </div>
      <p className="text-sm leading-relaxed text-[var(--text-primary)]">{result.consequence || "The canonical outcome has been recorded."}</p>
      {witnessReaction && (
        <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--gold)]">Witness reaction:</span> {witnessReaction}
        </p>
      )}
      {actorReaction && (
        <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--jade)]">Actor reaction:</span> {actorReaction}
        </p>
      )}
      {whyItMatters && (
        <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--jade)]">Why it matters:</span> {whyItMatters}
        </p>
      )}
      {socialPressure && (
        <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--gold)]">Social pressure:</span> {socialPressure}
        </p>
      )}
      {futureHook && (
        <p className="rounded-lg border border-[var(--jade)] bg-[rgba(118,170,152,0.08)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--jade)]">Future pressure:</span> {futureHook}
        </p>
      )}
      {result.relationship_event_id && (
        <section aria-label="Relationship status" className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
          {committedRelationshipChange ? (
            <>
              {(() => {
                const meaning = deriveRelationshipMeaning(committedRelationshipChange);
                return (
                  <>
                    <StoryStatus label={meaning.directionLabel} tone={meaning.directionTone === "negative" ? "caution" : meaning.directionTone} />
                    <p className="mt-2 font-serif text-sm font-semibold text-[var(--text-primary)]">
                      {agents.find((agent) => agent.id === committedRelationshipChange.source_agent_id)?.name || "A cultivator"}
                      <span className="mx-2 text-[var(--text-muted)]" aria-hidden="true">↔</span>
                      {relationshipCounterpart?.name || "another cultivator"}
                    </p>
                    <p className="mt-1 text-xs text-[var(--text-secondary)]">
                      {titleCase(committedRelationshipChange.old_type)}
                      <ChevronRight className="mx-1 inline h-3 w-3" aria-hidden="true" />
                      {titleCase(committedRelationshipChange.new_type)}
                    </p>
                    <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
                      {committedRelationshipChange.story_hook || meaning.meaningText}
                    </p>
                    <Link href={`/story-chains/${committedRelationshipChange.relationship_event_id}`} className="mt-2 inline-flex min-h-10 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline">
                      <span>Read why it changed</span>
                      <ChevronRight className="h-3.5 w-3.5" />
                    </Link>
                  </>
                );
              })()}
            </>
          ) : (
            <>
              <StoryStatus label="Relationship moment recorded" tone="neutral" />
              <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
                {relationshipHistory.isPending
                  ? "The relationship record is still updating."
                  : relationshipHistory.isError
                    ? "The relationship record could not be refreshed."
                    : result.relationship_consequence || "The source event is recorded; no relationship transition is available to show."}
              </p>
              {relationshipHistory.isError && (
                <button type="button" onClick={() => void relationshipHistory.refetch()} className="mt-1 inline-flex min-h-10 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline">
                  <span>Retry relationships</span>
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              )}
              <Link href={`/story-chains/${result.relationship_event_id}`} className="mt-2 inline-flex min-h-10 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline">
                <span>Read the recorded event</span>
                <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </>
          )}
        </section>
      )}
      {whatChanged && <p className="mt-1 text-xs text-[var(--text-secondary)]"><span className="font-semibold text-[var(--text-primary)]">What changed:</span> {whatChanged}</p>}
      {result.relationship_consequence && !result.relationship_event_id && (
        <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs text-[var(--gold)] font-medium">
          {result.relationship_consequence}
        </p>
      )}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-[var(--border-subtle)]">
        <Link href={`/agents/${selectedAgent?.id}`} className="inline-flex min-h-10 items-center gap-1.5 text-xs font-semibold text-[var(--jade)] hover:underline">
          <span>Inspect {selectedAgent?.name}&apos;s Dossier</span>
          <ChevronRight className="h-3.5 w-3.5" />
        </Link>
        <button
          type="button"
          onClick={() => setResult(undefined)}
          className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-[var(--jade)] px-6 py-2.5 text-xs font-bold text-white shadow-lg hover:bg-[#5f8f80] active:scale-95 transition-all"
        >
          <span>Proceed to Chapter {Math.min(6, viewModel.foundingChapter + 1)} →</span>
        </button>
      </div>

      {relationshipHighlights.length > 0 && (
        <section className="border-t border-[var(--border-subtle)] pt-7">
          <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Who changed today</p>
          <h2 className="mt-2 font-serif text-2xl font-bold">The first bonds have shifted</h2>
          <div className="mt-4 grid gap-3 md:grid-cols-3">
            {relationshipHighlights.map((item) => {
              const meaning = deriveRelationshipMeaning(item);
              return (
                <div key={item.id} className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 shadow-sm space-y-2">
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[var(--jade)]">{item.sourceName} × {item.targetName}</p>
                    <span className={`text-[10px] font-mono font-semibold ${
                      meaning.directionTone === "positive"
                        ? "text-[var(--jade)]"
                        : meaning.directionTone === "negative"
                          ? "text-[var(--cinnabar)]"
                          : "text-[var(--gold)]"
                    }`}>
                      {meaning.directionLabel}
                    </span>
                  </div>
                  <p className="font-serif text-base font-semibold text-[var(--text-primary)]">{item.old_type} → {item.new_type}</p>
                  <p className="text-xs leading-5 text-[var(--text-secondary)]">{meaning.meaningText}</p>
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}

export function TodayContainer({
  sect,
  milestoneState,
  agents,
  chronicle,
  chronicleHasData,
  events,
  arrivalLetterCompletedAt,
  chronicleLoading,
  chronicleError,
  onRetryChronicle,
}: {
  sect: NonNullable<ReturnType<typeof usePlayer>["data"]>["sects"][number] | undefined;
  milestoneState: MilestoneState;
  agents: Agent[];
  chronicle?: Chronicle;
  chronicleHasData: boolean;
  events: { id: string; event_type: string; occurred_at: string; context?: Record<string, unknown>; participants?: { agent_id: string; role: string }[] }[];
  arrivalLetterCompletedAt?: string | null;
  chronicleLoading: boolean;
  chronicleError: boolean;
  onRetryChronicle: () => void;
}) {
  const isOnline = useOnlineStatus();
  const [arrivalError, setArrivalError] = React.useState("");
  const [arrivalCompletionConfirmed, setArrivalCompletionConfirmed] = React.useState(false);
  const [chosenAgent, setChosenAgent] = React.useState<Agent | undefined>(
    agents.find((agent) => !deriveKeyRole(agent).isElder) || agents[0],
  );
  const [selectedResponseKind, setSelectedResponseKind] = React.useState("stay_with_them");
  const [result, setResult] = React.useState<SectActionResult>();
  const [error, setError] = React.useState("");
  const actionAttempt = React.useRef<{ fingerprint: string; idempotencyKey: string } | null>(null);
  const mutation = useExecuteSectAction(sect?.id);
  const arrivalMutation = useCompleteArrivalLetter();
  const arrivalIdempotencyKey = React.useRef<string | null>(null);
  const relationshipHistory = useRelationshipHistory(sect?.id);
  const foundingSituationsEnabled = process.env.NEXT_PUBLIC_STORY_ISSUES_ENABLED === "true";
  const viewModel = React.useMemo(
    () => {
      const model = getTodayViewModel({ agents, events, foundingSituationsEnabled });
      if (sect?.founding_responses_completed == null) return model;
      const completed = sect.founding_responses_completed;
      return { ...model, completedFoundingActions: completed, foundingChapter: Math.min(6, completed + 1) };
    },
    [agents, events, foundingSituationsEnabled, sect?.founding_responses_completed],
  );

  const responseOptions = viewModel.responseOptions;
  const responseKind = responseOptions.some((option) => option.kind === selectedResponseKind)
    ? selectedResponseKind
    : responseOptions[0]?.kind || selectedResponseKind;
  const arrivalComplete = Boolean(arrivalLetterCompletedAt || arrivalCompletionConfirmed);

  function enterToday() {
    if (!isOnline) return;
    setArrivalError("");
    arrivalIdempotencyKey.current ||= globalThis.crypto?.randomUUID?.() || `${Date.now()}-arrival-letter`;
    arrivalMutation.mutate(arrivalIdempotencyKey.current, {
      onSuccess: () => {
        arrivalIdempotencyKey.current = null;
        setArrivalCompletionConfirmed(true);
      },
      onError: (nextError) => setArrivalError(mutationMessage(nextError)),
    });
  }

  function supportChosenAgent() {
    if (!isOnline) return;
    if (!arrivalComplete) return;
    const responseAgent = viewModel.foundingSituationClaimantId
      ? agents.find((agent) => agent.id === viewModel.foundingSituationClaimantId)
      : chosenAgent;
    if (!responseAgent) return;
    setError("");
    const action = viewModel.foundingSituationRootEventId ? "founding_response" : "train_disciple";
    const fingerprint = JSON.stringify({ action, sectId: sect?.id, targetAgentId: responseAgent.id, responseKind, rootEventId: viewModel.foundingSituationRootEventId });
    if (!actionAttempt.current || actionAttempt.current.fingerprint !== fingerprint) {
      actionAttempt.current = {
        fingerprint,
        idempotencyKey: globalThis.crypto?.randomUUID?.() || `${Date.now()}-founding-mission`,
      };
    }
    mutation.mutate(
      { action, targetAgentId: responseAgent.id, responseKind, foundingSituationRootEventId: viewModel.foundingSituationRootEventId, idempotencyKey: actionAttempt.current.idempotencyKey },
      {
        onSuccess: (nextResult) => {
          actionAttempt.current = null;
          setChosenAgent(responseAgent);
          setResult(nextResult);
        },
        onError: (nextError) => setError(mutationMessage(nextError)),
      },
    );
  }

  if (!arrivalComplete) {
    return (
      <AppShell headerTitle={sect?.name || "The Founding Chapter"} headerSubtitle="Today">
        <div className="mx-auto max-w-4xl">
          <ArrivalLetter sectName={sect?.name} agents={agents} onEnter={enterToday} isOnline={isOnline} pending={arrivalMutation.isPending} error={arrivalError} />
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell headerTitle={sect?.name || "The Founding Chapter"} headerSubtitle="Today">
      <div className="space-y-8">
        <header className="border-b border-[var(--border-strong)] pb-6">
          <p className="text-[10px] font-mono uppercase tracking-[0.2em] text-[var(--gold)]">
            Dawn {getSectDay(sect)} · Founding Year
          </p>
          <h1 className="mt-2 max-w-3xl font-serif text-3xl font-bold leading-tight sm:text-4xl text-[var(--text-primary)]">
            Chronicle of the Day
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
            The founding record is still being written. Read the situation, meet the people inside it, and decide what this young sect carries forward.
          </p>
        </header>

        <NewPlayerGuide sectName={sect?.name} hasChronicle={Boolean(chronicle)}
          milestoneState={milestoneState} />
        <CultureVoiceNote sectId={sect?.id} />
        <PendingSectActions sectId={sect?.id} />

          <Situation viewModel={viewModel} chronicle={chronicle} chronicleHasData={chronicleHasData} chronicleLoading={chronicleLoading} chronicleError={chronicleError} onRetryChronicle={onRetryChronicle} isOnline={isOnline} result={result} agents={agents} sect={sect} />
        <PeoplePresent peopleToday={viewModel.peopleToday} hasCanonicalPeople={viewModel.hasCanonicalPeople} />

        <ChronicleSection id="today-response" eyebrow={responseOptions.length ? "Your response" : "One Decision"} title={result ? "The consequence is recorded" : viewModel.foundingSituationRootEventId ? "A disputed account" : responseOptions.length ? "A moment between people" : "What do you do?"} className="border-t border-[var(--border-subtle)] pt-7">
          <div>
            <span className="rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
              Founding Chapter {viewModel.foundingChapter}/6
            </span>
            <h3 className="mt-2 font-serif text-2xl font-bold text-[var(--text-primary)]">
              {result
                ? "Chapter Consequence Recorded"
                : viewModel.foundingSituationRootEventId
                  ? "Choose how to handle the account"
                  : responseOptions.length
                    ? "Choose who to respond to"
                    : "Choose Disciple to Train"}
            </h3>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
              {result
                ? result.action === "founding_response"
                  ? `${result.consequence || "Your response is recorded."} Proceed to the next chapter to continue the founding journey.`
                  : "Your guidance has settled into the sect's living memory. Proceed to the next chapter to advance the founding journey."
                : viewModel.eventConsequence || viewModel.eventSummary || (responseOptions.length ? "Choose how to respond to the people in this scene." : viewModel.eventScene || "Select a disciple to guide in martial practice and let the next chapter of your history begin.")}
            </p>
          </div>

          {result ? (
            <Consequence result={result} selectedAgent={chosenAgent} relationshipHistory={relationshipHistory} agents={agents} viewModel={viewModel} setResult={setResult} />
          ) : (
            <Response
              viewModel={viewModel}
              chosenAgent={chosenAgent}
              responseKind={responseKind}
              setChosenAgent={setChosenAgent}
              setResponseKind={setSelectedResponseKind}
              responseOptions={responseOptions}
              mutationPending={mutation.isPending}
              mutationError={error}
              isOnline={isOnline}
              onCommit={supportChosenAgent}
            />
          )}

          {relationshipHistory.data && relationshipHistory.data.length > 0 && (
            <section className="border-t border-[var(--border-subtle)] pt-7">
              <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Who changed today</p>
              <h2 className="mt-2 font-serif text-2xl font-bold">The first bonds have shifted</h2>
              <div className="mt-4 grid gap-3 md:grid-cols-3">
                {dedupeRelationshipHistory(relationshipHistory.data || [])
                  .filter((item) => item.delta !== 0)
                  .slice(0, 3)
                  .map((item) => {
                    const meaning = deriveRelationshipMeaning(item);
                    return (
                      <div key={item.id} className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 shadow-sm space-y-2">
                        <div className="flex items-center justify-between">
                          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[var(--jade)]">
                            {agents.find((agent) => agent.id === item.source_agent_id)?.name || "A cultivator"} × {agents.find((agent) => agent.id === item.target_agent_id)?.name || "another cultivator"}
                          </p>
                          <span className={`text-[10px] font-mono font-semibold ${
                            meaning.directionTone === "positive"
                              ? "text-[var(--jade)]"
                              : meaning.directionTone === "negative"
                                ? "text-[var(--cinnabar)]"
                                : "text-[var(--gold)]"
                          }`}>
                            {meaning.directionLabel}
                          </span>
                        </div>
                        <p className="font-serif text-base font-semibold text-[var(--text-primary)]">{item.old_type} → {item.new_type}</p>
                        <p className="text-xs leading-5 text-[var(--text-secondary)]">{meaning.meaningText}</p>
                      </div>
                    );
                  })}
              </div>
            </section>
          )}
        </ChronicleSection>

        <section className="border-t border-[var(--border-subtle)] pt-6">
          <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)]">Founding Chapter {viewModel.foundingChapter}/6</p>
          <p className="mt-2 text-sm text-[var(--text-secondary)]">
            {result
              ? "The first response has entered the founding record. Return when the next canonical scene appears."
              : "Meet the elder"} <span className="text-[var(--text-primary)]">•</span> Listen to one disciple <span className="text-[var(--text-primary)]">•</span> Let the first day settle
          </p>
        </section>
      </div>
    </AppShell>
  );
}

export function PendingSectActions({ sectId }: { sectId?: string }) {
  const actions = useActiveSectActions(sectId);
  const isOnline = useOnlineStatus();

  if (actions.isPending && !actions.data) {
    return <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading scheduled sect actions…" : "Scheduled sect actions may be unavailable offline unless already cached."} />;
  }
  const errorNotice = actions.isError ? <AsyncStateNotice kind={actions.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={actions.data !== undefined ? "Scheduled action refresh failed; cached results are unchanged." : isOnline ? "Scheduled sect actions could not be loaded." : "Scheduled sect actions are not available offline."} onRetry={isOnline ? () => void actions.refetch() : undefined} retryLabel="Retry scheduled actions" /> : null;
  const pending = actions.data ?? [];
  if (!pending.length) return errorNotice;

  return (
    <>
    {errorNotice}
    <section aria-labelledby="pending-sect-actions" className="border-y border-[var(--border-subtle)] py-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="pending-sect-actions" className="font-serif text-lg font-semibold text-[var(--text-primary)]">Sect actions in progress</h2>
        <span className="text-xs text-[var(--text-muted)]">Return times are supplied by the server</span>
      </div>
      <ul className="mt-3 divide-y divide-[var(--border-subtle)]">
        {pending.map((action) => (
          <li key={action.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
            <div>
              <p className="text-sm font-medium capitalize text-[var(--text-primary)]">{action.action.replaceAll("_", " ")}</p>
              <p className="mt-1 text-xs text-[var(--text-secondary)]">{action.consequence || "The action is committed and awaiting its recorded return."}</p>
            </div>
            <div className="text-right">
              <p className="text-xs font-semibold text-[var(--gold)]">{action.status === "committed" ? "Committed · pending" : action.status.replaceAll("_", " ")}</p>
              <time dateTime={action.expected_return_at} className="mt-1 block font-mono text-xs text-[var(--text-muted)]">
                Expected {new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(action.expected_return_at))}
              </time>
            </div>
          </li>
        ))}
      </ul>
    </section>
    </>
  );
}

export function CultureVoiceNote({ sectId }: { sectId?: string }) {
  const culture = useSectCulture(sectId);
  if (!sectId || (culture.isPending && !culture.data) || culture.isError) return null;

  return (
    <section className="border-l-2 border-[var(--mist)] py-2 pl-4 text-sm text-[var(--text-secondary)]">
      {culture.data ? (
        <>
          <p className="font-medium text-[var(--text-primary)]">Chronicle presentation: {culture.data.display_name} · {culture.data.locale}</p>
          <p className="mt-1 text-xs">This culture pack shapes terms and narrative voice. It does not change simulation outcomes.</p>
        </>
      ) : (
        <p className="text-xs">No explicit culture pack is recorded for this sect; its terms and voice use the server-resolved presentation.</p>
      )}
    </section>
  );
}

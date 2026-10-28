"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Award,
  Bell,
  BookOpen,
  ChevronRight,
  Clock,
  Compass,
  Crown,
  Flame,
  History,
  Mountain,
  Scroll,
  Shield,
  Sparkles,
  Swords,
  TrendingUp,
  UserCheck,
  Users,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { NewPlayerGuide } from "@/components/onboarding/new-player-guide";
import { InteractiveNarrative } from "@/components/chronicles/interactive-narrative";
import { ChronicleSection } from "@/components/chronicles/chronicle-section";
import { StoryStatus } from "@/components/chronicles/story-status";
import { estimateReadingTime } from "@/lib/reading-time";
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
import type { Agent, Chronicle } from "@/lib/types";
import type { SectActionResult } from "@/lib/types";
import { canReveal, getSectDay } from "@/lib/early-game";
import { dedupeRelationshipHistory, deriveAgentRole, deriveAgentVignette, deriveRelationshipMeaning } from "@/lib/agent-identity";

const formatDate = (value: string, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-US", options).format(new Date(value));

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function getReputationTier(prestige: number, tier: string): { title: string; subtitle: string; stars: number } {
  if (prestige > 500 || tier === "immortal") {
    return { title: "Legendary Immortal Sanctuary", subtitle: "Derived from recorded prestige", stars: 5 };
  }
  if (prestige > 250 || tier === "golden_core") {
    return { title: "Renowned Regional Sect", subtitle: "Derived from recorded prestige", stars: 4 };
  }
  if (prestige > 100 || tier === "foundation") {
    return { title: "Established Provincial Power", subtitle: "Derived from recorded prestige", stars: 3 };
  }
  if (prestige > 30) {
    return { title: "Emerging Local Sect", subtitle: "Derived from recorded prestige", stars: 2 };
  }
  return { title: "Unknown Grotto", subtitle: "Derived from recorded prestige", stars: 1 };
}

function deriveKeyRole(agent: Agent): { title: string; isMaster: boolean; isElder: boolean } {
  const role = deriveAgentRole(agent);
  return { title: role.label, isMaster: role.isMaster, isElder: role.isElder };
}

function eventText(event: { context?: Record<string, unknown> } | undefined, key: string): string | undefined {
  const value = event?.context?.[key];
  return typeof value === "string" && value.trim() ? value : undefined;
}

function eventResponseOptions(event: { context?: Record<string, unknown> } | undefined) {
  const raw = event?.context?.response_options;
  if (!Array.isArray(raw)) return [];
  return raw.flatMap((item) => {
    if (!item || typeof item !== "object") return [];
    const option = item as { kind?: unknown; label?: unknown; description?: unknown };
    return typeof option.kind === "string" && typeof option.label === "string"
      ? [{ kind: option.kind, label: option.label, description: typeof option.description === "string" ? option.description : "" }]
      : [];
  });
}

function ArrivalLetter({
  sectName,
  agents,
  onEnter,
  pending,
  error,
}: {
  sectName?: string;
  agents: Agent[];
  onEnter: () => void;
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
    <section className="mb-8 border border-[rgba(217,160,91,0.4)] bg-[linear-gradient(145deg,rgba(29,25,19,0.98),rgba(20,26,28,0.98))] p-6 shadow-lg sm:p-8">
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
          {error && <p role="alert" className="max-w-sm text-xs text-[var(--cinnabar)]">{error}</p>}
          <button type="button" onClick={onEnter} disabled={pending} className="min-h-11 rounded-md bg-[var(--gold)] px-5 text-sm font-semibold text-[var(--background)] hover:bg-[#e5ae6c] disabled:cursor-not-allowed disabled:opacity-60">
            {pending ? "Recording arrival…" : error ? "Retry arrival completion" : "Enter Today"}
          </button>
        </div>
      </div>
    </section>
  );
}

function PendingSectActions({ sectId }: { sectId?: string }) {
  const actions = useActiveSectActions(sectId);

  if (actions.isLoading && !actions.data) {
    return <p role="status" className="text-sm text-[var(--text-secondary)]">Loading scheduled sect actions…</p>;
  }
  if (actions.isError && !actions.data) {
    return (
      <div role="alert" className="flex flex-wrap items-center justify-between gap-3 text-sm text-[var(--text-secondary)]">
        <span>Scheduled sect actions could not be loaded.</span>
        <button type="button" onClick={() => void actions.refetch()} className="min-h-11 text-[var(--jade)] underline">Retry</button>
      </div>
    );
  }
  const pending = actions.data ?? [];
  if (!pending.length) return null;

  return (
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
  );
}

function CultureVoiceNote({ sectId }: { sectId?: string }) {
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

function DayOneToday({
  sect,
  agents,
  chronicle,
  events,
  arrivalLetterCompletedAt,
  chronicleLoading,
  chronicleError,
}: {
  sect: NonNullable<ReturnType<typeof usePlayer>["data"]>["sects"][number] | undefined;
  agents: Agent[];
  chronicle?: Chronicle;
  events: { id: string; event_type: string; occurred_at: string; context?: Record<string, unknown>; participants?: { agent_id: string; role: string }[] }[];
  arrivalLetterCompletedAt?: string | null;
  chronicleLoading: boolean;
  chronicleError: boolean;
}) {
  const [arrivalError, setArrivalError] = React.useState("");
  const [arrivalCompletionConfirmed, setArrivalCompletionConfirmed] = React.useState(false);
  const [chosenAgent, setChosenAgent] = React.useState<Agent | undefined>(
    agents.find((agent) => !deriveKeyRole(agent).isElder) || agents[0],
  );
  const [responseKind, setResponseKind] = React.useState("stay_with_them");
  const [result, setResult] = React.useState<SectActionResult>();
  const [error, setError] = React.useState("");
  const actionAttempt = React.useRef<{ fingerprint: string; idempotencyKey: string } | null>(null);
  const mutation = useExecuteSectAction(sect?.id);
  const arrivalMutation = useCompleteArrivalLetter();
  const arrivalIdempotencyKey = React.useRef<string | null>(null);
  const relationshipHistory = useRelationshipHistory(sect?.id);
  const currentEvent = events[0];
  const mentionedIds = new Set(currentEvent?.participants?.map((participant) => participant.agent_id) || []);
  const mentionedPeople = agents.filter((agent) => mentionedIds.has(agent.id));
  const peopleToday = mentionedPeople.length > 0 ? mentionedPeople : agents.slice(0, 3);
  const hasCanonicalPeople = mentionedPeople.length > 0;
  const eventConsequence = eventText(currentEvent, "consequence");
  const eventSummary = eventText(currentEvent, "summary");
  const eventScene = eventText(currentEvent, "scene");
  const eventTension = eventText(currentEvent, "tension");
  const eventQuestion = eventText(currentEvent, "next_question") || eventText(currentEvent, "story_hook");
  const whatChanged = result?.what_changed || eventText(currentEvent, "what_changed") || result?.consequence || eventConsequence;
  const whoChanged = result?.who_changed || eventText(currentEvent, "who_changed") || chosenAgent?.name;
  const whyItMatters = result?.why_it_matters || eventText(currentEvent, "why_it_matters");
  const whatHappensNext = result?.what_happens_next || eventText(currentEvent, "what_happens_next") || eventQuestion;
  const actorReaction = result?.actor_reaction || eventText(currentEvent, "actor_reaction");
  const witnessReaction = result?.witness_reaction || eventText(currentEvent, "witness_reaction");
  const socialPressure = result?.social_pressure || eventText(currentEvent, "social_pressure");
  const futureHook = result?.future_hook || eventText(currentEvent, "future_hook");
  const responseOptions = eventResponseOptions(currentEvent);
  const committedRelationshipChange = result?.relationship_event_id
    ? (relationshipHistory.data || []).find(
        (item) => item.relationship_event_id === result.relationship_event_id,
      )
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
  const completedFoundingActions = events.filter(
    (event) => event.context?.system === "founding_era" && event.context?.resolution_mode === "immediate"
  ).length;
  const foundingEvents = events.filter((event) => event.context?.system === "founding_era");
  const foundingPeopleIds = [...new Set(
    foundingEvents.flatMap((event) => event.participants?.map((participant) => participant.agent_id) || []),
  )];
  const foundingPeople = foundingPeopleIds
    .map((agentId) => agents.find((agent) => agent.id === agentId))
    .filter((agent): agent is Agent => Boolean(agent));
  const foundingOpenQuestion = [...foundingEvents]
    .sort((left, right) => new Date(right.occurred_at).getTime() - new Date(left.occurred_at).getTime())
    .map((event) => eventText(event, "next_question"))
    .find((question): question is string => Boolean(question));
  const canonicalChapter = events
    .map((event) => event.context?.chapter)
    .find((chapter): chapter is number => typeof chapter === "number");
  const foundingChapter = Math.min(6, Math.max(1, canonicalChapter || 1 + completedFoundingActions));
  const arrivalComplete = Boolean(arrivalLetterCompletedAt || arrivalCompletionConfirmed);
  function enterToday() {
    setArrivalError("");
    arrivalIdempotencyKey.current ||= globalThis.crypto?.randomUUID?.() || `${Date.now()}-arrival-letter`;
    arrivalMutation.mutate(arrivalIdempotencyKey.current, {
      onSuccess: () => {
        arrivalIdempotencyKey.current = null;
        setArrivalCompletionConfirmed(true);
      },
      onError: (error) => setArrivalError(mutationMessage(error)),
    });
  }

  function supportChosenAgent() {
    if (!arrivalComplete) return;
    if (!chosenAgent) return;
    setError("");
    const fingerprint = JSON.stringify({ action: "train_disciple", sectId: sect?.id, targetAgentId: chosenAgent.id, responseKind });
    if (!actionAttempt.current || actionAttempt.current.fingerprint !== fingerprint) {
      actionAttempt.current = {
        fingerprint,
        idempotencyKey: globalThis.crypto?.randomUUID?.() || `${Date.now()}-founding-mission`,
      };
    }
    mutation.mutate(
      { action: "train_disciple", targetAgentId: chosenAgent.id, responseKind, idempotencyKey: actionAttempt.current.idempotencyKey },
      {
        onSuccess: (nextResult) => {
          actionAttempt.current = null;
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
          <ArrivalLetter
            sectName={sect?.name}
            agents={agents}
            onEnter={enterToday}
            pending={arrivalMutation.isPending}
            error={arrivalError}
          />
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

        <NewPlayerGuide sectName={sect?.name} hasChronicle={Boolean(chronicle)} />
        <CultureVoiceNote sectId={sect?.id} />
        <PendingSectActions sectId={sect?.id} />

        <ChronicleSection eyebrow="The Situation Now" title="What happened today?">
          <article className="border-l-2 border-[var(--gold)] pl-5 sm:pl-7">
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <StoryStatus label={result ? "Choice recorded" : responseOptions.length ? "Response needed" : "Account recorded"} tone={result ? "positive" : "neutral"} />
              {result?.consequence && <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--jade)]">Entered into the founding record</span>}
            </div>
            <p className="mt-3 max-w-3xl font-serif text-lg leading-8 text-[var(--text-primary)]">
              {eventScene || eventTension || chronicle?.narrative || (chronicleError
                ? "Chronicle prose could not be loaded."
                : chronicleLoading
                  ? "Loading Chronicle prose…"
                  : "No Chronicle prose is recorded for this entry yet.")}
            </p>
            {result?.consequence && <p className="mt-2 text-[10px] font-mono uppercase tracking-wider text-[var(--jade)]">Freshly entered into the founding record</p>}
            {!result && eventTension && eventTension !== eventScene && (
              <p className="mt-3 max-w-3xl text-sm leading-6 text-[var(--text-secondary)]">{eventTension}</p>
            )}
            {result?.consequence && <p className="mt-3 max-w-3xl text-sm leading-6 text-[var(--text-primary)]">{result.consequence}</p>}
            {!result && eventQuestion && (
              <p className="mt-4 max-w-3xl border-l-2 border-[var(--gold)] pl-4 text-sm leading-6 text-[var(--text-secondary)]">
                <span className="font-semibold text-[var(--gold)]">Still unresolved:</span> {eventQuestion}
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
                  <InteractiveNarrative
                    text={chronicle.narrative}
                    agents={agents}
                    sectName={sect?.name}
                  />
                </div>
              </details>
            )}

          <Link href="/chronicles" className="mt-4 inline-flex min-h-11 items-center text-sm font-semibold text-[var(--jade)] hover:underline">Read the full chronicle <ChevronRight className="ml-1 h-4 w-4" /></Link>
          </article>
        </ChronicleSection>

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

        <ChronicleSection id="today-response" eyebrow={responseOptions.length ? "Your response" : "One Decision"} title={result ? "The consequence is recorded" : responseOptions.length ? "A moment between people" : "What do you do?"} className="border-t border-[var(--border-subtle)] pt-7">
          <div>
            <span className="rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
              Founding Chapter {foundingChapter}/6
            </span>
            <h3 className="mt-2 font-serif text-2xl font-bold text-[var(--text-primary)]">
              {result ? "Chapter Consequence Recorded" : responseOptions.length ? "Choose who to respond to" : foundingChapter === 1 ? "Choose Disciple to Train" : eventQuestion || "Direct Today's Practice"}
            </h3>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
              {result
                ? foundingChapter >= 6
                  ? "Your six founding responses are recorded. Here is what the circle has carried into its history."
                  : "Your guidance has settled into the sect's living memory. Proceed to the next chapter to advance the founding journey."
                : eventConsequence || eventSummary || (responseOptions.length
                  ? "Choose how to respond to the people in this scene."
                  : eventScene || "Select a disciple to guide in martial practice and let the next chapter of your history begin.")}
            </p>
          </div>

          {result ? (
            <div className="rounded-2xl border border-[var(--jade)] bg-[rgba(118,170,152,0.1)] p-6 shadow-xl space-y-4">
              <div className="flex items-center gap-2 text-[var(--jade)]">
                <Sparkles className="h-5 w-5" />
                <h3 className="font-serif text-lg font-bold text-[var(--text-primary)]">
                  Chapter {foundingChapter} Consequence
                </h3>
              </div>
              <p className="text-sm leading-relaxed text-[var(--text-primary)]">
                {result.consequence || "The canonical outcome has been recorded."}
              </p>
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
              {futureHook && !(result && foundingChapter >= 6) && (
                <p className="rounded-lg border border-[var(--jade)] bg-[rgba(118,170,152,0.08)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
                  <span className="font-semibold text-[var(--jade)]">Future pressure:</span> {futureHook}
                </p>
              )}
              {result.relationship_event_id && (
                <section
                  aria-label="Relationship status"
                  className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4"
                >
                  {committedRelationshipChange ? (
                    <>
                      {(() => {
                        const meaning = deriveRelationshipMeaning(committedRelationshipChange);
                        return (
                          <>
                            <StoryStatus
                              label={meaning.directionLabel}
                              tone={meaning.directionTone === "negative" ? "caution" : meaning.directionTone}
                            />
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
                            <Link
                              href={`/story-chains/${committedRelationshipChange.relationship_event_id}`}
                              className="mt-2 inline-flex min-h-10 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline"
                            >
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
                        <button
                          type="button"
                          onClick={() => void relationshipHistory.refetch()}
                          className="mt-1 inline-flex min-h-10 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline"
                        >
                          <span>Retry relationships</span>
                          <ChevronRight className="h-3.5 w-3.5" />
                        </button>
                      )}
                      <Link
                        href={`/story-chains/${result.relationship_event_id}`}
                        className="mt-2 inline-flex min-h-10 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline"
                      >
                        <span>Read the recorded event</span>
                        <ChevronRight className="h-3.5 w-3.5" />
                      </Link>
                    </>
                  )}
                </section>
              )}
              {result.relationship_consequence && !result.relationship_event_id && (
                <p className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs text-[var(--gold)] font-medium">
                  {result.relationship_consequence}
                </p>
              )}
              {foundingChapter >= 6 && (
                <section aria-label="Founding record summary" className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="font-serif text-base font-bold text-[var(--text-primary)]">What the founding circle recorded</h4>
                    <StoryStatus label={`${completedFoundingActions} responses recorded`} tone="positive" />
                  </div>
                  {foundingPeople.length > 0 ? (
                    <div>
                      <p className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)]">People in this history</p>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {foundingPeople.map((agent) => (
                          <Link
                            key={agent.id}
                            href={`/agents/${agent.id}`}
                            className="inline-flex min-h-9 items-center rounded-full border border-[var(--border-subtle)] bg-[var(--surface)] px-3 text-xs font-semibold text-[var(--text-primary)] hover:border-[var(--jade)]"
                          >
                            {agent.name}
                          </Link>
                        ))}
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-[var(--text-secondary)]">No founding participants are available in this record.</p>
                  )}
                  {relationshipHighlights.filter((item) => item.relationship_event_id !== result.relationship_event_id).length > 0 ? (
                    <div>
                      <p className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)]">Earlier relationship changes</p>
                      <div className="mt-2 space-y-2">
                        {relationshipHighlights
                          .filter((item) => item.relationship_event_id !== result.relationship_event_id)
                          .slice(0, 2)
                          .map((item) => (
                            <p key={item.id} className="text-xs leading-relaxed text-[var(--text-secondary)]">
                              <span className="font-semibold text-[var(--text-primary)]">{item.sourceName} · {titleCase(item.old_type)} to {titleCase(item.new_type)} · {item.targetName}.</span>{" "}
                              {item.story_hook}
                            </p>
                          ))}
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-[var(--text-secondary)]">No earlier relationship transitions are recorded.</p>
                  )}
                  {foundingOpenQuestion ? (
                    <p className="border-l-2 border-[var(--gold)] pl-3 text-xs leading-relaxed text-[var(--text-secondary)]">
                      <span className="font-semibold text-[var(--gold)]">Last recorded question:</span> {foundingOpenQuestion}
                    </p>
                  ) : (
                    <p className="text-xs text-[var(--text-muted)]">No unresolved founding question is recorded.</p>
                  )}
                </section>
              )}
              <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-[var(--border-subtle)]">
                <Link
                  href={`/agents/${chosenAgent?.id}`}
                  className="inline-flex min-h-10 items-center gap-1.5 text-xs font-semibold text-[var(--jade)] hover:underline"
                >
                  <span>Inspect {chosenAgent?.name}&apos;s Dossier</span>
                  <ChevronRight className="h-3.5 w-3.5" />
                </Link>
                <button
                  type="button"
                  onClick={() => setResult(undefined)}
                  className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-[var(--jade)] px-6 py-2.5 text-xs font-bold text-white shadow-lg hover:bg-[#5f8f80] active:scale-95 transition-all"
                >
                  <span>{foundingChapter >= 6 ? "Enter the Living Realm →" : `Proceed to Chapter ${Math.min(6, foundingChapter + 1)} →`}</span>
                </button>
              </div>
            </div>
          ) : (
            <>
              {/* Disciple Selection */}
              <div>
                <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)] mb-3">
                  {responseOptions.length ? "Who will you stand with?" : "Select Disciple to Train"}
                </p>
                <div className="grid gap-3 sm:grid-cols-3">
                  {agents.filter((agent) => !deriveKeyRole(agent).isElder).slice(0, 3).map((agent) => {
                    const isSelected = chosenAgent?.id === agent.id;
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
                </div>
              </div>

              {/* Response Options */}
              {responseOptions.length > 0 && (
                <div className="border-t border-[var(--border-subtle)] pt-5">
                  <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)] mb-3">
                    {responseOptions.length ? "How will you respond?" : "How will you guide the training?"}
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

              {/* Action Box */}
              <div className="flex flex-col gap-4 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:flex-row sm:items-end sm:justify-between shadow-sm">
                <div className="space-y-1 text-xs">
                  <p><span className="text-[var(--text-muted)]">Expected return:</span> immediate consequence</p>
                  <p>
                    <span className="text-[var(--text-muted)]">Focus:</span> {chosenAgent ? `${chosenAgent.name} • ${deriveAgentVignette(chosenAgent).dilemma}` : "the chosen disciple's martial cultivation"}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={supportChosenAgent}
                  disabled={!chosenAgent || mutation.isPending}
                  className="min-h-11 rounded-lg bg-[var(--jade)] px-6 text-xs font-bold text-white shadow-lg hover:bg-[#5f8f80] active:scale-95 disabled:opacity-50 transition-all"
                >
                  {mutation.isPending
                    ? "Recording your response..."
                    : responseOptions.length > 0
                      ? `Respond to ${chosenAgent?.name || "the situation"}`
                      : `Train ${chosenAgent?.name || "Disciple"}`}
                </button>
              </div>
            </>
          )}

          {error && <p role="alert" className="mt-3 text-sm text-[var(--cinnabar)]">{error}</p>}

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
                        <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[var(--jade)]">
                          {item.sourceName} × {item.targetName}
                        </p>
                        <span
                          className={`text-[10px] font-mono font-semibold ${
                            meaning.directionTone === "positive"
                              ? "text-[var(--jade)]"
                              : meaning.directionTone === "negative"
                              ? "text-[var(--cinnabar)]"
                              : "text-[var(--gold)]"
                          }`}
                        >
                          {meaning.directionLabel}
                        </span>
                      </div>
                      <p className="font-serif text-base font-semibold text-[var(--text-primary)]">
                        {item.old_type} → {item.new_type}
                      </p>
                      <p className="text-xs leading-5 text-[var(--text-secondary)]">
                        {meaning.meaningText}
                      </p>
                    </div>
                  );
                })}
              </div>
            </section>
          )}
        </ChronicleSection>

        <section className="border-t border-[var(--border-subtle)] pt-6">
          <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)]">Founding Chapter {foundingChapter}/6</p>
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

export function DashboardScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const chronicles = useChronicles(sect?.id);
  const events = useEvents(sect?.id);
  const agents = useAgents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);
  const notifications = useNotifications();
  const notificationSummary = useNotificationSummary();
  const sectDay = getSectDay(sect);
  const evolution = useSectEvolution(canReveal(sectDay, 20) ? sect?.id : undefined);

  const completedFoundingActions = (events.data || []).filter(
    (event) => event.context?.system === "founding_era" && event.context?.resolution_mode === "immediate"
  ).length;
  const latestCanonicalEvent = [...(events.data || [])].sort(
    (left, right) => new Date(right.occurred_at).getTime() - new Date(left.occurred_at).getTime(),
  )[0];
  const foundingEvents = (events.data || []).filter((event) => event.context?.system === "founding_era");
  const foundingParticipantIds = new Set(
    foundingEvents.flatMap((event) => event.participants?.map((participant) => participant.agent_id) || []),
  );
  const foundingPeople = (agents.data || []).filter((agent) => foundingParticipantIds.has(agent.id));
  const foundingRelationshipChanges = dedupeRelationshipHistory(relationships.data || [])
    .filter((entry) => foundingParticipantIds.has(entry.source_agent_id) && foundingParticipantIds.has(entry.target_agent_id))
    .slice(0, 2)
    .map((entry) => ({
      ...entry,
      sourceName: agents.data?.find((agent) => agent.id === entry.source_agent_id)?.name || "A cultivator",
      targetName: agents.data?.find((agent) => agent.id === entry.target_agent_id)?.name || "another cultivator",
      meaning: deriveRelationshipMeaning(entry),
    }));
  const latestFoundingQuestion = [...foundingEvents]
    .filter((event) => event.context?.resolution_mode === "immediate")
    .sort((left, right) => new Date(right.occurred_at).getTime() - new Date(left.occurred_at).getTime())
    .map((event) => eventText(event, "future_hook"))
    .find((question): question is string => Boolean(question));

  if (sectDay < 20 && completedFoundingActions < 6) {
    return <DayOneToday sect={sect} agents={agents.data || []} chronicle={chronicles.data?.[0]} events={events.data || []} arrivalLetterCompletedAt={player.data?.arrival_letter_completed_at} chronicleLoading={chronicles.isPending && !chronicles.data} chronicleError={chronicles.isError && !chronicles.data} />;
  }

  const chronicle = chronicles.data?.[0];
  const chronicleRecordedAt = chronicle?.generated_at || latestCanonicalEvent?.occurred_at;
  const allAgents = agents.data || [];
  const unreadCount =
    notificationSummary.data?.unread_count ??
    notifications.data?.filter((n) => n.unread).length ??
    0;

  const rawPrestige = (sect as any)?.momentum_lifetime_total || (sect as any)?.prestige || 45;
  const reputation = getReputationTier(rawPrestige, sect?.tier || "mortal");

  const momentumPercentage =
    sect && sect.momentum_cap > 0
      ? Math.round((sect.momentum_current / sect.momentum_cap) * 100)
      : 0;

  const sectIdentityName =
    evolution.data?.identity_summary?.identity_name ||
    evolution.data?.identity_summary?.composite_identity ||
    sect?.identity_summary?.identity_name;

  const masterAgent = allAgents.find((a) => deriveKeyRole(a).isMaster) || allAgents[0];
  const elderAgents = allAgents.filter((a) => deriveKeyRole(a).isElder && a.id !== masterAgent?.id);
  const keyDisciples = allAgents.filter((a) => !deriveKeyRole(a).isElder).slice(0, 3);

  return (
    <AppShell
      headerTitle={sect?.name || "The Living Sect"}
      headerSubtitle="Morning Dispatch"
    >
      {/* 1. Interactive New Player Guidance Banner */}
      <NewPlayerGuide
        sectName={sect?.name}
        hasChronicle={Boolean(chronicle)}
        momentumPercent={momentumPercentage}
      />
      <CultureVoiceNote sectId={sect?.id} />
      <PendingSectActions sectId={sect?.id} />

      {completedFoundingActions >= 6 && (
        <section aria-label="Founding record summary" className="mb-8 border-y border-[var(--border-strong)] bg-[var(--surface)] px-4 py-5 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
            <div>
              <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">The founding chapter closes</p>
              <h1 className="mt-1 font-serif text-xl font-bold text-[var(--text-primary)]">What these people carried forward</h1>
            </div>
            <StoryStatus label={`${completedFoundingActions} responses recorded`} tone="positive" />
          </div>

          <div className="mt-4 grid gap-5 md:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
            <div>
              <p className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)]">People in this history</p>
              {agents.isPending && !agents.data ? (
                <p role="status" className="mt-2 text-xs text-[var(--text-secondary)]">Loading founding participants…</p>
              ) : agents.isError && !agents.data ? (
                <p className="mt-2 text-xs text-[var(--text-secondary)]">Founding participants could not be refreshed.</p>
              ) : foundingPeople.length > 0 ? (
                <div className="mt-2 flex flex-wrap gap-2">
                  {foundingPeople.map((agent) => (
                    <Link
                      key={agent.id}
                      href={`/agents/${agent.id}`}
                      className="inline-flex min-h-9 items-center rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-3 text-xs font-semibold text-[var(--text-primary)] hover:border-[var(--jade)]"
                    >
                      {agent.name}
                    </Link>
                  ))}
                </div>
              ) : (
                <p className="mt-2 text-xs text-[var(--text-secondary)]">No founding participant links are available in this record.</p>
              )}
            </div>

            <div>
              <p className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)]">Relationships remembered</p>
              {relationships.isPending && !relationships.data ? (
                <p role="status" className="mt-2 text-xs text-[var(--text-secondary)]">Loading relationship history…</p>
              ) : relationships.isError && !relationships.data ? (
                <p className="mt-2 text-xs text-[var(--text-secondary)]">Relationship history could not be refreshed.</p>
              ) : foundingRelationshipChanges.length > 0 ? (
                <div className="mt-2 space-y-2">
                  {foundingRelationshipChanges.map((entry) => (
                    <div key={entry.id} className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
                      <StoryStatus
                        label={entry.meaning.directionLabel}
                        tone={entry.meaning.directionTone === "negative" ? "caution" : entry.meaning.directionTone}
                      />
                      <span className="font-semibold text-[var(--text-primary)]">
                        {entry.sourceName} · {titleCase(entry.old_type)} to {titleCase(entry.new_type)} · {entry.targetName}
                      </span>
                      {entry.relationship_event_id && (
                        <Link href={`/story-chains/${entry.relationship_event_id}`} className="inline-flex min-h-9 items-center text-[var(--jade)] hover:underline">
                          Source
                          <ChevronRight className="ml-0.5 h-3 w-3" />
                        </Link>
                      )}
                      {entry.story_hook && <p className="basis-full leading-relaxed text-[var(--text-secondary)]">{entry.story_hook}</p>}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-2 text-xs text-[var(--text-secondary)]">No founding relationship changes are recorded.</p>
              )}
            </div>
          </div>

          <p className="mt-4 border-l-2 border-[var(--gold)] pl-3 text-xs leading-relaxed text-[var(--text-secondary)]">
            {latestFoundingQuestion || "No unresolved founding question is recorded."}
          </p>
        </section>
      )}

      {unreadCount > 0 && (
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--gold)] bg-[rgba(217,160,91,0.1)] p-4 text-xs">
          <div className="flex items-center gap-2">
            <Bell className="h-4 w-4 text-[var(--gold)]" />
            <span className="font-semibold text-[var(--text-primary)]">
              {unreadCount} new {unreadCount === 1 ? "dispatch" : "dispatches"} requiring your witness
            </span>
          </div>
          <Link
            href="/notifications"
            className="inline-flex min-h-11 items-center gap-1 font-semibold text-[var(--gold)] hover:underline"
          >
            <span>Open notifications</span>
            <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}

      {/* 2. TOP HERO: THE MORNING CHRONICLE DISPATCH */}
      <section className="mb-8 overflow-hidden border-y border-[var(--border-strong)] bg-[rgba(248,241,223,0.68)] px-5 py-7 sm:px-8 sm:py-10 shadow-sm">
        <div className="flex flex-col gap-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 border-b border-[var(--gold)] px-1 pb-1 text-[10px] font-mono font-bold uppercase tracking-[0.2em] text-[var(--gold)]">
                <BookOpen className="h-3.5 w-3.5" />
                <span>Today&apos;s Chronicle Record</span>
              </span>
              <span className="text-xs font-mono text-[var(--text-muted)]">
                {chronicleRecordedAt
                  ? formatDate(chronicleRecordedAt, { month: "long", day: "numeric", year: "numeric" })
                  : "No recorded date"}
              </span>
              <span className="hidden sm:inline-flex rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2 py-0.5 text-[10px] font-mono text-[var(--gold)]">
                {estimateReadingTime(chronicle?.narrative)}
              </span>
            </div>

            <div className="flex items-center gap-2">
              <Link
                href="/chronicles"
                className="inline-flex min-h-10 items-center gap-1.5 border-b border-[var(--border-strong)] px-1 text-xs font-semibold text-[var(--text-secondary)] hover:border-[var(--gold)] hover:text-[var(--gold)] transition-all"
              >
                <Scroll className="h-3.5 w-3.5" />
                <span>Open Reading Room</span>
                <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>

          {/* Chronicle Story Narrative */}
          <div className="space-y-4">
            <h1 className="font-serif text-3xl font-bold leading-tight sm:text-4xl lg:text-5xl text-[var(--text-primary)]">
              {chronicle ? "What Moved the Sect in the Living Mountains" : chronicles.isPending && !chronicles.data ? "Loading Chronicle record" : chronicles.isError && !chronicles.data ? "Chronicle unavailable" : "No Chronicle prose recorded"}
            </h1>

            <div className="border-y border-[var(--border-subtle)] py-5 text-sm sm:text-base leading-relaxed text-[var(--text-primary)] font-serif">
              <InteractiveNarrative
                text={chronicle?.narrative || (chronicles.isPending && !chronicles.data
                  ? "Loading Chronicle prose…"
                  : chronicles.isError && !chronicles.data
                    ? "Chronicle prose could not be loaded."
                    : events.data?.length
                      ? "Events are recorded, but no Chronicle prose is available for this entry."
                      : "No Chronicle prose is recorded yet.")}
                agents={allAgents}
                sectName={sect?.name}
                className="leading-relaxed"
              />
            </div>

            {(() => {
              const latestEvent = latestCanonicalEvent;
              const eventCtx = (latestEvent?.context || {}) as Record<string, unknown>;
              const futureHook = typeof eventCtx.future_hook === "string" ? eventCtx.future_hook : undefined;
              const nextQuestion = typeof eventCtx.next_question === "string" ? eventCtx.next_question : undefined;
              const pressure = futureHook || nextQuestion;
              if (!pressure) return null;
              return (
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-xl border border-[var(--gold)] bg-[rgba(217,160,91,0.08)] p-4 text-xs">
                  <div className="space-y-1">
                    <span className="font-mono text-[10px] uppercase tracking-wider text-[var(--gold)] font-bold">
                      Recorded follow-up
                    </span>
                    <p className="text-[var(--text-primary)] font-serif italic">
                      &ldquo;{pressure}&rdquo;
                    </p>
                  </div>
                </div>
              );
            })()}
          </div>

          {/* Quick Delta Human Pulse Footer */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border-subtle)] pt-4 text-xs font-mono">
            <div className="flex flex-wrap items-center gap-4 text-[var(--text-secondary)]">
              <span className="flex items-center gap-1.5">
                <Users className="h-3.5 w-3.5 text-[var(--jade)]" />
                <span>{allAgents.length} Cultivators Recorded</span>
              </span>
              <span className="flex items-center gap-1.5">
                <Crown className="h-3.5 w-3.5 text-[var(--gold)]" />
                <span>Social Standing: <strong className="text-[var(--text-primary)]">{reputation.title}</strong></span>
              </span>
            </div>

            <Link
              href="/story-chains"
              className="text-[var(--jade)] hover:underline font-semibold flex items-center gap-1"
            >
              <span>Inspect Underlying Story Threads</span>
              <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>
      </section>

      {/* 3. MAIN 2-COLUMN HUB: CURRENT OPPORTUNITIES (LEFT) vs KEY PEOPLE (RIGHT) */}
      <div className="grid gap-8 lg:grid-cols-[1fr_360px]">
        {/* LEFT: THE SECT MANDATE & OPPORTUNITIES */}
        <div className="space-y-6">
          {/* Section Heading */}
          <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
            <div className="flex items-center gap-2">
              <Swords className="h-4 w-4 text-[var(--gold)]" />
              <h2 className="font-serif text-lg font-bold uppercase tracking-wider text-[var(--text-primary)]">
                The Sect Mandate &amp; Opportunities
              </h2>
            </div>
            <span className="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              Choose one direction
            </span>
          </div>

          {evolution.data && (
            <section className="flex flex-col gap-3 border-l-2 border-[var(--jade)] bg-[var(--surface)] px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <p className="flex items-center gap-1.5 text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--jade)]">
                  <Sparkles className="h-3.5 w-3.5" />
                  {sectIdentityName ? "Pattern in the record" : "Not yet formed"}
                </p>
                <p className="mt-1 font-serif text-sm font-semibold text-[var(--text-primary)]">
                  {sectIdentityName || "No tradition has formed yet."}
                </p>
                <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                  {evolution.data.identity_trend?.headline || "The sect&apos;s shared history is still taking shape."}
                </p>
              </div>
              <Link href="/sect/evolution" className="inline-flex min-h-10 shrink-0 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline">
                <span>Read the history</span>
                <ChevronRight className="h-3.5 w-3.5" />
              </Link>
            </section>
          )}

          {/* Active Mandate Cards */}
          {process.env.NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED === "true" && (
          <div className="grid gap-4 sm:grid-cols-2">
            {/* Opportunity 1: Ancient Ruins Expedition */}
            <div className="flex flex-col justify-between rounded-xl border-2 border-[var(--jade)] bg-[rgba(118,170,152,0.08)] p-5 transition-all hover:border-[var(--jade)] shadow-sm">
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--cinnabar)]">
                    Field Records
                  </span>
                  <div className="flex items-center gap-1.5">
                    <span className="inline-flex items-center gap-1 rounded-full border border-[rgba(194,59,34,0.3)] bg-[rgba(194,59,34,0.08)] px-2 py-0.5 text-[9px] font-mono text-[var(--cinnabar)]">
                      <Clock className="h-2.5 w-2.5" />
                      Sect expeditions
                    </span>
                    <Compass className="h-4 w-4 text-[var(--cinnabar)]" />
                  </div>
                </div>
                <h4 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Historical Sites
                </h4>
                <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                  Review recorded sites and send a selected disciple roster to expedition-ready ruins. Complete a sect expedition from Decisions to survey new ground.
                </p>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
                <span className="text-[10px] font-mono text-[var(--text-muted)]">
                  Owner-visible records
                </span>
                <Link
                  href="/historical-sites"
                  className="inline-flex min-h-10 items-center gap-1.5 rounded-lg bg-[var(--jade)] px-3 py-2 text-xs font-bold text-white shadow-sm transition-colors hover:bg-[#5f8f80]"
                >
                  <span>Review sites</span>
                  <ChevronRight className="h-3 w-3" />
                </Link>
              </div>
            </div>

            {/* Opportunity 2: Martial Lineage Practice */}
            <div className="hidden flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-all hover:border-[var(--border-strong)] shadow-sm sm:flex">
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[var(--gold)]">
                    Martial Guidance
                  </span>
                  <div className="flex items-center gap-1.5">
                    <span className="inline-flex items-center gap-1 rounded-full border border-[rgba(217,160,91,0.3)] bg-[rgba(217,160,91,0.08)] px-2 py-0.5 text-[9px] font-mono text-[var(--gold)]">
                      <Clock className="h-2.5 w-2.5" />
                      Next Dawn Return
                    </span>
                    <Swords className="h-4 w-4 text-[var(--gold)]" />
                  </div>
                </div>
                <h4 className="font-serif text-base font-bold text-[var(--text-primary)]">
                  Inner Hall Forms
                </h4>
                <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                  Direct the disciples toward intensive blade sparring or contemplative scripture research to shape emerging masteries.
                </p>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-[var(--border-subtle)] pt-3">
                <span className="text-[10px] font-mono text-[var(--text-muted)]">
                  Expected: Tomorrow 06:00
                </span>
                <Link
                  href="/decisions"
                  className="inline-flex min-h-10 items-center gap-1.5 text-xs font-semibold text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:underline"
                >
                  <span>Inspect this option</span>
                  <ChevronRight className="h-3 w-3" />
                </Link>
              </div>
            </div>
          </div>
          )}

          {/* Bottom Section: Living Continuity & Sect Memory */}
          <div className="hidden rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 space-y-4 shadow-sm sm:block">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between border-b border-[var(--border-subtle)] pb-3">
              <div>
                <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">
                  Living Continuity
                </span>
                <h3 className="font-serif text-lg font-bold text-[var(--text-primary)]">
                  {reputation.title}
                </h3>
                <p className="text-xs text-[var(--text-muted)]">{reputation.subtitle}</p>
              </div>

              <div className="flex items-center gap-1 text-[var(--gold)]">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Sparkles
                    key={i}
                    className={`h-4 w-4 ${i < reputation.stars ? "text-[var(--gold)] fill-[var(--gold)]" : "text-[var(--border-strong)]"}`}
                  />
                ))}
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 text-xs">
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3">
                <span className="text-[10px] font-mono uppercase text-[var(--text-muted)] block">Living Identity</span>
                <p className="font-serif font-bold text-sm text-[var(--text-primary)] mt-1">{sectIdentityName || "No tradition has formed yet."}</p>
                <p className="text-[11px] text-[var(--text-secondary)] mt-0.5 leading-snug">
                  The manner of the sect as it is remembered and repeated in the living world.
                </p>
              </div>

              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 flex flex-col justify-between">
                <div>
                  <span className="text-[10px] font-mono uppercase text-[var(--text-muted)] block">Historical Context</span>
                  <p className="font-mono text-sm font-bold text-[var(--jade)] mt-1">Tier: {titleCase(sect?.tier || "Mortal")}</p>
                </div>
                <Link
                  href="/sect/evolution"
                  className="text-[11px] text-[var(--gold)] hover:underline font-semibold mt-2 inline-block"
                >
                  Review remembered traditions →
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* RIGHT: KEY FIGURES REQUIRING GUIDANCE */}
        <aside className="space-y-6">
          <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-4 shadow-sm">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4 text-[var(--gold)]" />
                <h3 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">
                  Key Figures of the Hall
                </h3>
              </div>
              <Link href="/agents" className="text-xs text-[var(--jade)] hover:underline">
                All ({allAgents.length})
              </Link>
            </div>

            {/* Master & Elders */}
            {masterAgent && (
              <Link
                href={`/agents/${masterAgent.id}`}
                className="group flex items-start gap-3 rounded-xl border border-[rgba(217,160,91,0.4)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-3.5 transition-all hover:border-[var(--gold)] shadow-sm"
              >
                <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] font-serif font-bold text-sm text-[var(--gold)]">
                  {masterAgent.name.slice(0, 1)}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between">
                    <p className="font-serif text-sm font-bold text-[var(--text-primary)] group-hover:text-[var(--gold)] truncate">
                      {masterAgent.name}
                    </p>
                    <span className="rounded bg-[rgba(217,160,91,0.2)] px-1.5 py-0.2 text-[9px] font-mono font-bold uppercase text-[var(--gold)]">
                      Patriarch
                    </span>
                  </div>
                  <p className="text-[11px] font-mono text-[var(--jade)] mt-0.5">
                    {masterAgent.cultivation_stage}
                  </p>
                  <p className="text-[11px] text-[var(--text-muted)] truncate mt-1">
                    Loyalty {Math.round(masterAgent.loyalty * 100)}% • Qi {Math.round(masterAgent.qi_affinity * 100)}%
                  </p>
                </div>
              </Link>
            )}

            {/* Disciples in Need of Guidance */}
            <div className="space-y-2.5 pt-2">
              <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)] block">
                Disciples &amp; Aspirants
              </span>
              {keyDisciples.map((disciple) => (
                <Link
                  key={disciple.id}
                  href={`/agents/${disciple.id}`}
                  className="group flex items-center justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 transition-all hover:border-[var(--jade)]"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className="grid h-8 w-8 shrink-0 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] font-serif text-xs font-semibold text-[var(--text-primary)]">
                      {disciple.name.slice(0, 1)}
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-[var(--text-primary)] group-hover:text-[var(--jade)]">
                        {disciple.name}
                      </p>
                      <p className="text-[10px] font-mono text-[var(--text-muted)] truncate">
                        {disciple.cultivation_stage}
                      </p>
                    </div>
                  </div>
                  <ChevronRight className="h-3.5 w-3.5 text-[var(--text-muted)] group-hover:text-[var(--jade)] transition-transform group-hover:translate-x-0.5 shrink-0" />
                </Link>
              ))}
            </div>

            <div className="pt-2 border-t border-[var(--border-subtle)] text-center">
              <Link
                href="/agents"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--gold)] hover:underline"
              >
                <span>Inspect Lineage Map</span>
                <ChevronRight className="h-3 w-3" />
              </Link>
            </div>
          </div>
        </aside>
      </div>
    </AppShell>
  );
}

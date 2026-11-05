import type { Agent, Event, RelationshipHistoryEntry } from "@/lib/types";
import { dedupeRelationshipHistory, deriveAgentRole, deriveRelationshipMeaning } from "@/lib/agent-identity";

export type TodayEventLike = {
  id?: string;
  event_type?: string;
  occurred_at?: string;
  context?: Record<string, unknown>;
  participants?: { agent_id: string; role: string }[];
};

export type TodayResponseOption = {
  kind: string;
  label: string;
  description: string;
};

export type TodayViewModel = {
  currentEvent?: TodayEventLike;
  mentionedPeople: Agent[];
  peopleToday: Agent[];
  hasCanonicalPeople: boolean;
  eventConsequence?: string;
  eventSummary?: string;
  eventScene?: string;
  eventTension?: string;
  eventQuestion?: string;
  responseOptions: TodayResponseOption[];
  completedFoundingActions: number;
  foundingEvents: TodayEventLike[];
  foundingPeople: Agent[];
  foundingOpenQuestion?: string;
  canonicalChapter?: number;
  foundingChapter: number;
  foundingSituationRootEventId?: string;
  foundingSituationClaimantId?: string;
};

export type FoundingRecapViewModel = {
  completedFoundingActions: number;
  latestCanonicalEvent?: Event;
  foundingEvents: Event[];
  foundingPeople: Agent[];
  foundingRelationshipChanges: (RelationshipHistoryEntry & {
    sourceName: string;
    targetName: string;
    meaning: ReturnType<typeof deriveRelationshipMeaning>;
  })[];
  latestFoundingQuestion?: string;
};

export const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

export const deriveKeyRole = (agent: Agent): { title: string; isMaster: boolean; isElder: boolean } => {
  const role = deriveAgentRole(agent);
  return { title: role.label, isMaster: role.isMaster, isElder: role.isElder };
};

export function eventText(event: { context?: Record<string, unknown> } | undefined, key: string): string | undefined {
  const value = event?.context?.[key];
  return typeof value === "string" && value.trim() ? value : undefined;
}

export function eventResponseOptions(event: { context?: Record<string, unknown> } | undefined): TodayResponseOption[] {
  const raw = event?.context?.response_options;
  if (!Array.isArray(raw)) return [];

  return raw.flatMap((item) => {
    if (!item || typeof item !== "object") return [];
    const option = item as { kind?: unknown; label?: unknown; description?: unknown };
    return typeof option.kind === "string" && typeof option.label === "string"
      ? [{
          kind: option.kind,
          label: option.label,
          description: typeof option.description === "string" ? option.description : "",
        }]
      : [];
  });
}

export function getFoundingRecapViewModel({
  agents,
  events,
  relationships,
}: {
  agents: Agent[];
  events: Event[];
  relationships: RelationshipHistoryEntry[];
}): FoundingRecapViewModel {
  const completedFoundingActions = events.filter(
    (event) => event.context?.system === "founding_era" && event.context?.resolution_mode === "immediate",
  ).length;
  const latestCanonicalEvent = [...events].sort(
    (left, right) => new Date(right.occurred_at).getTime() - new Date(left.occurred_at).getTime(),
  )[0];
  const foundingEvents = events.filter((event) => event.context?.system === "founding_era");
  const foundingParticipantIds = new Set(
    foundingEvents.flatMap((event) => event.participants?.map((participant) => participant.agent_id) || []),
  );
  const foundingPeople = agents.filter((agent) => foundingParticipantIds.has(agent.id));
  const foundingRelationshipChanges = dedupeRelationshipHistory(relationships)
    .filter((entry) => foundingParticipantIds.has(entry.source_agent_id) && foundingParticipantIds.has(entry.target_agent_id))
    .slice(0, 2)
    .map((entry) => ({
      ...entry,
      sourceName: agents.find((agent) => agent.id === entry.source_agent_id)?.name || "A cultivator",
      targetName: agents.find((agent) => agent.id === entry.target_agent_id)?.name || "another cultivator",
      meaning: deriveRelationshipMeaning(entry),
    }));
  const latestFoundingQuestion = [...foundingEvents]
    .filter((event) => event.context?.resolution_mode === "immediate")
    .sort((left, right) => new Date(right.occurred_at).getTime() - new Date(left.occurred_at).getTime())
    .map((event) => eventText(event, "future_hook"))
    .find((question): question is string => Boolean(question));

  return {
    completedFoundingActions,
    latestCanonicalEvent,
    foundingEvents,
    foundingPeople,
    foundingRelationshipChanges,
    latestFoundingQuestion,
  };
}

export function getTodayViewModel({
  agents,
  events,
  foundingSituationsEnabled = false,
}: {
  agents: Agent[];
  events: TodayEventLike[];
  foundingSituationsEnabled?: boolean;
}): TodayViewModel {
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
  const foundingSituation = currentEvent?.context?.founding_situation;
  const foundingReview = currentEvent?.context?.founding_situation_review;
  const foundingSituationData =
    foundingSituation && typeof foundingSituation === "object"
      ? foundingSituation as Record<string, unknown>
      : foundingReview && typeof foundingReview === "object"
        ? foundingReview as Record<string, unknown>
        : undefined;
  const legacyResponseOptions = currentEvent?.context?.founding_situation_legacy_response_options;
  const responseOptions = !foundingSituationsEnabled && Array.isArray(legacyResponseOptions)
    ? eventResponseOptions({ context: { response_options: legacyResponseOptions } })
    : eventResponseOptions(currentEvent);
  const declaredRootEventId = currentEvent?.context?.founding_situation_root_event_id;
  const foundingSituationRootEventId =
    foundingSituationsEnabled
      ? typeof declaredRootEventId === "string"
        ? declaredRootEventId
        : foundingSituationData && typeof currentEvent?.id === "string"
          ? currentEvent.id
          : undefined
      : undefined;
  const foundingSituationClaimantId =
    foundingSituationsEnabled && typeof foundingSituationData?.claimant_agent_id === "string"
      ? foundingSituationData.claimant_agent_id
      : undefined;
  const completedFoundingActions = events.filter(
    (event) => event.context?.system === "founding_era" && event.context?.resolution_mode === "immediate",
  ).length;
  const foundingEvents = events.filter((event) => event.context?.system === "founding_era");
  const foundingPeopleIds = [...new Set(
    foundingEvents.flatMap((event) => event.participants?.map((participant) => participant.agent_id) || []),
  )];
  const foundingPeople = foundingPeopleIds
    .map((agentId) => agents.find((agent) => agent.id === agentId))
    .filter((agent): agent is Agent => Boolean(agent));
  const foundingOpenQuestion = [...foundingEvents]
    .sort((left, right) => new Date(right.occurred_at ?? 0).getTime() - new Date(left.occurred_at ?? 0).getTime())
    .map((event) => eventText(event, "next_question"))
    .find((question): question is string => Boolean(question));
  const canonicalChapter = events
    .map((event) => event.context?.chapter)
    .find((chapter): chapter is number => typeof chapter === "number");
  const foundingChapter = Math.min(6, Math.max(1, canonicalChapter || 1 + completedFoundingActions));

  return {
    currentEvent,
    mentionedPeople,
    peopleToday,
    hasCanonicalPeople,
    eventConsequence,
    eventSummary,
    eventScene,
    eventTension,
    eventQuestion,
    responseOptions,
    completedFoundingActions,
    foundingEvents,
    foundingPeople,
    foundingOpenQuestion,
    canonicalChapter,
    foundingChapter,
    foundingSituationRootEventId,
    foundingSituationClaimantId,
  };
}

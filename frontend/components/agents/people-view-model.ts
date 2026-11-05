import type { Agent, Event, RelationshipHistoryEntry } from "@/lib/types";
import { dedupeRelationshipHistory, deriveAgentRole } from "@/lib/agent-identity";
import { compareEventChronology } from "@/lib/event-chronology";
import type { TermTable } from "@/lib/terms";

export type PersonCardModel = {
  agent: Agent;
  leader: boolean;
  roleLabel: string;
  latestEvent?: Event;
  latestRelationship?: RelationshipHistoryEntry;
  relatedAgentName?: string;
};

export type PeopleRosterViewModel = {
  leaders: PersonCardModel[];
  disciples: PersonCardModel[];
};

export type ProfileMilestoneViewModel = {
  event: Event;
  headline: string;
  whyItMatters?: string;
  futureHook?: string;
  nextQuestion?: string;
};

export type AgentProfileViewModel = {
  agent?: Agent;
  role?: ReturnType<typeof deriveAgentRole>;
  events: Event[];
  milestone?: ProfileMilestoneViewModel;
  relationships: RelationshipHistoryEntry[];
};

export function getPeopleRosterViewModel({
  agents,
  events,
  relationships,
  terms,
}: {
  agents: Agent[];
  events: Event[];
  relationships: RelationshipHistoryEntry[];
  terms?: Partial<TermTable>;
}): PeopleRosterViewModel {
  const latestEventByAgent = new Map<string, Event>();
  const eventsById = new Map(events.map((event) => [event.id, event]));
  for (const event of events) {
    for (const participant of event.participants || []) {
      const current = latestEventByAgent.get(participant.agent_id);
      if (!current || compareEventChronology(event, current) > 0) {
        latestEventByAgent.set(participant.agent_id, event);
      }
    }
  }

  const latestRelationshipByAgent = new Map<string, RelationshipHistoryEntry>();
  for (const relationship of relationships) {
    const sourceEvent = eventsById.get(relationship.relationship_event_id);
    if (!sourceEvent) continue;
    for (const agentId of [relationship.source_agent_id, relationship.target_agent_id]) {
      const current = latestRelationshipByAgent.get(agentId);
      const currentEvent = current
        ? eventsById.get(current.relationship_event_id)
        : undefined;
      if (!currentEvent || compareEventChronology(sourceEvent, currentEvent) > 0) {
        latestRelationshipByAgent.set(agentId, relationship);
      }
    }
  }

  const leaders: PersonCardModel[] = [];
  const disciples: PersonCardModel[] = [];
  for (const agent of agents) {
    const role = deriveAgentRole(agent, terms);
    const leader = role.isMaster || role.isElder;
    const relationship = latestRelationshipByAgent.get(agent.id);
    const relatedAgentId = relationship
      ? relationship.source_agent_id === agent.id
        ? relationship.target_agent_id
        : relationship.source_agent_id
      : undefined;
    const model: PersonCardModel = {
      agent,
      leader,
      roleLabel: role.label,
      latestEvent: latestEventByAgent.get(agent.id),
      latestRelationship: relationship,
      relatedAgentName: agents.find((candidate) => candidate.id === relatedAgentId)?.name,
    };
    (leader ? leaders : disciples).push(model);
  }

  return { leaders, disciples };
}

export function getAgentProfileViewModel(
  agentId: string,
  agents: Agent[],
  events: Event[],
  relationships: RelationshipHistoryEntry[],
): AgentProfileViewModel {
  const agent = agents.find((candidate) => candidate.id === agentId);
  const profileEvents = agent
    ? events.filter((event) => event.participants?.some((participant) => participant.agent_id === agentId))
    : [];
  const latest = profileEvents[0];
  const text = (value: unknown) => typeof value === "string" && value.trim() ? value : undefined;
  const milestone = latest ? {
    event: latest,
    headline: text(latest.context?.what_changed)
      || text(latest.context?.summary)
      || text(latest.context?.consequence)
      || text(latest.context?.scene)
      || "No account of this milestone has been written yet.",
    whyItMatters: text(latest.context?.why_it_matters),
    futureHook: text(latest.context?.future_hook),
    nextQuestion: text(latest.context?.next_question),
  } : undefined;
  return {
    agent,
    role: agent ? deriveAgentRole(agent) : undefined,
    events: profileEvents,
    milestone,
    relationships: dedupeRelationshipHistory(
      relationships.filter((item) => item.source_agent_id === agentId || item.target_agent_id === agentId),
      agentId,
    ),
  };
}
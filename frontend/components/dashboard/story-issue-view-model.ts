import type { Agent, StoryIssue, StoryIssueCharacterUpdate, StoryIssueThread } from "@/lib/types";

export type StoryIssuePersonViewModel = {
  id: string;
  name: string | null;
};

export type StoryIssueEventViewModel = {
  id: string;
};

export type StoryIssueThreadViewModel = {
  id: string;
  status: string;
  title: string;
  question: string | null;
  people: StoryIssuePersonViewModel[];
  events: StoryIssueEventViewModel[];
  occurredAt: string;
};

export type StoryIssueUpdateViewModel = {
  person: StoryIssuePersonViewModel;
  event: StoryIssueEventViewModel;
  occurredAt: string;
};

export type StoryIssueViewModel = {
  asOfDate: string | null;
  mainStory: StoryIssueThreadViewModel | null;
  secondaryStories: StoryIssueThreadViewModel[];
  characterUpdates: StoryIssueUpdateViewModel[];
  hasUnresolvedPeople: boolean;
};

export function getStoryIssueViewModel(
  issue: StoryIssue,
  agents: Agent[],
): StoryIssueViewModel {
  const agentsById = new Map(agents.map((agent) => [agent.id, agent]));
  const mainStory = issue.main_story ? mapThread(issue.main_story, agentsById) : null;
  const secondaryStories = issue.secondary_stories.map((story) => mapThread(story, agentsById));
  const characterUpdates = issue.character_updates.map((update) =>
    mapUpdate(update, agentsById),
  );
  const stories = [mainStory, ...secondaryStories].filter(
    (story): story is StoryIssueThreadViewModel => story !== null,
  );

  return {
    asOfDate: issue.as_of_simulation_date ?? null,
    mainStory,
    secondaryStories,
    characterUpdates,
    hasUnresolvedPeople: stories.some((story) => story.people.some((person) => !person.name)),
  };
}

function mapThread(
  thread: StoryIssueThread,
  agentsById: Map<string, Agent>,
): StoryIssueThreadViewModel {
  const eventIds = [...new Set([thread.root_event_id, thread.latest_event_id])];
  const people = [...new Set(thread.participant_ids)].map((id) => mapPerson(id, agentsById));
  return {
    id: thread.thread_id,
    status: thread.status,
    title: readableEventType(thread.latest_event_type),
    question: thread.unresolved_question ?? null,
    people,
    events: eventIds.map(mapEvent),
    occurredAt: thread.occurred_at,
  };
}

function mapUpdate(
  update: StoryIssueCharacterUpdate,
  agentsById: Map<string, Agent>,
): StoryIssueUpdateViewModel {
  return {
    person: mapPerson(update.agent_id, agentsById),
    event: mapEvent(update.source_event_id),
    occurredAt: update.occurred_at,
  };
}

function mapPerson(id: string, agentsById: Map<string, Agent>): StoryIssuePersonViewModel {
  return {
    id,
    name: agentsById.get(id)?.name ?? null,
  };
}

function mapEvent(id: string): StoryIssueEventViewModel {
  return { id };
}

function readableEventType(value: string): string {
  return value
    .split(/[_\s]+/)
    .filter(Boolean)
    .map((part) => part[0].toUpperCase() + part.slice(1))
    .join(" ");
}
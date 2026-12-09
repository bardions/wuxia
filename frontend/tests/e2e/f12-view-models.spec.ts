import { expect, test } from "@playwright/test";
import { getAgentProfileViewModel, getPeopleRosterViewModel } from "../../components/agents/people-view-model";
import { getArchiveDossierAvailability } from "../../components/archive/archive-view-model";
import { getFoundingRecapViewModel, getTodayViewModel } from "../../components/dashboard/today-view-model";
import { getStoryIssueViewModel } from "../../components/dashboard/story-issue-view-model";
import { getDiplomacyViewModel } from "../../components/diplomacy/diplomacy-view-model";
import { getWorldFeedEmptyState } from "../../components/diplomacy/diplomacy-view-model";
import { getSectEvolutionViewModel } from "../../components/sect-evolution/sect-evolution-view-model";
import type { Agent, Event, RegionalLandmarkInfluence, RelationshipHistoryEntry, SectEvolution, StoryIssue, WorldFeedItem } from "../../lib/types";

const agents: Agent[] = [
  { id: "elder", name: "Elder Ren", cultivation_stage: "foundation", loyalty: 0.9, qi_affinity: 0.8, traits: [{ role: "founding_elder" }] },
  { id: "mei", name: "Mei", cultivation_stage: "breath_gathering", loyalty: 0.8, qi_affinity: 0.7, traits: [{ role: "disciple" }] },
  { id: "jun", name: "Jun Wei", cultivation_stage: "breath_gathering", loyalty: 0.7, qi_affinity: 0.6, traits: [{ role: "disciple" }] },
];

const events: Event[] = [
  { id: "old", event_type: "training", severity: 0.2, simulation_date: "2026-10-01", occurred_at: "2026-10-01T08:00:00Z", participants: [{ agent_id: "mei", role: "target" }, { agent_id: "elder", role: "initiator" }] },
  { id: "new", event_type: "teaching", severity: 0.4, simulation_date: "2026-10-02", occurred_at: "2026-10-02T08:00:00Z", participants: [{ agent_id: "mei", role: "student" }, { agent_id: "jun", role: "teacher" }] },
];

const relationships: RelationshipHistoryEntry[] = [
  { id: "bond-old", sect_id: "sect-1", source_agent_id: "mei", target_agent_id: "elder", relationship_event_id: "old", interaction_kind: "training", score_before: 10, score_after: 12, delta: 2, old_type: "distant", new_type: "distant", story_hook: "Older account.", occurred_at: "2026-10-01T08:00:00Z" },
  { id: "bond-new", sect_id: "sect-1", source_agent_id: "jun", target_agent_id: "mei", relationship_event_id: "new", interaction_kind: "teaching", score_before: 12, score_after: 16, delta: 4, old_type: "neutral", new_type: "friendly", story_hook: "Newer account.", occurred_at: "2026-10-02T08:00:00Z" },
];

test("People selector preserves input grouping and selects latest canonical facts", () => {
  const model = getPeopleRosterViewModel({ agents, events, relationships });
  expect(model.leaders.map((item) => item.agent.id)).toEqual(["elder"]);
  expect(model.disciples.map((item) => item.agent.id)).toEqual(["mei", "jun"]);
  expect(model.disciples[0].latestEvent?.id).toBe("new");
  expect(model.disciples[0].latestRelationship?.id).toBe("bond-new");
  expect(model.disciples[0].relatedAgentName).toBe("Jun Wei");
});

test("Profile selects the latest canonical participant event without calling it a milestone", () => {
  const profile = getAgentProfileViewModel("mei", agents, events, relationships);
  expect(profile.events.map((event) => event.id)).toEqual(["new", "old"]);
  expect(profile.recentMoment?.event.id).toBe("new");
  expect(profile.recentMoment?.participantRole).toBe("student");
  expect(profile.recentMoment?.headline).toBeUndefined();
  expect(profile.relationships.map((relationship) => relationship.id)).toEqual(["bond-new", "bond-old"]);

  const missing = getAgentProfileViewModel("unknown", agents, events, relationships);
  expect(missing.agent).toBeUndefined();
  expect(missing.role).toBeUndefined();
  expect(missing.events).toEqual([]);
  expect(missing.recentMoment).toBeUndefined();
  expect(missing.relationships).toEqual([]);
});

test("Profile chronology uses stream version and stable event ID tie-breakers", () => {
  const sameDayEvents: Event[] = [
    { id: "event-b", event_type: "training", severity: 0.1, simulation_date: "2026-10-03", stream_version: 4, occurred_at: "2026-10-03T08:00:00Z", participants: [{ agent_id: "mei", role: "witness" }] },
    { id: "event-a", event_type: "training", severity: 0.1, simulation_date: "2026-10-03", stream_version: 4, occurred_at: "2026-10-03T08:00:00Z", participants: [{ agent_id: "mei", role: "initiator" }] },
    { id: "older-version", event_type: "training", severity: 0.1, simulation_date: "2026-10-03", stream_version: 3, occurred_at: "2026-10-03T08:00:00Z", participants: [{ agent_id: "mei", role: "target" }] },
  ];

  const profile = getAgentProfileViewModel("mei", agents, sameDayEvents, []);

  expect(profile.events.map((event) => event.id)).toEqual(["event-b", "event-a", "older-version"]);
  expect(profile.recentMoment?.participantRole).toBe("witness");
});

test("Identity selector requires canonical discovery support and preserves contested interpretation", () => {
  const evolution: SectEvolution = {
    sect_id: "sect-1",
    mastery_states: [
      { kind: "scholar", score: 60, stage: "tradition", evolution_tier: "tradition" },
      { kind: "sword", score: 30, stage: "individual", evolution_tier: "individual" },
      { kind: "alchemy", score: 55, stage: "tradition", evolution_tier: "tradition" },
    ],
    identity_summary: {
      dominant_masteries: ["scholar"],
      composite_identity: null,
      stage: "tradition",
      tradition_score: 60,
      support_masteries: [],
      tradition_scores: { scholar: 60 },
      mastery_focus_tier: "tradition",
      memory_interpretation: {
        concept_key: "sect_memory",
        status: "contested",
        selected_key: null,
        candidates: [],
        evaluated_at: "2026-10-29T08:00:00Z",
        schema_version: 1,
      },
    },
    identity_trend: { direction: "stable", headline: "No new identity signal.", source: "canonical_events", stage: "tradition" },
    recent_discoveries: [{
      event_id: "discovery-scholar",
      occurred_at: "2026-10-29T08:00:00Z",
      stage: "tradition",
      discovery_type: "mastery_manifestation",
      is_drift: false,
      mastery: "Scholar",
      tradition_score: 60,
      mastery_tier: "tradition",
      summary: "The canonical record supports scholarly practice.",
    }],
    recent_identity_events: [],
  };

  const model = getSectEvolutionViewModel(evolution);
  expect(model.supportedIdentityPatterns.map((state) => state.kind)).toEqual(["scholar"]);
  expect(model.discoveries).toEqual(evolution.recent_discoveries);
  expect(model.identitySummary?.memory_interpretation).toEqual(evolution.identity_summary.memory_interpretation);
});

test("Today founding recap preserves canonical counts, input ordering, and latest question", () => {
  const foundingEvents: Event[] = [
    { id: "founding-old", event_type: "teaching", severity: 0.2, occurred_at: "2026-10-01T08:00:00Z", context: { system: "founding_era", resolution_mode: "immediate", future_hook: "Older question." }, participants: [{ agent_id: "jun", role: "witness" }, { agent_id: "mei", role: "student" }] },
    { id: "founding-new", event_type: "teaching", severity: 0.4, occurred_at: "2026-10-02T08:00:00Z", context: { system: "founding_era", resolution_mode: "immediate", future_hook: "Latest question." }, participants: [{ agent_id: "jun", role: "student" }] },
    { id: "unrelated", event_type: "training", severity: 0.1, occurred_at: "2026-10-03T08:00:00Z", context: {}, participants: [] },
  ];
  const model = getFoundingRecapViewModel({ agents, events: foundingEvents, relationships });

  expect(model.completedFoundingActions).toBe(2);
  expect(model.latestCanonicalEvent?.id).toBe("unrelated");
  expect(model.foundingEvents.map((event) => event.id)).toEqual(["founding-old", "founding-new"]);
  expect(model.foundingPeople.map((agent) => agent.id)).toEqual(["mei", "jun"]);
  expect(model.foundingRelationshipChanges.map((entry) => entry.id)).toEqual(["bond-new"]);
  expect(model.foundingRelationshipChanges[0]).toMatchObject({ sourceName: "Jun Wei", targetName: "Mei" });
  expect(model.latestFoundingQuestion).toBe("Latest question.");
});

test("Today carries only the declared founding root and claimant into the response flow", () => {
  const opening = getTodayViewModel({
    agents,
    events: [{
      id: "opening-root",
      event_type: "ritual",
      occurred_at: "2026-11-04T08:00:00Z",
      context: {
        system: "founding_era",
        founding_situation: {
          schema_version: 1,
          situation_key: "founding.courtyard_record.v1",
          claimant_agent_id: "mei",
          elder_agent_id: "elder",
        },
        founding_situation_legacy_response_options: [
          { kind: "stay_with_them", label: "Stand beside Mei", description: "Stay to listen." },
        ],
        response_options: [
          { kind: "record_both_accounts", label: "Record both", description: "Preserve both claims." },
        ],
      },
      participants: [{ agent_id: "mei", role: "target" }, { agent_id: "elder", role: "witness" }],
    }],
    foundingSituationsEnabled: true,
  });

  expect(opening.foundingSituationRootEventId).toBe("opening-root");
  expect(opening.foundingSituationClaimantId).toBe("mei");
  expect(opening.responseOptions.map((option) => option.kind)).toEqual(["record_both_accounts"]);

  const disabledOpening = getTodayViewModel({
    agents,
    events: [{
      id: "opening-root",
      event_type: "ritual",
      occurred_at: "2026-11-04T08:00:00Z",
      context: {
        system: "founding_era",
        founding_situation: {
          schema_version: 1,
          situation_key: "founding.courtyard_record.v1",
          claimant_agent_id: "mei",
          elder_agent_id: "elder",
        },
        founding_situation_legacy_response_options: [
          { kind: "stay_with_them", label: "Stand beside Mei", description: "Stay to listen." },
        ],
        response_options: [
          { kind: "record_both_accounts", label: "Record both", description: "Preserve both claims." },
        ],
      },
      participants: [{ agent_id: "mei", role: "target" }, { agent_id: "elder", role: "witness" }],
    }],
    foundingSituationsEnabled: false,
  });
  expect(disabledOpening.foundingSituationRootEventId).toBeUndefined();
  expect(disabledOpening.responseOptions.map((option) => option.kind)).toEqual(["stay_with_them"]);

  const review = getTodayViewModel({
    agents,
    events: [{
      id: "review-scene",
      event_type: "ritual",
      occurred_at: "2026-11-04T08:00:01Z",
      context: {
        system: "founding_era",
        founding_situation_root_event_id: "opening-root",
        founding_situation_review: {
          schema_version: 1,
          situation_key: "founding.courtyard_record.v1",
          claimant_agent_id: "mei",
        },
        founding_situation_legacy_response_options: [
          { kind: "stay_with_them", label: "Drill Fundamental Stance", description: "Practice together." },
        ],
        response_options: [
          { kind: "complete_review", label: "Complete the review", description: "End the review without closing the dispute." },
          { kind: "dispute_preserved", label: "Preserve the dispute and close this thread", description: "Keep the factual disagreement unresolved." },
          { kind: "abandon_review", label: "Abandon the review", description: "End the review without choosing which account is correct." },
        ],
      },
      participants: [{ agent_id: "mei", role: "target" }, { agent_id: "elder", role: "witness" }],
    }],
    foundingSituationsEnabled: true,
  });

  expect(review.foundingSituationRootEventId).toBe("opening-root");
  expect(review.foundingSituationClaimantId).toBe("mei");
});

test("Story Issue mapping preserves explicit people and deduplicated canonical event links", () => {
  const issue: StoryIssue = {
    snapshot_id: "snapshot-1",
    policy_version: "story-issue-v1",
    as_of_simulation_date: "2026-11-02",
    main_story: {
      thread_id: "thread-1",
      status: "active",
      root_event_id: "event-root",
      source_event_ids: ["event-root", "event-latest", "event-latest"],
      participant_ids: ["mei", "missing-person", "mei"],
      unresolved_question: null,
      unresolved_consequence_event_id: "event-root",
      latest_event_id: "event-latest",
      latest_event_type: "conflict",
      occurred_at: "2026-11-02T08:00:00Z",
    },
    secondary_stories: [],
    character_updates: [{
      agent_id: "missing-update-person",
      source_event_id: "event-update",
      occurred_at: "2026-11-02T09:00:00Z",
    }],
  };

  const model = getStoryIssueViewModel(issue, [agents[1]]);

  expect(model.mainStory?.people.map((person) => person.name)).toEqual(["Mei", null]);
  expect(model.mainStory?.people.map((person) => person.id)).toEqual(["mei", "missing-person"]);
  expect(model.mainStory?.events.map((event) => event.id)).toEqual(["event-root", "event-latest"]);
  expect(model.characterUpdates[0].person.name).toBeNull();
  expect(model.hasUnresolvedPeople).toBe(true);
});

test("Diplomacy selector filters landmarks by region and feed by category", () => {
  const landmarks: RegionalLandmarkInfluence[] = [
    { landmark_id: "north-pass", landmark_name: "North Pass", region_name: "Northern Reach", dominant_affinity: "sword", status: "contested", sect_influence_shares: [], prestige_gravity: 10 },
    { landmark_id: "south-lake", landmark_name: "South Lake", region_name: "Southern Reach", dominant_affinity: "water", status: "unclaimed", sect_influence_shares: [], prestige_gravity: 5 },
  ];
  const worldFeed: WorldFeedItem[] = [
    { id: "discovery-1", feed_type: "discovery", title: "A hidden manual", summary: "A manual was found.", provenance_system: "exploration", occurred_at: "2026-10-28T08:00:00Z" },
    { id: "rival-1", feed_type: "rival_move", title: "Rival scouts", summary: "Scouts crossed the pass.", provenance_system: "rivalry", occurred_at: "2026-10-29T08:00:00Z" },
  ];

  const all = getDiplomacyViewModel({ landmarks, worldFeed, selectedRegion: "all", feedFilter: "all" });
  expect(all.distinctRegions).toEqual(["Northern Reach", "Southern Reach"]);
  expect(all.filteredLandmarks.map((landmark) => landmark.landmark_id)).toEqual(["north-pass", "south-lake"]);
  expect(all.filteredWorldFeed.map((item) => item.id)).toEqual(["discovery-1", "rival-1"]);

  const filtered = getDiplomacyViewModel({ landmarks, worldFeed, selectedRegion: "Northern Reach", feedFilter: "rival_move" });
  expect(filtered.filteredLandmarks.map((landmark) => landmark.landmark_id)).toEqual(["north-pass"]);
  expect(filtered.filteredWorldFeed.map((item) => item.id)).toEqual(["rival-1"]);
});

test("Diplomacy feed distinguishes no matches from unavailable stale records", () => {
  expect(getWorldFeedEmptyState({ itemCount: 0, hasData: true, loading: false, error: true })).toBe("empty");
  expect(getWorldFeedEmptyState({ itemCount: 0, hasData: false, loading: false, error: true })).toBe("unavailable");
  expect(getWorldFeedEmptyState({ itemCount: 0, hasData: false, loading: true, error: false })).toBe("loading");
});

test("Archive dossier treats cached data as available after a failed refresh", () => {
  expect(getArchiveDossierAvailability(true, false, true)).toBe("available");
  expect(getArchiveDossierAvailability(false, false, true)).toBe("unavailable");
  expect(getArchiveDossierAvailability(false, true, false)).toBe("loading");
});
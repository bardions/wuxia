import { expect, test } from "@playwright/test";
import { dedupeRelationshipHistory, deriveAgentRole, deriveAgentVignette, deriveRelationshipMeaning } from "../../lib/agent-identity";
import type { Agent, RelationshipHistoryEntry } from "../../lib/types";

const unrecordedAgent: Agent = {
  id: "agent-1",
  name: "Founding Elder",
  cultivation_stage: "foundation",
  loyalty: 0.5,
  qi_affinity: 1,
  traits: [{ role: "founding_elder" }],
};

test("role-only agents do not receive inferred biography", () => {
  const vignette = deriveAgentVignette(unrecordedAgent);
  expect(vignette.title).toBe("Founding Elder");
  expect(vignette.dilemma).toBe("");
  expect(vignette.fear).toBe("");
  expect(vignette.ambition).toBe("");
  expect(vignette.behaviorCue).toBe("");
  expect(vignette.relationshipStake).toBe("");
});

test("canonical role metadata overrides role-like words in a personal name", () => {
  const namedElderDisciple: Agent = {
    ...unrecordedAgent,
    name: "Elder Mei",
    traits: [{ role: "disciple" }],
  };

  expect(deriveAgentRole(namedElderDisciple)).toEqual({
    label: "Disciple",
    isMaster: false,
    isElder: false,
  });
});

test("missing role metadata does not infer an office from the name", () => {
  expect(deriveAgentRole({ ...unrecordedAgent, traits: [] })).toEqual({
    label: "Cultivator",
    isMaster: false,
    isElder: false,
  });
});

test("relationship score movement does not claim a relationship type transition", () => {
  const entry: RelationshipHistoryEntry = {
    id: "relationship-1",
    sect_id: "sect-1",
    source_agent_id: "agent-1",
    target_agent_id: "agent-2",
    relationship_event_id: "event-1",
    interaction_kind: "shared_training",
    score_before: 0,
    score_after: 8,
    delta: 8,
    old_type: "neutral",
    new_type: "neutral",
    story_hook: "",
    occurred_at: "2026-10-03T12:00:00Z",
  };

  const meaning = deriveRelationshipMeaning(entry);
  expect(meaning.directionLabel).toBe("Bond strengthened");
  expect(meaning.meaningText).toBe("Their relationship remains neutral; the bond strengthened.");
});

test("reciprocal relationship rows for one event render once", () => {
  const base: RelationshipHistoryEntry = {
    id: "relationship-1",
    sect_id: "sect-1",
    source_agent_id: "agent-1",
    target_agent_id: "agent-2",
    relationship_event_id: "event-1",
    interaction_kind: "shared_training",
    score_before: 0,
    score_after: 8,
    delta: 8,
    old_type: "neutral",
    new_type: "neutral",
    story_hook: "",
    occurred_at: "2026-10-03T12:00:00Z",
  };
  const reciprocal = { ...base, id: "relationship-2", source_agent_id: "agent-2", target_agent_id: "agent-1" };

  expect(dedupeRelationshipHistory([base, reciprocal], "agent-1")).toEqual([base]);
});
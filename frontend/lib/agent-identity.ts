import type { Agent, RelationshipHistoryEntry } from "./types";
import { resolveTerm, type TermTable } from "./terms";

export interface AgentRole {
  label: string;
  isMaster: boolean;
  isElder: boolean;
}

export function deriveAgentRole(agent: Agent, terms?: Partial<TermTable>): AgentRole {
  const role = (agent.traits || []).find(
    (trait) => typeof trait.role === "string" && trait.role.trim(),
  )?.role as string | undefined;
  const label = (key: Parameters<typeof resolveTerm>[1]) => resolveTerm(terms, key, { case: "title" });

  if (role === "sect_master") return { label: label("founder"), isMaster: true, isElder: true };
  if (role === "founding_elder") return { label: label("founding_elder"), isMaster: false, isElder: true };
  if (role === "disciple") return { label: label("disciple"), isMaster: false, isElder: false };
  if (!role) return { label: label("practitioner"), isMaster: false, isElder: false };

  return {
    label: role.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase()),
    isMaster: false,
    isElder: false,
  };
}

export interface AgentVignette {
  title: string;
  dilemma: string;
  fear: string;
  ambition: string;
  behaviorCue: string;
  relationshipStake: string;
  openingLine: string;
  summary: string;
}

export function deriveAgentVignette(agent: Agent): AgentVignette {
  const primaryTrait = (agent.traits || []).find(
    (trait) => typeof trait === "object" && trait !== null,
  ) || {};
  const role = typeof primaryTrait.role === "string" ? primaryTrait.role : "";
  const roleTitle = role.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
  const title = typeof primaryTrait.title === "string" ? primaryTrait.title : roleTitle;
  const explicitDilemma = typeof primaryTrait.dilemma === "string" ? primaryTrait.dilemma : undefined;
  const explicitFear = typeof primaryTrait.fear === "string" ? primaryTrait.fear : undefined;
  const explicitAmbition = typeof primaryTrait.ambition === "string" ? primaryTrait.ambition : undefined;
  const explicitBehaviorCue = typeof primaryTrait.behavior_cue === "string" ? primaryTrait.behavior_cue : undefined;
  const explicitRelationshipStake = typeof primaryTrait.relationship_stake === "string" ? primaryTrait.relationship_stake : undefined;
  const explicitOpeningLine = typeof primaryTrait.opening_line === "string" ? primaryTrait.opening_line : undefined;

  return {
    title,
    dilemma: explicitDilemma || "",
    fear: explicitFear || "",
    ambition: explicitAmbition || "",
    behaviorCue: explicitBehaviorCue || "",
    relationshipStake: explicitRelationshipStake || "",
    openingLine: explicitOpeningLine || "",
    summary: typeof primaryTrait.summary === "string" ? primaryTrait.summary : "",
  };
}

export interface RelationshipMeaning {
  directionLabel: string;
  directionTone: "positive" | "negative" | "neutral";
  meaningText: string;
  tensionHook?: string;
}

export function dedupeRelationshipHistory(
  entries: RelationshipHistoryEntry[],
  perspectiveAgentId?: string,
): RelationshipHistoryEntry[] {
  const byEventAndPair = new Map<string, RelationshipHistoryEntry>();
  for (const entry of entries) {
    const pair = [entry.source_agent_id, entry.target_agent_id].sort().join(":");
    const key = `${entry.relationship_event_id}:${pair}`;
    const existing = byEventAndPair.get(key);
    if (!existing || (perspectiveAgentId && entry.source_agent_id === perspectiveAgentId)) {
      byEventAndPair.set(key, entry);
    }
  }
  return [...byEventAndPair.values()].sort(
    (left, right) => new Date(right.occurred_at).getTime() - new Date(left.occurred_at).getTime(),
  );
}

export function deriveRelationshipMeaning(entry: RelationshipHistoryEntry): RelationshipMeaning {
  const delta = entry.delta;
  const isPositive = delta > 0;
  const isNegative = delta < 0;

  let directionLabel = "Relationship recorded";
  let directionTone: "positive" | "negative" | "neutral" = "neutral";
  if (isPositive) {
    directionLabel = delta >= 15 ? "Bond score rose significantly" : "Bond score increased";
    directionTone = "positive";
  } else if (isNegative) {
    directionLabel = delta <= -15 ? "Bond score fell significantly" : "Bond score decreased";
    directionTone = "negative";
  }

  const oldTypeClean = entry.old_type.replaceAll("_", " ");
  const newTypeClean = entry.new_type.replaceAll("_", " ");
  let meaningText = entry.old_type !== entry.new_type
    ? `Their relationship changed from ${oldTypeClean} to ${newTypeClean}.`
    : delta > 0
      ? `Their relationship remains ${newTypeClean}; the bond strengthened.`
      : delta < 0
        ? `Their relationship remains ${newTypeClean}; the bond weakened.`
        : `Their relationship remains ${newTypeClean}.`;
  if (entry.story_hook) {
    meaningText = entry.story_hook;
  }

  if (entry.old_type !== entry.new_type) {
    directionLabel = "Relationship changed";
  } else if (delta > 0) {
    directionLabel = "Bond strengthened";
  } else if (delta < 0) {
    directionLabel = "Bond weakened";
  }

  return {
    directionLabel,
    directionTone,
    meaningText,
    tensionHook: entry.story_hook || undefined,
  };
}

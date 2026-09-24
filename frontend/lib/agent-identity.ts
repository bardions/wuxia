import type { Agent, RelationshipHistoryEntry } from "./types";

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

const FOUNDING_ARCHETYPES: Record<string, AgentVignette> = {
  elder: {
    title: "Founding Elder",
    dilemma: "Watched an ancient archive burn in his youth; insists on disciplined rigor lest forgotten mistakes be repeated.",
    fear: "Seeing eager youths break their meridians on reckless shortcuts.",
    ambition: "Codify a pristine foundational canon and pass down uncorrupted techniques.",
    behaviorCue: "Inspects hand stances with unblinking scrutiny before speaking.",
    relationshipStake: "Demands obedience not out of pride, but out of memory of who was lost.",
    openingLine: "Form without discipline is mere flailing. Let us see if their breath matches their resolve.",
    summary: "Veteran mentor carrying the severe memory of past sect collapses.",
  },
  mei: {
    title: "Martial Disciple",
    dilemma: "Fled a disgraced merchant clan; practices past exhaustion because she has nowhere else to turn.",
    fear: "Being dismissed as unworthy of the sect's deeper arts.",
    ambition: "Master the soaring spear form and protect the first home that accepted her.",
    behaviorCue: "Wraps calloused knuckles tightly and avoids meeting an elder's gaze when uncertain.",
    relationshipStake: "Seeks Elder Ren's approval while quietly dreading his disappointment.",
    openingLine: "If I repeat the form ten more times before sundown, my hands will remember what my fear forgets.",
    summary: "Relentless spear practitioner practicing past exhaustion to secure her sanctuary.",
  },
  li_shen: {
    title: "Elemental Disciple",
    dilemma: "Carries an unpredictable fiery qi talent that surges when challenged; torn between cautious restraint and blazing ambition.",
    fear: "Losing control during a breakthrough and injuring a fellow disciple.",
    ambition: "Tame the inner flame and forge a signature technique recognized across the provinces.",
    behaviorCue: "Constantly rolls a warm copper token between his fingers when meditating.",
    relationshipStake: "Competes with Mei for first honors while secretly watching her back during drills.",
    openingLine: "The fire inside does not want to wait for tomorrow. But I will hold it if the Master commands.",
    summary: "Passionate fire-talent struggling to temper his inner flame with patience.",
  },
  han_zhen: {
    title: "Discipline Disciple",
    dilemma: "Prefers ancient commentary and diagram study over brute drills; feels out of place among weapon masters.",
    fear: "Being judged as fragile or useless in times of sect conflict.",
    ambition: "Decipher forgotten cultivation treatises and unlock the tactical edge of the lineage.",
    behaviorCue: "Annotates parchment margins even while resting between martial sets.",
    relationshipStake: "Relies on fellow disciples for physical protection while offering them strategic counsel.",
    openingLine: "Every stance is an equation written in balance. If the angle is correct, the strike cannot fail.",
    summary: "Insightful scholar seeking martial breakthroughs in ancient scripture.",
  },
  master: {
    title: "Sect Master",
    dilemma: "Must balance the immediate safety of raw recruits with the long-term survival of the mountain lineage.",
    fear: "Failing the founding vow before the young disciples take root.",
    ambition: "Forge an enduring legacy that outlasts the turmoil of the realm.",
    behaviorCue: "Speaks with quiet, deliberate authority.",
    relationshipStake: "Holds final responsibility for every soul sheltered under the sect roof.",
    openingLine: "The mountain wind asks nothing of us. Our disciples, however, will ask for everything we have.",
    summary: "Patriarch carrying the weight of the sect's founding charter.",
  },
};

export function deriveAgentVignette(agent: Agent): AgentVignette {
  const name = agent.name.toLowerCase();
  const traits = agent.traits || [];
  const primaryTrait = (traits.find((t) => typeof t === "object" && t !== null) || {}) as Record<string, unknown>;

  // Check if trait explicitly carries vignette fields
  const explicitDilemma = typeof primaryTrait.dilemma === "string" ? primaryTrait.dilemma : undefined;
  const explicitFear = typeof primaryTrait.fear === "string" ? primaryTrait.fear : undefined;
  const explicitAmbition = typeof primaryTrait.ambition === "string" ? primaryTrait.ambition : undefined;
  const explicitBehaviorCue = typeof primaryTrait.behavior_cue === "string" ? primaryTrait.behavior_cue : undefined;
  const explicitRelationshipStake = typeof primaryTrait.relationship_stake === "string" ? primaryTrait.relationship_stake : undefined;
  const explicitOpeningLine = typeof primaryTrait.opening_line === "string" ? primaryTrait.opening_line : undefined;

  // Determine key archetype fallback
  let fallback = FOUNDING_ARCHETYPES.mei;
  const role = typeof primaryTrait.role === "string" ? primaryTrait.role : "";

  if (role === "sect_master" || name.includes("master") || name.includes("patriarch")) {
    fallback = FOUNDING_ARCHETYPES.master;
  } else if (role === "founding_elder" || name.includes("elder") || name.includes("ren")) {
    fallback = FOUNDING_ARCHETYPES.elder;
  } else if (name.includes("li shen") || name.includes("elemental") || (primaryTrait.latent_affinity as any)?.category === "element") {
    fallback = FOUNDING_ARCHETYPES.li_shen;
  } else if (name.includes("han zhen") || name.includes("discipline") || name.includes("scholar") || (primaryTrait.latent_affinity as any)?.category === "discipline") {
    fallback = FOUNDING_ARCHETYPES.han_zhen;
  } else if (name.includes("mei") || name.includes("martial") || (primaryTrait.latent_affinity as any)?.category === "weapon") {
    fallback = FOUNDING_ARCHETYPES.mei;
  }

  return {
    title: (typeof primaryTrait.title === "string" && primaryTrait.title) || fallback.title,
    dilemma: explicitDilemma || fallback.dilemma,
    fear: explicitFear || fallback.fear,
    ambition: explicitAmbition || fallback.ambition,
    behaviorCue: explicitBehaviorCue || fallback.behaviorCue,
    relationshipStake: explicitRelationshipStake || fallback.relationshipStake,
    openingLine: explicitOpeningLine || fallback.openingLine,
    summary: fallback.summary,
  };
}

export interface RelationshipMeaning {
  directionLabel: string;
  directionTone: "positive" | "negative" | "neutral";
  meaningText: string;
  tensionHook?: string;
  scoreSummary: string;
}

export function deriveRelationshipMeaning(entry: RelationshipHistoryEntry): RelationshipMeaning {
  const delta = entry.delta;
  const isPositive = delta > 0;
  const isNegative = delta < 0;

  let directionLabel = "Social Alignment";
  let directionTone: "positive" | "negative" | "neutral" = "neutral";
  if (isPositive) {
    directionLabel = delta >= 15 ? "Deepening Bond" : "Growing Trust";
    directionTone = "positive";
  } else if (isNegative) {
    directionLabel = delta <= -15 ? "Rising Tension" : "Friction Surface";
    directionTone = "negative";
  }

  const newTypeClean = entry.new_type.replaceAll("_", " ");
  let meaningText = `Their shared history shifted to ${newTypeClean}.`;
  if (entry.story_hook) {
    meaningText = entry.story_hook;
  }

  const scoreSummary = `Bond Score: ${entry.score_before} → ${entry.score_after} (${delta >= 0 ? "+" : ""}${delta})`;

  return {
    directionLabel,
    directionTone,
    meaningText,
    tensionHook: entry.story_hook || undefined,
    scoreSummary,
  };
}

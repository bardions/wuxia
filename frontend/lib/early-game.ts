import type { Event, RelationshipHistoryEntry, Sect } from "./types";

export type RevealDay = 1 | 3 | 5 | 10 | 20;

export function getSectDay(sect?: Sect): number {
  const age = (sect as (Sect & { sect_age?: number; chronicle_day?: number }) | undefined)?.sect_age;
  const chronicleDay = (sect as (Sect & { sect_age?: number; chronicle_day?: number }) | undefined)?.chronicle_day;
  const day = age ?? chronicleDay;
  return typeof day === "number" && Number.isFinite(day) && day >= 1 ? Math.floor(day) : 1;
}

export function canReveal(day: number, threshold: RevealDay): boolean {
  return day >= threshold;
}

export function isEarlyGameRoute(pathname: string): boolean {
  return pathname === "/" || pathname.startsWith("/agents") || pathname.startsWith("/chronicles");
}

export interface MilestoneSummaryItem {
  label: string;
  completed: boolean;
  chapterRequirement?: number;
}

export interface MilestoneState {
  sectDay: number;
  completedFoundingCount: number;
  foundingChapter: number;
  isFoundingComplete: boolean;
  hasFirstRelationship: boolean;
  hasDecisionsUnlocked: boolean;
  hasAnnalsUnlocked: boolean;
  hasRealmUnlocked: boolean;
  currentActionLabel: string;
  nextUnlockLabel: string;
  milestoneSummaries: MilestoneSummaryItem[];
}

export function evaluateMilestones({
  sect,
  events = [],
  relationships = [],
}: {
  sect?: Sect;
  events?: Event[];
  relationships?: RelationshipHistoryEntry[];
}): MilestoneState {
  const sectDay = getSectDay(sect);
  const completedFoundingCount = events.filter(
    (event) => event.context?.system === "founding_era" && event.context?.resolution_mode === "immediate"
  ).length;

  const isFoundingComplete = completedFoundingCount >= 6 || sectDay >= 20;
  const foundingChapter = Math.min(6, completedFoundingCount + 1);

  const hasFirstRelationship =
    relationships.length > 0 ||
    events.some(
      (e) =>
        e.event_type === "relationship" ||
        e.context?.system === "relationship" ||
        Boolean(e.context?.relationship_consequence) ||
        Boolean(e.context?.actor_reaction) ||
        Boolean(e.context?.social_pressure)
    ) ||
    completedFoundingCount >= 2 ||
    sectDay >= 3;

  const hasDecisionsUnlocked =
    isFoundingComplete ||
    events.some((e) => e.context?.system === "decision" || e.event_type === "decision") ||
    sectDay >= 20;

  const hasAnnalsUnlocked =
    isFoundingComplete ||
    events.some(
      (e) =>
        e.context?.system === "annals" ||
        e.context?.system === "tournament" ||
        e.event_type === "tournament_match"
    ) ||
    sectDay >= 10;

  const rawPrestige =
    (sect as any)?.momentum_lifetime_total || (sect as any)?.prestige || 0;
  const hasRealmUnlocked =
    rawPrestige > 100 ||
    (sect?.tier && sect.tier !== "mortal") ||
    isFoundingComplete;

  let currentActionLabel = "Guide a disciple in Today's founding chapter.";
  if (isFoundingComplete) {
    currentActionLabel = "Review daily dispatches & direct sect training in Decisions.";
  } else if (foundingChapter <= 6) {
    currentActionLabel = `Complete Founding Chapter ${foundingChapter} of 6 in Today.`;
  }

  let nextUnlockLabel = "Full Realm & Daily Decisions after Chapter 6";
  if (!hasFirstRelationship) {
    nextUnlockLabel = "Social Bonds & Lineage Tree upon first guided training";
  } else if (!isFoundingComplete) {
    nextUnlockLabel = `Daily Decisions & Living Realm at Chapter 6 (${6 - completedFoundingCount} remaining)`;
  } else if (!hasRealmUnlocked) {
    nextUnlockLabel = "Provincial Diplomacy at >100 Prestige";
  } else {
    nextUnlockLabel = "All provincial systems unlocked";
  }

  const milestoneSummaries: MilestoneSummaryItem[] = [
    {
      label: "Founding Circle Gathered",
      completed: true,
      chapterRequirement: 1,
    },
    {
      label: "First Disciple Guided",
      completed: completedFoundingCount >= 1 || sectDay >= 2,
      chapterRequirement: 1,
    },
    {
      label: "Social Bonds Observed",
      completed: hasFirstRelationship,
      chapterRequirement: 2,
    },
    {
      label: "Lineage Path Declared",
      completed: completedFoundingCount >= 4 || isFoundingComplete,
      chapterRequirement: 4,
    },
    {
      label: "Founding Charter Sealed",
      completed: isFoundingComplete,
      chapterRequirement: 6,
    },
  ];

  return {
    sectDay,
    completedFoundingCount,
    foundingChapter,
    isFoundingComplete,
    hasFirstRelationship,
    hasDecisionsUnlocked,
    hasAnnalsUnlocked,
    hasRealmUnlocked,
    currentActionLabel,
    nextUnlockLabel,
    milestoneSummaries,
  };
}

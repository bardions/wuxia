import type { ResearchFocus } from "./types";

const STORAGE_KEY = "wuxia_pending_research_action";
const RESEARCH_FOCUS_CODES = new Set([
  "archive_records",
  "natural_observation",
  "methods_and_practice",
]);

export type PendingResearchAttempt = {
  playerId: string;
  sectId: string;
  actingAgentId: string | null;
  researchFocus: ResearchFocus | null;
  idempotencyKey: string;
};

export type PendingResearchAttemptRead =
  | { status: "ready"; attempt: PendingResearchAttempt | null }
  | { status: "invalid" }
  | { status: "unavailable" };

function isPendingResearchAttempt(value: unknown): value is PendingResearchAttempt {
  if (!value || typeof value !== "object") return false;
  const attempt = value as Record<string, unknown>;
  return (
    typeof attempt.playerId === "string" &&
    typeof attempt.sectId === "string" &&
    (attempt.actingAgentId === null || typeof attempt.actingAgentId === "string") &&
    (attempt.researchFocus === null ||
      (typeof attempt.researchFocus === "string" &&
        RESEARCH_FOCUS_CODES.has(attempt.researchFocus))) &&
    typeof attempt.idempotencyKey === "string" &&
    attempt.idempotencyKey.length >= 8 &&
    attempt.idempotencyKey.length <= 160
  );
}

export function readPendingResearchAttempt(
  playerId: string,
  sectId: string,
): PendingResearchAttemptRead {
  if (typeof window === "undefined") return { status: "unavailable" };

  let raw: string | null;
  try {
    raw = window.sessionStorage.getItem(STORAGE_KEY);
  } catch {
    return { status: "unavailable" };
  }
  if (raw === null) return { status: "ready", attempt: null };

  let value: unknown;
  try {
    value = JSON.parse(raw);
  } catch {
    return clearPendingResearchAttempt()
      ? { status: "invalid" }
      : { status: "unavailable" };
  }
  if (!isPendingResearchAttempt(value)) {
    return clearPendingResearchAttempt()
      ? { status: "invalid" }
      : { status: "unavailable" };
  }
  if (value.playerId !== playerId || value.sectId !== sectId) {
    return clearPendingResearchAttempt()
      ? { status: "ready", attempt: null }
      : { status: "unavailable" };
  }
  return { status: "ready", attempt: value };
}

export function savePendingResearchAttempt(attempt: PendingResearchAttempt): boolean {
  if (typeof window === "undefined") return false;
  try {
    window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(attempt));
    return true;
  } catch {
    return false;
  }
}

export function clearPendingResearchAttempt(idempotencyKey?: string): boolean {
  if (typeof window === "undefined") return false;
  try {
    if (idempotencyKey) {
      const raw = window.sessionStorage.getItem(STORAGE_KEY);
      if (raw !== null) {
        const value: unknown = JSON.parse(raw);
        if (
          isPendingResearchAttempt(value) &&
          value.idempotencyKey !== idempotencyKey
        ) {
          return true;
        }
      }
    }
    window.sessionStorage.removeItem(STORAGE_KEY);
    return true;
  } catch {
    return false;
  }
}

import { demoAgents, demoChronicles, demoEvents, demoEvolution, demoNotifications, demoPlayer, demoRelationships } from "./demo-data";
import { getCsrfToken } from "./csrf";
import type {
  Agent,
  Chronicle,
  Event,
  Notification,
  NotificationSummary,
  NotificationsQuery,
  Player,
  RelationshipHistoryEntry,
  SectActionPreview,
  SectActionResult,
  SectEvolution,
} from "./types";

const apiUrl = process.env.NEXT_PUBLIC_API_URL;
const demoMode = process.env.NEXT_PUBLIC_DEMO_MODE === "true";

async function request<T>(path: string): Promise<T> {
  if (demoMode) throw new Error("API_NOT_CONFIGURED");
  const response = await fetch(`/api/backend${path}`, { credentials: "include" });
  if (response.status === 401) {
    window.location.assign(`/session-expired?next=${encodeURIComponent(window.location.pathname)}`);
    throw new Error("AUTH_REQUIRED");
  }
  if (!response.ok) {
    let message = `API_${response.status}`;
    try {
      const payload = await response.json();
      if (typeof payload?.detail === "string") message = payload.detail;
      else if (typeof payload?.message === "string") message = payload.message;
      else if (typeof payload?.error === "string") message = payload.error;
    } catch {
      // Fall back to the HTTP status code when the server returns a non-JSON payload.
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

function withQuery(path: string, params: Record<string, string | number | boolean | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined) continue;
    search.set(key, String(value));
  }
  const query = search.toString();
  return query ? `${path}?${query}` : path;
}

export function mutationErrorFromResponse(response: Response): string {
  if (response.status === 401) {
    window.location.assign(`/session-expired?next=${encodeURIComponent(window.location.pathname)}`);
    return "Your session expired. Please sign in again.";
  }
  if (response.status === 409) {
    return "This action was already recorded. Please retry with a fresh decision or refresh the page.";
  }
  if (response.status === 422) {
    return "The action could not be validated for the current sect state. Review the decision and try again.";
  }
  return `The action could not be completed (${response.status}). Please try again.`;
}

function mutationHeaders(): Record<string, string> {
  const headers: Record<string, string> = { "content-type": "application/json" };
  const csrfToken = getCsrfToken();
  if (csrfToken) {
    headers["x-csrf-token"] = csrfToken;
  }
  return headers;
}

export async function getPlayer(): Promise<Player> {
  if (demoMode) return demoPlayer;
  return request<Player>("/api/v1/player");
}
export async function getChronicles(sectId?: string): Promise<Chronicle[]> {
  if (demoMode) return demoChronicles;
  return request<Chronicle[]>(`/api/v1/chronicle${sectId ? `?sect_id=${sectId}` : ""}`);
}
export async function getEvents(sectId?: string): Promise<Event[]> {
  if (demoMode) return demoEvents;
  return request<Event[]>(`/api/v1/events${sectId ? `?sect_id=${sectId}` : ""}`);
}
export async function getAgents(sectId?: string): Promise<Agent[]> {
  if (demoMode) return demoAgents;
  return request<Agent[]>(`/api/v1/agents${sectId ? `?sect_id=${sectId}` : ""}`);
}
export async function getNotifications(): Promise<Notification[]> {
  if (demoMode) return demoNotifications;
  return request<Notification[]>("/api/v1/notifications");
}
export async function getNotificationsPage(query: NotificationsQuery = {}): Promise<Notification[]> {
  if (demoMode) return demoNotifications;
  return request<Notification[]>(
    withQuery("/api/v1/notifications", {
      page: query.page ?? 1,
      page_size: query.pageSize ?? 25,
      include_dismissed: query.includeDismissed ?? false,
    })
  );
}
export async function getNotificationSummary(): Promise<NotificationSummary> {
  if (demoMode) return { unread_count: demoNotifications.filter((notification) => notification.unread).length };
  return request<NotificationSummary>("/api/v1/notifications/summary");
}

export async function setNotificationState({
  eventId,
  action,
  idempotencyKey,
}: {
  eventId: string;
  action: "acknowledge" | "dismiss";
  idempotencyKey: string;
}): Promise<void> {
  const response = await fetch(`/api/backend/api/v1/notifications/${eventId}/${action}`, {
    method: "POST",
    credentials: "include",
    headers: {
      ...mutationHeaders(),
      "Idempotency-Key": idempotencyKey,
    },
  });
  if (!response.ok) throw new Error(mutationErrorFromResponse(response));
}

export async function setNotificationsBatchState({
  eventIds,
  action,
  idempotencyKey,
}: {
  eventIds: string[];
  action: "acknowledge" | "dismiss";
  idempotencyKey: string;
}): Promise<void> {
  const response = await fetch(`/api/backend/api/v1/notifications/${action}/batch`, {
    method: "POST",
    credentials: "include",
    headers: {
      ...mutationHeaders(),
      "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify({ event_ids: eventIds }),
  });
  if (!response.ok) throw new Error(mutationErrorFromResponse(response));
}

export async function getRelationshipHistory(sectId?: string): Promise<RelationshipHistoryEntry[]> {
  if (demoMode) return demoRelationships;
  return request<RelationshipHistoryEntry[]>(`/api/v1/relationships/history${sectId ? `?sect_id=${sectId}` : ""}`);
}
export async function getSectEvolution(sectId: string): Promise<SectEvolution> {
  if (demoMode) return demoEvolution;
  return request<SectEvolution>(`/api/v1/sects/${sectId}/evolution`);
}

export async function executeSectAction({ sectId, action, idempotencyKey }: { sectId: string; action: string; idempotencyKey: string }): Promise<SectActionResult> {
  if (demoMode) {
    return { sect_id: sectId, player_id: "demo-player", action, cost: action === "research" ? 20 : action === "expedition" ? 15 : 10, momentum_before: 72, momentum_after: action === "research" ? 52 : action === "expedition" ? 57 : 62, qi_current: 0, momentum_current: action === "research" ? 52 : action === "expedition" ? 57 : 62, occurred_at: new Date().toISOString() };
  }
  const response = await fetch("/api/backend/api/v1/sect-actions", {
    method: "POST",
    credentials: "include",
    headers: {
      ...mutationHeaders(),
      "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify({ sect_id: sectId, action, sect_size: 1, efficiency_bonus: 0 }),
  });
  if (response.status === 401) {
    window.location.assign(`/session-expired?next=${encodeURIComponent(window.location.pathname)}`);
    throw new Error("AUTH_REQUIRED");
  }
  if (!response.ok) {
    let message = mutationErrorFromResponse(response);
    try {
      const payload = await response.json();
      if (typeof payload?.detail === "string") message = payload.detail;
      else if (typeof payload?.message === "string") message = payload.message;
      else if (typeof payload?.error === "string") message = payload.error;
    } catch {
      // Ignore non-JSON errors and keep the friendly fallback message.
    }
    throw new Error(message);
  }
  return response.json() as Promise<SectActionResult>;
}

export async function previewSectAction({ sectId, action, sectSize = 1, efficiencyBonus = 0 }: { sectId: string; action: string; sectSize?: number; efficiencyBonus?: number }): Promise<SectActionPreview> {
  if (demoMode) return { sect_id: sectId, action, cost: action === "research" ? 20 : action === "expedition" ? 15 : 10, momentum_before: 72, momentum_after: 62, can_execute: true, expected_outcomes: ["A canonical sect action will be recorded."], risks: ["Other priorities receive less relative attention."], impacted_factions: [] };
  const response = await fetch(`/api/backend/api/v1/sects/${sectId}/actions/preview`, {
    method: "POST",
    credentials: "include",
    headers: mutationHeaders(),
    body: JSON.stringify({ action, sect_size: sectSize, efficiency_bonus: efficiencyBonus }),
  });
  if (!response.ok) {
    let message = `API_${response.status}`;
    try {
      const payload = await response.json();
      if (typeof payload?.detail === "string") message = payload.detail;
      else if (typeof payload?.message === "string") message = payload.message;
      else if (typeof payload?.error === "string") message = payload.error;
    } catch {
      // Ignore non-JSON errors.
    }
    throw new Error(message);
  }
  return response.json() as Promise<SectActionPreview>;
}

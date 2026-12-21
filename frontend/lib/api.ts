import { z } from "zod";
import {
  demoAgents,
  demoChronicles,
  demoEpochSummary,
  demoEvents,
  demoEvolution,
  demoNotifications,
  demoPlayer,
  demoPublicSectDossier,
  demoRegionalLandmarks,
  demoRelationships,
  demoRivalSects,
  demoSnapshots,
  demoTreaties,
  demoWorldFeed,
} from "./demo-data";
import { ApiClientError, mutationErrorMessage, toApiClientError } from "./api-client";
import { getCsrfToken } from "./csrf";
import { getCacheOwner, purgeCacheOnAccountChange } from "./purge-user-cache";
import { DEFAULT_TERMS, type SectTerms } from "./terms";
import {
  EventConsequencesSchema,
  AgentDevelopmentSchema,
  EventSchema,
  HistoricalExpeditionSchema,
  HistoricalRouteSchema,
  HistoricalSiteSchema,
  SafeRetreatResultSchema,
  PhysicalChallengesSchema,
  PhysicalChallengeResultSchema,
  PlayerSchema,
  SectActionLifecycleSchema,
  SectActionPreviewSchema,
  SectActionResultSchema,
  StoryIssueSchema,
  parseApiPayload,
} from "./api-schemas";
import type {
  Agent,
  AgentDevelopment,
  AgentMemory,
  Chronicle,
  DailyChronicle,
  Event,
  EventConsequences,
  HistoricalEpochSummary,
  HistoricalExpedition,
  HistoricalRoute,
  HistoricalSite,
  SafeRetreatResult,
  OperationalDashboard,
  Notification,
  NotificationSummary,
  NotificationsQuery,
  Player,
  PublicSectDossier,
  RegionalLandmarkInfluence,
  RelationshipHistoryEntry,
  ResearchFocus,
  RivalSectRelation,
  SeasonalRealmSnapshot,
  SectActionPreview,
  SectActionLifecycle,
  SectActionResult,
  StoryIssue,
  SectCulture,
  SectEvolution,
  Treaty,
  WorldFeedItem,
} from "./types";

const demoMode = process.env.NEXT_PUBLIC_DEMO_MODE === "true";

export async function getPhysicalChallenges(sectId: string) {
  if (demoMode || !navigator.onLine) throw new Error("Physical challenges are online-only.");
  const response = await fetch(`/api/backend/api/v1/sects/${encodeURIComponent(sectId)}/physical-challenges`, {
    credentials: "include", cache: "no-store",
  });
  if (!response.ok) throw await toApiClientError(response);
  return parseApiPayload(PhysicalChallengesSchema, await response.json(), "Physical challenges");
}

export async function completePhysicalChallenge(input: {
  sectId: string; performerAgentId: string; challengeId: string; idempotencyKey: string;
}) {
  if (demoMode || !navigator.onLine) throw new Error("Physical challenges are online-only.");
  return requestMutationValidated({
    path: `/api/v1/sects/${encodeURIComponent(input.sectId)}/physical-challenges`,
    body: { performer_agent_id: input.performerAgentId, challenge_id: input.challengeId },
    idempotencyKey: input.idempotencyKey,
  }, PhysicalChallengeResultSchema, "Physical challenge result");
}

async function request<T>(path: string): Promise<T> {
  if (demoMode) throw new Error("API_NOT_CONFIGURED");
  const cacheOwner = getCacheOwner();
  const response = await fetch(`/api/backend${path}`, {
    credentials: "include",
    headers: cacheOwner ? { "x-wuxia-cache-owner": cacheOwner } : undefined,
  });
  if (!response.ok) {
    throw await toApiClientError(response);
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
  return mutationErrorMessage(new ApiClientError(response.status, `HTTP_${response.status}`, ""));
}

function mutationHeaders(): Record<string, string> {
  const headers: Record<string, string> = { "content-type": "application/json" };
  const csrfToken = getCsrfToken();
  if (csrfToken) {
    headers["x-csrf-token"] = csrfToken;
  }
  return headers;
}

async function requestMutation<T>({
  path,
  method = "POST",
  body,
  idempotencyKey,
}: {
  path: string;
  method?: "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  idempotencyKey?: string;
}): Promise<T> {
  const headers: Record<string, string> = mutationHeaders();
  if (idempotencyKey) {
    headers["Idempotency-Key"] = idempotencyKey;
  }

  const response = await fetch(`/api/backend${path}`, {
    method,
    credentials: "include",
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (!response.ok) {
    throw await toApiClientError(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

async function requestValidated<T>(path: string, schema: Parameters<typeof parseApiPayload<T>>[0], resource: string): Promise<T> {
  return parseApiPayload(schema, await request<unknown>(path), resource);
}

async function requestMutationValidated<T>(
  options: Parameters<typeof requestMutation<unknown>>[0],
  schema: Parameters<typeof parseApiPayload<T>>[0],
  resource: string,
): Promise<T> {
  return parseApiPayload(schema, await requestMutation<unknown>(options), resource);
}

function parseDemo<T>(payload: unknown, schema: Parameters<typeof parseApiPayload<T>>[0], resource: string): T {
  return parseApiPayload(schema, payload, `${resource} demo fixture`);
}

export async function getPlayer(): Promise<Player> {
  if (demoMode) return parseDemo(demoPlayer, PlayerSchema, "Player");
  const player = await requestValidated("/api/v1/player", PlayerSchema, "Player");
  await purgeCacheOnAccountChange(player.id);
  return player;
}
export async function getChronicles(sectId?: string): Promise<Chronicle[]> {
  if (demoMode) return demoChronicles;
  return request<Chronicle[]>(`/api/v1/chronicle${sectId ? `?sect_id=${sectId}` : ""}`);
}
export async function getDailyChronicles(sectId: string): Promise<DailyChronicle[]> {
  if (demoMode) return [];
  return request<DailyChronicle[]>(`/api/v1/daily-chronicles?sect_id=${sectId}`);
}
export async function getAgentMemories(
  agentId: string,
  query: { limit?: number; offset?: number } = {},
): Promise<AgentMemory[]> {
  if (demoMode) return [];
  const limit = query.limit ?? 50;
  const offset = query.offset ?? 0;
  return request<AgentMemory[]>(`/api/v1/agents/${agentId}/memories?limit=${limit}&offset=${offset}`);
}
export async function getAgentDevelopment(agentId: string, signal?: AbortSignal): Promise<AgentDevelopment> {
  if (demoMode) {
    return {
      wisdom: {
        status: "not_started",
        value: null,
        max_value: 100,
        recent_changes: [],
        history_truncated: false,
      },
    };
  }
  const response = await fetch(`/api/backend/api/v1/agents/${encodeURIComponent(agentId)}/development`, {
    credentials: "include",
    cache: "no-store",
    signal,
  });
  if (!response.ok) throw await toApiClientError(response);
  return parseApiPayload(AgentDevelopmentSchema, await response.json(), "Character development");
}
export async function getEvents(sectId?: string): Promise<Event[]> {
  const schema = z.array(EventSchema);
  if (demoMode) return parseDemo(demoEvents, schema, "Event list");
  return requestValidated(`/api/v1/events${sectId ? `?sect_id=${sectId}` : ""}`, schema, "Event list");
}
export async function getEventConsequences(eventId: string): Promise<EventConsequences> {
  if (demoMode) {
    const event = demoEvents.find((item) => item.id === eventId);
    if (!event) throw new Error("Event record not found.");
    return parseDemo({
      event, linked_events: [], memories: [], journals: [], daily_chronicles: [], truncated: false,
      relationships: demoRelationships.filter((item) => item.relationship_event_id === eventId),
      chronicles: demoChronicles.filter((item) => item.event_id === eventId),
    }, EventConsequencesSchema, "Event consequences");
  }
  return requestValidated(`/api/v1/events/${encodeURIComponent(eventId)}/consequences`, EventConsequencesSchema, "Event consequences");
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
  await requestMutation<void>({
    path: `/api/v1/notifications/${eventId}/${action}`,
    idempotencyKey,
  });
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
  await requestMutation<void>({
    path: `/api/v1/notifications/${action}/batch`,
    body: { event_ids: eventIds },
    idempotencyKey,
  });
}

export async function getRelationshipHistory(sectId?: string): Promise<RelationshipHistoryEntry[]> {
  if (demoMode) return demoRelationships;
  return request<RelationshipHistoryEntry[]>(`/api/v1/relationships/history${sectId ? `?sect_id=${sectId}` : ""}`);
}
export async function getSectEvolution(sectId: string): Promise<SectEvolution> {
  if (demoMode) return demoEvolution;
  return request<SectEvolution>(`/api/v1/sects/${sectId}/evolution`);
}
export async function getStoryIssue(sectId: string): Promise<StoryIssue> {
  const demoIssue: StoryIssue = {
    snapshot_id: "00000000-0000-4000-8000-000000000001",
    policy_version: "story-issue-v1",
    as_of_simulation_date: null,
    main_story: null,
    secondary_stories: [],
    character_updates: [],
  };
  if (demoMode) return parseDemo(demoIssue, StoryIssueSchema, "Story Issue");
  return requestValidated(`/api/v1/sects/${sectId}/story-issue`, StoryIssueSchema, "Story Issue");
}

export type StoryIssueInteraction = "viewed" | "source_opened" | "person_opened" | "comprehension_clear" | "comprehension_unclear";

export async function recordStoryIssueInteraction(
  sectId: string,
  issue: StoryIssue,
  interaction: StoryIssueInteraction,
): Promise<void> {
  if (demoMode) return;
  await requestMutation({
    path: `/api/v1/sects/${sectId}/story-issue/interactions`,
    body: { snapshot_id: issue.snapshot_id, policy_version: issue.policy_version, interaction },
  });
}
export async function getSectTerms(sectId: string): Promise<SectTerms> {
  if (demoMode) return { sect_id: sectId, pack_key: null, pack_version: null, terms: DEFAULT_TERMS };
  return request<SectTerms>(`/api/v1/sects/${sectId}/terms`);
}

export async function getSectCulture(sectId: string): Promise<SectCulture | null> {
  if (demoMode) return null;
  try {
    const response = await fetch(
      `/api/backend/api/v1/sects/culture?sect_id=${encodeURIComponent(sectId)}`,
      { credentials: "include" },
    );
    if (!response.ok) return null;
    return (await response.json()) as SectCulture | null;
  } catch {
    return null;
  }
}

export async function executeSectAction({ sectId, action, targetAgentId, actingAgentId, researchFocus, responseKind, idempotencyKey }: { sectId: string; action: string; targetAgentId?: string; actingAgentId?: string; researchFocus?: ResearchFocus; responseKind?: string; idempotencyKey: string }): Promise<SectActionResult> {
  if (demoMode) {
    const cost =
      action === "research" ? 20 :
      action === "prestige_contest" ? 22 :
      action === "split_expedition" ? 18 :
      action === "grouped_expedition" ? 12 :
      action === "expedition" ? 15 :
      10;
    const momentumAfter = Math.max(0, 72 - cost);
    return parseDemo({ sect_id: sectId, player_id: "demo-player", action, cost, momentum_before: 72, momentum_after: momentumAfter, qi_current: 0, momentum_current: momentumAfter, occurred_at: new Date().toISOString(), acting_agent_id: actingAgentId, research_focus: researchFocus, consequence: "The chosen disciple stayed after the others left. The first promise has become part of today's story.", relationship_consequence: "The disciple and elder now carry this moment between them." }, SectActionResultSchema, "Sect action result");
  }
  return requestMutationValidated({
    path: "/api/v1/sect-actions",
    body: { sect_id: sectId, action, target_agent_id: targetAgentId, acting_agent_id: actingAgentId, research_focus: researchFocus, response_kind: responseKind },
    idempotencyKey,
  }, SectActionResultSchema, "Sect action result");
}

export async function executeFoundingSituationResponse({ sectId, rootEventId, responseKind, reviewDisposition, idempotencyKey }: { sectId: string; rootEventId: string; responseKind: string; reviewDisposition?: "dispute_preserved"; idempotencyKey: string }): Promise<SectActionResult> {
  if (demoMode) {
    const consequences: Record<string, string> = {
      defer_for_review: "The entry remains unchanged and the correction stays pending review; it is not rejected.",
      complete_review: "The review process is complete; the factual disagreement remains unresolved.",
      dispute_preserved: "Both accounts are preserved as disputed; neither claim is confirmed.",
      abandon_review: "The review was explicitly abandoned; neither account is confirmed.",
      record_both_accounts: "Both accounts are preserved as disputed; neither claim is confirmed.",
    };
    const consequence = consequences[responseKind] ?? "The founding response was recorded.";
    return parseDemo({
      sect_id: sectId,
      player_id: "demo-player",
      action: "founding_response",
      cost: 0,
      momentum_before: 72,
      momentum_after: 72,
      qi_current: 0,
      momentum_current: 72,
      occurred_at: new Date().toISOString(),
      response_kind: responseKind,
      status: "resolved",
      timing_era: "immediate",
      consequence,
      what_changed: consequence,
    }, SectActionResultSchema, "Founding response");
  }
  return requestMutationValidated({
    path: "/api/v1/founding-situations/responses",
    body: {
      sect_id: sectId,
      schema_version: 1,
      situation_key: "founding.courtyard_record.v1",
      root_event_id: rootEventId,
      response_kind: responseKind,
      ...(reviewDisposition ? { review_disposition: reviewDisposition } : {}),
    },
    idempotencyKey,
  }, SectActionResultSchema, "Founding response");
}

export async function completeArrivalLetter(idempotencyKey?: string): Promise<{ completed_at: string }> {
  if (demoMode) return { completed_at: new Date().toISOString() };
  return requestMutation<{ completed_at: string }>({ path: "/api/v1/player/onboarding/arrival-letter", idempotencyKey });
}

export async function getActiveSectActions(sectId?: string): Promise<SectActionLifecycle[]> {
  if (!sectId) return [];
  const schema = z.array(SectActionLifecycleSchema);
  if (demoMode) return parseDemo([], schema, "Active sect actions");
  return requestValidated(`/api/v1/sect-actions/active?sect_id=${sectId}`, schema, "Active sect actions");
}

export async function getSectActionStatus(actionId: string): Promise<SectActionLifecycle> {
  const schema = SectActionLifecycleSchema;
  if (demoMode) {
    return parseDemo({
      id: actionId, sect_id: "demo-sect", action: "research", status: "committed",
      timing_era: "early_sect", submitted_at: new Date().toISOString(),
      expected_return_at: new Date().toISOString(), completed_at: null,
    }, schema, "Sect action status");
  }
  return requestValidated(`/api/v1/sect-actions/${encodeURIComponent(actionId)}`, schema, "Sect action status");
}

export async function getHistoricalSites(sectId: string): Promise<HistoricalSite[]> {
  const schema = z.array(HistoricalSiteSchema);
  if (demoMode) return parseDemo([], schema, "Historical sites");
  return requestValidated(`/api/v1/sects/${sectId}/historical-sites`, schema, "Historical sites");
}

export async function getHistoricalExpeditions(sectId: string): Promise<HistoricalExpedition[]> {
  const schema = z.array(HistoricalExpeditionSchema);
  if (demoMode) return parseDemo([], schema, "Historical expeditions");
  const cacheOwner = getCacheOwner();
  const response = await fetch(`/api/backend/api/v1/sects/${sectId}/expeditions`, {
    credentials: "include",
    cache: "no-store",
    headers: cacheOwner ? { "x-wuxia-cache-owner": cacheOwner } : undefined,
  });
  if (!response.ok) throw await toApiClientError(response);
  return parseApiPayload(schema, await response.json(), "Historical expeditions");
}

export async function getExplorationRoutes(sectId: string, siteId: string): Promise<HistoricalRoute[]> {
  if (demoMode) throw new Error("Exploration routes are unavailable in demo mode.");
  const cacheOwner = getCacheOwner();
  const response = await fetch(`/api/backend/api/v1/sects/${sectId}/historical-sites/${siteId}/routes`, {
    credentials: "include",
    cache: "no-store",
    headers: cacheOwner ? { "x-wuxia-cache-owner": cacheOwner } : undefined,
  });
  if (!response.ok) throw await toApiClientError(response);
  return parseApiPayload(z.array(HistoricalRouteSchema), await response.json(), "Exploration routes");
}

export async function recordExplorationRoute(
  sectId: string,
  siteId: string,
  detectionKind?: "clue" | "hazard",
): Promise<HistoricalRoute> {
  if (demoMode) throw new Error("Exploration routes are unavailable in demo mode.");
  return requestMutationValidated({
    path: `/api/v1/sects/${sectId}/historical-sites/${siteId}/routes`,
    body: detectionKind ? { detection_kind: detectionKind } : {},
    idempotencyKey: crypto.randomUUID(),
  }, HistoricalRouteSchema, "Exploration route");
}

export async function submitHistoricalExpedition({
  sectId,
  siteId,
  leaderAgentId,
  memberAgentIds,
  recoveryAgentId,
  detectorAgentId,
  strategy,
  routeId,
  idempotencyKey,
}: {
  sectId: string;
  siteId: string;
  leaderAgentId: string;
  memberAgentIds: string[];
  recoveryAgentId?: string;
  detectorAgentId?: string;
  strategy: "split" | "grouped";
  routeId?: string;
  idempotencyKey: string;
}): Promise<HistoricalExpedition> {
  if (demoMode) throw new Error("Historical expeditions are unavailable in demo mode.");
  return requestMutationValidated({
    path: `/api/v1/sects/${sectId}/historical-sites/${siteId}/expeditions`,
    body: {
      leader_agent_id: leaderAgentId,
      member_agent_ids: memberAgentIds,
      ...(recoveryAgentId ? { recovery_agent_id: recoveryAgentId } : {}),
      ...(detectorAgentId ? { detector_agent_id: detectorAgentId } : {}),
      ...(routeId ? { route_id: routeId } : {}),
      strategy,
    },
    idempotencyKey,
  }, HistoricalExpeditionSchema, "Historical expedition");
}

export async function recordHistoricalExpeditionResultViewed(sectId: string, submissionId: string): Promise<void> {
  await requestMutation<void>({
    path: `/api/v1/sects/${sectId}/expeditions/${submissionId}/viewed`,
  });
}

export async function submitSafeRetreat(input: {
  sectId: string; submissionId: string; exposureId: string;
  responderAgentId: string; idempotencyKey: string;
}): Promise<SafeRetreatResult> {
  if (demoMode || !navigator.onLine) throw new Error("Safe retreat is online-only.");
  return requestMutationValidated({
    path: `/api/v1/sects/${input.sectId}/expedition-submissions/${input.submissionId}/exposures/${input.exposureId}/safe-retreat`,
    body: { responder_agent_id: input.responderAgentId },
    idempotencyKey: input.idempotencyKey,
  }, SafeRetreatResultSchema, "Safe retreat");
}

export async function previewSectAction({ sectId, action }: { sectId: string; action: string }): Promise<SectActionPreview> {
  if (demoMode) {
    const cost =
      action === "research" ? 20 :
      action === "prestige_contest" ? 22 :
      action === "split_expedition" ? 18 :
      action === "grouped_expedition" ? 12 :
      action === "expedition" ? 15 :
      10;
    return parseDemo({ sect_id: sectId, action, cost, momentum_before: 72, momentum_after: Math.max(0, 72 - cost), can_execute: true, timing_era: "early_sect", estimated_return_at: null, expected_outcomes: ["A canonical sect action will be recorded."], risks: ["Other priorities receive less relative attention."], impacted_factions: [] }, SectActionPreviewSchema, "Sect action preview");
  }
  return requestMutationValidated({
    path: `/api/v1/sects/${sectId}/actions/preview`,
    body: { action },
  }, SectActionPreviewSchema, "Sect action preview");
}

export async function updateSectName({ sectId, name }: { sectId: string; name: string }): Promise<void> {
  if (demoMode) return;
  await requestMutation<void>({
    path: `/api/v1/sects/${sectId}/name`,
    method: "PATCH",
    body: { name },
  });
}

export async function getTreaties(sectId?: string): Promise<Treaty[]> {
  if (demoMode) return demoTreaties;
  return request<Treaty[]>(`/api/v1/diplomacy/treaties${sectId ? `?sect_id=${sectId}` : ""}`);
}

export async function getRegionalLandmarks(): Promise<RegionalLandmarkInfluence[]> {
  if (demoMode) return demoRegionalLandmarks;
  return request<RegionalLandmarkInfluence[]>("/api/v1/diplomacy/landmarks");
}

export async function getSnapshots(): Promise<SeasonalRealmSnapshot[]> {
  if (demoMode) return demoSnapshots;
  return request<SeasonalRealmSnapshot[]>("/api/v1/archive/snapshots");
}

export async function getEpochSummary(): Promise<HistoricalEpochSummary> {
  if (demoMode) return demoEpochSummary;
  return request<HistoricalEpochSummary>("/api/v1/archive/epoch-summary");
}

export async function proposeTreaty({
  initiatorSectId,
  targetSectId,
  kind,
  durationDays = 30,
  sharedMastery,
  idempotencyKey,
}: {
  initiatorSectId: string;
  targetSectId: string;
  kind: string;
  durationDays?: number;
  sharedMastery?: string;
  idempotencyKey: string;
}): Promise<Treaty> {
  if (demoMode) {
    const newTreaty: Treaty = {
      id: `treaty-${Date.now()}`,
      kind: kind as never,
      initiator_sect_id: initiatorSectId,
      initiator_sect_name: "The Quiet Mountain Sect",
      target_sect_id: targetSectId,
      target_sect_name: "Rival Sect",
      status: "active",
      proposed_at: new Date().toISOString(),
      expires_at: new Date(Date.now() + durationDays * 86400000).toISOString(),
      duration_days: durationDays,
      days_remaining: durationDays,
      shared_mastery: sharedMastery,
      trade_yield_bonus: kind === "trade_agreement" ? 0.15 : 0.0,
      breach_penalty_score: 50,
      notes: `Newly proposed ${kind} in effect.`,
    };
    demoTreaties.unshift(newTreaty);
    return newTreaty;
  }
  return requestMutation<Treaty>({
    path: "/api/v1/diplomacy/treaties/propose",
    body: {
      initiator_sect_id: initiatorSectId,
      target_sect_id: targetSectId,
      kind,
      duration_days: durationDays,
      shared_mastery: sharedMastery,
    },
    idempotencyKey,
  });
}

export async function getOperationalDashboard(metricDate: string): Promise<OperationalDashboard> {
  return request<OperationalDashboard>(withQuery("/api/v1/admin/events/metrics/operational-dashboard", { metric_date: metricDate }));
}

export async function getRivalSects(sectId?: string): Promise<RivalSectRelation[]> {
  if (demoMode) return demoRivalSects;
  return request<RivalSectRelation[]>(`/api/v1/diplomacy/rivals${sectId ? `?sect_id=${sectId}` : ""}`);
}

export async function getWorldFeed(sectId?: string): Promise<WorldFeedItem[]> {
  if (demoMode) return demoWorldFeed;
  return request<WorldFeedItem[]>(`/api/v1/realm/world-feed${sectId ? `?sect_id=${sectId}` : ""}`);
}

export async function getPublicSectDossier(sectId?: string): Promise<PublicSectDossier> {
  if (demoMode) return demoPublicSectDossier;
  return request<PublicSectDossier>(`/api/v1/sects/${sectId}/public-dossier`);
}

"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { evaluateMilestones } from "@/lib/early-game";
import { useMemo } from "react";
import {
	getPhysicalChallenges,
	completePhysicalChallenge,
	executeFoundingSituationResponse,
	executeSectAction,
	previewSectAction,
	completeArrivalLetter,
	getActiveSectActions,
	getSectActionStatus,
	getAgents,
	getChronicles,
	getEpochSummary,
	getAgentMemories,
	getAgentDevelopment,
	getDailyChronicles,
	getEvents,
	getStoryIssue,
	getHistoricalExpeditions,
	getHistoricalSites,
	getExplorationRoutes,
	recordExplorationRoute,
	getEventConsequences,
	getNotificationSummary,
	getNotifications,
	getNotificationsPage,
	getOperationalDashboard,
	getPlayer,
	getPublicSectDossier,
	getRegionalLandmarks,
	getRelationshipHistory,
	getRivalSects,
	getSectEvolution,
	getSectCulture,
	getSectTerms,
	getSnapshots,
	getTreaties,
	getWorldFeed,
	proposeTreaty,
	setNotificationsBatchState,
	setNotificationState,
	submitHistoricalExpedition,
	submitSafeRetreat,
	updateSectName,
} from "./api";
import { mutationErrorMessage } from "./api-client";
import { ApiContractError } from "./api-schemas";
import { queryKeys } from "./query-keys";
import { formatTerms, resolveTerm, type TermKey, type TermOptions } from "./terms";
import type { HistoricalExpedition, HistoricalRoute, NotificationsQuery, ResearchFocus, SectActionPreview, SectActionResult } from "./types";

export function usePlayer() {
	return useQuery({
		queryKey: queryKeys.player,
		queryFn: getPlayer,
		throwOnError: (error) => error instanceof ApiContractError,
	});
}

export function usePhysicalChallenges(playerId: string, sectId: string, online: boolean) {
	return useQuery({
		queryKey: queryKeys.physicalChallenges(playerId, sectId),
		queryFn: () => getPhysicalChallenges(sectId),
		enabled: online,
		gcTime: 0,
		staleTime: 0,
		retry: false,
	});
}

export function useCompletePhysicalChallenge(playerId: string, sectId: string) {
	const client = useQueryClient();
	return useMutation({
		mutationFn: (input: { performerAgentId: string; challengeId: string; idempotencyKey: string }) =>
			completePhysicalChallenge({ ...input, sectId }),
		onSuccess: () => Promise.all([
			client.invalidateQueries({ queryKey: queryKeys.physicalChallenges(playerId, sectId) }),
			client.invalidateQueries({ queryKey: queryKeys.player }),
			client.invalidateQueries({ queryKey: queryKeys.events(sectId) }),
			client.invalidateQueries({ queryKey: queryKeys.allAgentDevelopment }),
		]),
		retry: false,
	});
}
export function useChronicles(sectId?: string) { return useQuery({ queryKey: queryKeys.chronicles(sectId), queryFn: () => getChronicles(sectId), enabled: Boolean(sectId) }); }
export function useDailyChronicles(sectId?: string) { return useQuery({ queryKey: queryKeys.dailyChronicles(sectId), queryFn: () => getDailyChronicles(sectId!), enabled: Boolean(sectId), retry: false }); }
export function useAgentMemories(agentId?: string, offset = 0, limit = 50) { return useQuery({ queryKey: queryKeys.agentMemories(agentId, limit, offset), queryFn: () => getAgentMemories(agentId!, { limit, offset }), enabled: Boolean(agentId), retry: false }); }
export function useAgentDevelopment(agentId?: string, playerId?: string, online = true) {
	return useQuery({
		queryKey: queryKeys.agentDevelopment(agentId, playerId),
		queryFn: ({ signal }) => getAgentDevelopment(agentId!, signal),
		enabled: Boolean(agentId && playerId && online),
		gcTime: 0,
		staleTime: 0,
		retry: false,
		refetchInterval: 15_000,
		refetchIntervalInBackground: false,
	});
}
export function useEvents(sectId?: string) {
	return useQuery({
		queryKey: queryKeys.events(sectId),
		queryFn: () => getEvents(sectId),
		enabled: Boolean(sectId),
		throwOnError: (error) => error instanceof ApiContractError,
	});
}
export function useStoryIssue(sectId?: string) {
	return useQuery({
		queryKey: queryKeys.storyIssue(sectId),
		queryFn: () => getStoryIssue(sectId!),
		enabled: Boolean(sectId),
		retry: false,
		throwOnError: (error) => error instanceof ApiContractError,
	});
}
export function useEventConsequences(eventId?: string) { return useQuery({ queryKey: queryKeys.eventConsequences(eventId), queryFn: () => getEventConsequences(eventId!), enabled: Boolean(eventId), retry: false }); }
export function useActiveSectActions(sectId?: string) { return useQuery({ queryKey: queryKeys.actionLifecycle(sectId), queryFn: () => getActiveSectActions(sectId), enabled: Boolean(sectId), refetchInterval: 15000 }); }
export function useSectActionStatus(actionId?: string) {
	return useQuery({
		queryKey: queryKeys.sectActionStatus(actionId),
		queryFn: () => getSectActionStatus(actionId!),
		enabled: Boolean(actionId),
		refetchInterval: (query) => {
			const status = query.state.data?.status;
			return status === "committed" || status === undefined ? 2_000 : false;
		},
		refetchIntervalInBackground: false,
		retry: false,
	});
}
export function useSectActionPreview(sectId?: string, action?: string) {
	return useQuery<SectActionPreview>({
		queryKey: queryKeys.sectActionPreview(sectId, action),
		queryFn: () => {
			if (!sectId || !action) throw new Error("A sect and action are required to preview a decision.");
			return previewSectAction({ sectId, action });
		},
		enabled: Boolean(sectId && action),
		staleTime: 0,
		retry: false,
	});
}
export function useHistoricalSites(sectId?: string) { return useQuery({ queryKey: queryKeys.historicalSites(sectId), queryFn: () => getHistoricalSites(sectId!), enabled: Boolean(sectId), retry: false }); }
export function useHistoricalExpeditions(sectId?: string) { return useQuery({ queryKey: queryKeys.historicalExpeditions(sectId), queryFn: () => getHistoricalExpeditions(sectId!), enabled: Boolean(sectId), retry: false, refetchInterval: 5000 }); }
export function useExplorationRoutes(
	playerId?: string,
	sectId?: string,
	siteId?: string,
	enabled = false,
) {
	return useQuery({
		queryKey: queryKeys.explorationRoutes(playerId, sectId, siteId),
		queryFn: () => {
			if (!playerId || !sectId || !siteId) {
				throw new Error("A player, sect, and site are required to load exploration routes.");
			}
			return getExplorationRoutes(sectId, siteId);
		},
		enabled: Boolean(playerId && sectId && siteId && enabled),
		retry: false,
		staleTime: 0,
		gcTime: 0,
	});
}
export function useRecordExplorationRoute(
	playerId?: string,
	sectId?: string,
	siteId?: string,
) {
	const queryClient = useQueryClient();
	return useMutation<HistoricalRoute, Error, "clue" | "hazard" | undefined>({
		mutationFn: async (detectionKind) => {
			if (!playerId || !sectId || !siteId) {
				throw new Error("A player, sect, and site are required to record an exploration route.");
			}
			return recordExplorationRoute(sectId, siteId, detectionKind);
		},
		onSuccess: () => Promise.all([
			queryClient.invalidateQueries({
				queryKey: queryKeys.explorationRoutes(playerId, sectId, siteId),
			}),
			queryClient.invalidateQueries({ queryKey: queryKeys.historicalSites(sectId) }),
		]),
		throwOnError: false,
	});
}
export function useSubmitHistoricalExpedition(sectId?: string) {
	const queryClient = useQueryClient();
	return useMutation<HistoricalExpedition, Error, { siteId: string; leaderAgentId: string; memberAgentIds: string[]; recoveryAgentId?: string; detectorAgentId?: string; strategy: "split" | "grouped"; routeId?: string; idempotencyKey: string }>({
		mutationFn: async (input) => {
			if (!sectId) throw new Error("A sect is required before submitting an expedition.");
			return submitHistoricalExpedition({ ...input, sectId });
		},
		onSuccess: () => Promise.all([
			queryClient.invalidateQueries({ queryKey: queryKeys.historicalSites(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.historicalExpeditions(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.storyIssue(sectId) }),
		]),
		throwOnError: false,
	});
}
export function useSafeRetreat(sectId: string, submissionId: string, exposureId: string) {
	const queryClient = useQueryClient();
	return useMutation({
		mutationFn: (input: { responderAgentId: string; idempotencyKey: string }) =>
			submitSafeRetreat({ ...input, sectId, submissionId, exposureId }),
		onSuccess: () => Promise.all([
			queryClient.invalidateQueries({ queryKey: queryKeys.historicalExpeditions(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.agents(sectId) }),
			queryClient.invalidateQueries({ queryKey: ["agent-development"] }),
		]),
		retry: false,
		throwOnError: false,
	});
}
export function useAgents(sectId?: string) { return useQuery({ queryKey: queryKeys.agents(sectId), queryFn: () => getAgents(sectId), enabled: Boolean(sectId) }); }
export function useNotifications() { return useQuery({ queryKey: queryKeys.notifications, queryFn: getNotifications }); }
export function useNotificationsPage(query: NotificationsQuery = {}) {
	const page = query.page ?? 1;
	const pageSize = query.pageSize ?? 25;
	const includeDismissed = query.includeDismissed ?? false;
	return useQuery({
		queryKey: queryKeys.notificationsList(page, pageSize, includeDismissed),
		queryFn: () => getNotificationsPage({ page, pageSize, includeDismissed }),
	});
}
export function useNotificationSummary() {
	return useQuery({ queryKey: queryKeys.notificationsSummary, queryFn: getNotificationSummary });
}
export function useRelationshipHistory(sectId?: string) { return useQuery({ queryKey: queryKeys.relationships(sectId), queryFn: () => getRelationshipHistory(sectId), enabled: Boolean(sectId) }); }
export function useSectEvolution(sectId?: string) {
	const player = usePlayer();
	const events = useEvents(sectId);
	const sect = player.data?.sects.find((item) => item.id === sectId);
	const milestones = evaluateMilestones({ sect, events: events.data });
	return useQuery({
		queryKey: queryKeys.evolution(sectId),
		queryFn: () => getSectEvolution(sectId!),
		enabled: Boolean(sectId && sect && milestones.isFoundingComplete),
	});
}
export function useSectCulture(sectId?: string) { return useQuery({ queryKey: queryKeys.culture(sectId), queryFn: () => getSectCulture(sectId!), enabled: Boolean(sectId), retry: false }); }
export function useTerms(sectId?: string) {
	// Failure is silent by design: wording falls back to DEFAULT_TERMS and nothing else depends on it.
	const query = useQuery({ queryKey: queryKeys.terms(sectId), queryFn: () => getSectTerms(sectId!), enabled: Boolean(sectId), retry: false, staleTime: 5 * 60_000 });
	const table = query.data?.terms;
	return useMemo(() => ({
		table,
		t: (key: TermKey, options?: TermOptions) => resolveTerm(table, key, options),
		format: (template: string) => formatTerms(template, table),
	}), [table]);
}
export function useOperationalDashboard(metricDate: string) {
	return useQuery({
		queryKey: queryKeys.operations(metricDate),
		queryFn: () => getOperationalDashboard(metricDate),
		staleTime: 30_000,
	});
}

export function useSetNotificationState() {
	const queryClient = useQueryClient();
	return useMutation({
		mutationFn: ({ eventId, action, idempotencyKey }: { eventId: string; action: "acknowledge" | "dismiss"; idempotencyKey: string }) =>
			setNotificationState({ eventId, action, idempotencyKey }),
		onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.notifications }),
		throwOnError: false,
	});
}

export function useSetNotificationsBatchState() {
	const queryClient = useQueryClient();
	return useMutation({
		mutationFn: ({ eventIds, action, idempotencyKey }: { eventIds: string[]; action: "acknowledge" | "dismiss"; idempotencyKey: string }) =>
			setNotificationsBatchState({ eventIds, action, idempotencyKey }),
		onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.notifications }),
		throwOnError: false,
	});
}

export function useUpdateSectName() {
	const queryClient = useQueryClient();
	return useMutation({
		mutationFn: ({ sectId, name }: { sectId: string; name: string }) =>
			updateSectName({ sectId, name }),
		onSuccess: () => Promise.all([
			queryClient.invalidateQueries({ queryKey: queryKeys.player }),
			queryClient.invalidateQueries({ queryKey: queryKeys.notifications }),
		]),
		throwOnError: false,
	});
}

export function useExecuteSectAction(sectId?: string) {
	const queryClient = useQueryClient();
	return useMutation<SectActionResult, Error, { action: string; targetAgentId?: string; actingAgentId?: string; researchFocus?: ResearchFocus; responseKind?: string; foundingSituationRootEventId?: string; reviewDisposition?: "dispute_preserved"; idempotencyKey: string }>({
		mutationFn: async ({ action, targetAgentId, actingAgentId, researchFocus, responseKind, foundingSituationRootEventId, reviewDisposition, idempotencyKey }: { action: string; targetAgentId?: string; actingAgentId?: string; researchFocus?: ResearchFocus; responseKind?: string; foundingSituationRootEventId?: string; reviewDisposition?: "dispute_preserved"; idempotencyKey: string }) => {
			if (!sectId) throw new Error("A sect is required before submitting this decision.");
			if (foundingSituationRootEventId && responseKind) {
				return executeFoundingSituationResponse({ sectId, rootEventId: foundingSituationRootEventId, responseKind, reviewDisposition, idempotencyKey });
			}
			return executeSectAction({ sectId, action, targetAgentId, actingAgentId, researchFocus, responseKind, idempotencyKey });
		},
		onSuccess: () => Promise.all([
			queryClient.invalidateQueries({ queryKey: queryKeys.player }),
			queryClient.invalidateQueries({ queryKey: queryKeys.events(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.storyIssue(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.chronicles(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.actionLifecycle(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.sectActionPreview(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.relationships(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.notifications }),
			queryClient.invalidateQueries({ queryKey: queryKeys.evolution(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.dailyChronicles(sectId) }),
			queryClient.invalidateQueries({ queryKey: queryKeys.allAgentMemories }),
			queryClient.invalidateQueries({ queryKey: queryKeys.allAgentDevelopment }),
			queryClient.invalidateQueries({ queryKey: queryKeys.allEventConsequences }),
		]),
		throwOnError: false,
	});
}

export function useCompleteArrivalLetter() {
	const queryClient = useQueryClient();
	return useMutation({
		mutationFn: completeArrivalLetter,
		onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.player }),
		throwOnError: false,
	});
}

export function useTreaties(sectId?: string) {
	return useQuery({
		queryKey: queryKeys.treaties(sectId),
		queryFn: () => getTreaties(sectId),
	});
}

export function useRivalSects(sectId?: string) {
	return useQuery({
		queryKey: queryKeys.rivals(sectId),
		queryFn: () => getRivalSects(sectId),
	});
}

export function useWorldFeed(sectId?: string) {
	return useQuery({
		queryKey: queryKeys.worldFeed(sectId),
		queryFn: () => getWorldFeed(sectId),
	});
}

export function usePublicSectDossier(sectId?: string) {
	return useQuery({
		queryKey: queryKeys.publicDossier(sectId),
		queryFn: () => getPublicSectDossier(sectId),
		enabled: Boolean(sectId),
	});
}

export function useRegionalLandmarks() {
	return useQuery({
		queryKey: queryKeys.landmarks,
		queryFn: () => getRegionalLandmarks(),
	});
}

export function useSnapshots() {
	return useQuery({
		queryKey: queryKeys.snapshots,
		queryFn: () => getSnapshots(),
	});
}

export function useEpochSummary() {
	return useQuery({
		queryKey: queryKeys.epochSummary,
		queryFn: () => getEpochSummary(),
	});
}

export function useProposeTreaty() {
	const queryClient = useQueryClient();
	return useMutation({
		mutationFn: ({
			initiatorSectId,
			targetSectId,
			kind,
			durationDays,
			sharedMastery,
			idempotencyKey,
		}: {
			initiatorSectId: string;
			targetSectId: string;
			kind: string;
			durationDays?: number;
			sharedMastery?: string;
			idempotencyKey: string;
		}) =>
			proposeTreaty({
				initiatorSectId,
				targetSectId,
				kind,
				durationDays,
				sharedMastery,
				idempotencyKey,
			}),
		onSuccess: () => queryClient.invalidateQueries({ queryKey: ["diplomacy"] }),
		throwOnError: false,
	});
}

export function mutationMessage(error: unknown): string {
	return mutationErrorMessage(error);
}

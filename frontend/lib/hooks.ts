"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
	executeSectAction,
	completeArrivalLetter,
	getActiveSectActions,
	getAgents,
	getChronicles,
	getEpochSummary,
	getEvents,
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
	getSnapshots,
	getTreaties,
	getWorldFeed,
	proposeTreaty,
	setNotificationsBatchState,
	setNotificationState,
	updateSectName,
} from "./api";
import { mutationErrorMessage } from "./api-client";
import { queryKeys } from "./query-keys";
import type { NotificationsQuery, SectActionResult } from "./types";

export function usePlayer() { return useQuery({ queryKey: queryKeys.player, queryFn: getPlayer }); }
export function useChronicles(sectId?: string) { return useQuery({ queryKey: queryKeys.chronicles(sectId), queryFn: () => getChronicles(sectId), enabled: Boolean(sectId) }); }
export function useEvents(sectId?: string) { return useQuery({ queryKey: queryKeys.events(sectId), queryFn: () => getEvents(sectId), enabled: Boolean(sectId) }); }
export function useActiveSectActions(sectId?: string) { return useQuery({ queryKey: queryKeys.actionLifecycle(sectId), queryFn: () => getActiveSectActions(sectId), enabled: Boolean(sectId) }); }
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
export function useSectEvolution(sectId?: string) { return useQuery({ queryKey: queryKeys.evolution(sectId), queryFn: () => getSectEvolution(sectId!), enabled: Boolean(sectId) }); }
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
		onSuccess: () => {
			queryClient.invalidateQueries({ queryKey: queryKeys.player });
			queryClient.invalidateQueries({ queryKey: queryKeys.notifications });
		},
		throwOnError: false,
	});
}

export function useExecuteSectAction(sectId?: string) {
	const queryClient = useQueryClient();
	return useMutation<SectActionResult, Error, { action: string; targetAgentId?: string; responseKind?: string; idempotencyKey: string }>({
		mutationFn: async ({ action, targetAgentId, responseKind, idempotencyKey }: { action: string; targetAgentId?: string; responseKind?: string; idempotencyKey: string }) => {
			if (!sectId) throw new Error("A sect is required before submitting this decision.");
			return executeSectAction({ sectId, action, targetAgentId, responseKind, idempotencyKey });
		},
		onSuccess: () => {
			queryClient.invalidateQueries({ queryKey: queryKeys.player });
			queryClient.invalidateQueries({ queryKey: queryKeys.events(sectId) });
			queryClient.invalidateQueries({ queryKey: queryKeys.chronicles(sectId) });
			queryClient.invalidateQueries({ queryKey: queryKeys.actionLifecycle(sectId) });
			queryClient.invalidateQueries({ queryKey: queryKeys.relationships(sectId) });
			queryClient.refetchQueries({ queryKey: queryKeys.events(sectId), type: "active" });
			queryClient.refetchQueries({ queryKey: queryKeys.chronicles(sectId), type: "active" });
			queryClient.invalidateQueries({ queryKey: queryKeys.notifications });
			queryClient.invalidateQueries({ queryKey: queryKeys.evolution(sectId) });
		},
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
		onSuccess: () => {
			queryClient.invalidateQueries({ queryKey: ["diplomacy"] });
		},
		throwOnError: false,
	});
}

export function mutationMessage(error: unknown): string {
	return mutationErrorMessage(error);
}

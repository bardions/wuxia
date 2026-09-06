"use client";

import { useQuery } from "@tanstack/react-query";
import { getAgents, getChronicles, getEvents, getNotifications, getPlayer, getRelationshipHistory, getSectEvolution } from "./api";
import { queryKeys } from "./query-keys";

export function usePlayer() { return useQuery({ queryKey: queryKeys.player, queryFn: getPlayer }); }
export function useChronicles(sectId?: string) { return useQuery({ queryKey: queryKeys.chronicles(sectId), queryFn: () => getChronicles(sectId), enabled: Boolean(sectId) }); }
export function useEvents(sectId?: string) { return useQuery({ queryKey: queryKeys.events(sectId), queryFn: () => getEvents(sectId), enabled: Boolean(sectId) }); }
export function useAgents(sectId?: string) { return useQuery({ queryKey: queryKeys.agents(sectId), queryFn: () => getAgents(sectId), enabled: Boolean(sectId) }); }
export function useNotifications() { return useQuery({ queryKey: queryKeys.notifications, queryFn: getNotifications }); }
export function useRelationshipHistory(sectId?: string) { return useQuery({ queryKey: queryKeys.relationships(sectId), queryFn: () => getRelationshipHistory(sectId), enabled: Boolean(sectId) }); }
export function useSectEvolution(sectId?: string) { return useQuery({ queryKey: queryKeys.evolution(sectId), queryFn: () => getSectEvolution(sectId!), enabled: Boolean(sectId) }); }

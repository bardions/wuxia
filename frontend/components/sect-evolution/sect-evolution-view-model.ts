import type { SectEvolution, SectEvolutionDiscovery, SectMasteryState } from "@/lib/types";

export type SectEvolutionViewModel = {
  identitySummary?: SectEvolution["identity_summary"];
  discoveries: SectEvolutionDiscovery[];
  allDiscoveries: SectEvolutionDiscovery[];
  masteryStates: SectMasteryState[];
  supportedIdentityPatterns: SectMasteryState[];
};

export function getSectEvolutionViewModel(evolution?: SectEvolution): SectEvolutionViewModel {
  const recentDiscoveries = evolution?.recent_discoveries || [];
  const recentIdentityEvents = evolution?.recent_identity_events || [];
  const allDiscoveries = [...recentDiscoveries, ...recentIdentityEvents];
  const masteryStates = evolution?.mastery_states || [];
  const supportedIdentityPatterns = masteryStates.filter((mastery) =>
    mastery.evolution_tier !== "individual" && allDiscoveries.some(
      (discovery) => discovery.mastery?.toLowerCase() === mastery.kind.toLowerCase(),
    ),
  );

  return {
    identitySummary: evolution?.identity_summary,
    discoveries: recentIdentityEvents.length ? recentIdentityEvents : recentDiscoveries,
    allDiscoveries,
    masteryStates,
    supportedIdentityPatterns,
  };
}
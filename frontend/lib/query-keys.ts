export const queryKeys = {
  player: ["player"] as const,
  chronicles: (sectId?: string) => ["chronicles", sectId] as const,
  events: (sectId?: string) => ["events", sectId] as const,
  actionLifecycle: (sectId?: string) => ["action-lifecycle", sectId] as const,
  agents: (sectId?: string) => ["agents", sectId] as const,
  notifications: ["notifications"] as const,
  notificationsList: (page: number, pageSize: number, includeDismissed: boolean) =>
    ["notifications", "list", page, pageSize, includeDismissed] as const,
  notificationsSummary: ["notifications", "summary"] as const,
  relationships: (sectId?: string) => ["relationships", sectId] as const,
  evolution: (sectId?: string) => ["sect-evolution", sectId] as const,
  treaties: (sectId?: string) => ["diplomacy", "treaties", sectId] as const,
  landmarks: ["diplomacy", "landmarks"] as const,
  snapshots: ["archive", "snapshots"] as const,
  epochSummary: ["archive", "epoch-summary"] as const,
  operations: (metricDate: string) => ["operations", "dashboard", metricDate] as const,
};

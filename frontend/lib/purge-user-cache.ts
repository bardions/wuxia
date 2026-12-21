import { clearPendingResearchAttempt } from "./research-action-attempt";
import { clearPhysicalChallengeAttempt } from "./physical-challenge-attempt";

export const CACHE_OWNER_KEY = "wuxia_cache_owner";
export const SESSION_DATA_RESET_EVENT = "wuxia:session-data-reset";

type PurgeUserDataOptions = {
  preservePlayerQuery?: boolean;
  notifyQueryClient?: boolean;
  nextOwnerId?: string;
};

export function getCacheOwner(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return localStorage.getItem(CACHE_OWNER_KEY);
  } catch {
    return null;
  }
}

export async function purgeCacheOnAccountChange(playerId: string): Promise<void> {
  if (typeof window === "undefined") return;
  const previousOwner = getCacheOwner();
  if (previousOwner === playerId) return;
  await purgeUserDataCache({
    preservePlayerQuery: Boolean(previousOwner),
    notifyQueryClient: Boolean(previousOwner),
    nextOwnerId: playerId,
  });
}

export async function purgeUserDataCache(options: PurgeUserDataOptions = {}): Promise<void> {
  if (typeof window === "undefined") return;
  try {
    clearPhysicalChallengeAttempt();
  } catch (error) {
    console.warn("Could not clear pending physical challenge state during session reset.", error);
  }
  if (!clearPendingResearchAttempt()) {
    console.warn("Could not clear pending research retry state during session reset.");
  }
  if (options.notifyQueryClient !== false) {
    window.dispatchEvent(
      new CustomEvent(SESSION_DATA_RESET_EVENT, {
        detail: { preservePlayerQuery: options.preservePlayerQuery === true },
      }),
    );
  }
  if (!options.nextOwnerId) {
    try {
      localStorage.removeItem(CACHE_OWNER_KEY);
    } catch {
      // Continue purging browser caches when local storage is unavailable.
    }
  }
  try {
    if ("caches" in window) {
      const cacheNames = await caches.keys();
      await Promise.all(
        cacheNames
          .filter((name) => name === "wuxia-data-cache-v2" || name.startsWith("wuxia-data-cache-v3-"))
          .map((name) => caches.delete(name)),
      );
    }
    if ("serviceWorker" in navigator) {
      const registration = await navigator.serviceWorker.getRegistration();
      registration?.active?.postMessage({ type: "PURGE_USER_DATA" });
    }
  } catch {
    // Best effort; the session cookie is already cleared server-side.
  }
  if (options.nextOwnerId) {
    try {
      localStorage.setItem(CACHE_OWNER_KEY, options.nextOwnerId);
    } catch {
      // Without a stored owner, API reads continue without offline caching.
    }
  }
}

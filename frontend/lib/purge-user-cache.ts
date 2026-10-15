const OWNER_KEY = "wuxia_cache_owner";

// Unknown or different previous owner means cached entries may belong to another account.
export async function purgeCacheOnAccountChange(playerId: string): Promise<void> {
  if (typeof window === "undefined") return;
  if (localStorage.getItem(OWNER_KEY) === playerId) return;
  await purgeUserDataCache();
  localStorage.setItem(OWNER_KEY, playerId);
}

export async function purgeUserDataCache(): Promise<void> {
  if (typeof window === "undefined") return;
  localStorage.removeItem(OWNER_KEY);
  try {
    if ("caches" in window) await caches.delete("wuxia-data-cache-v2");
    if ("serviceWorker" in navigator) {
      const registration = await navigator.serviceWorker.getRegistration();
      registration?.active?.postMessage({ type: "PURGE_USER_DATA" });
    }
  } catch {
    // Best effort; the session cookie is already cleared server-side.
  }
}

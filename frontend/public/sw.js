const CACHE_NAME = "wuxia-living-chronicle-v2";
const LEGACY_DATA_CACHE_NAME = "wuxia-data-cache-v2";
const DATA_CACHE_PREFIX = "wuxia-data-cache-v3-";
const CACHE_OWNER_HEADER = "x-wuxia-cache-owner";
const PLAYER_ID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

const APP_SHELL = [
  "/",
  "/manifest.webmanifest",
  "/icon.svg",
  "/chronicles",
  "/agents",
  "/archive",
];

// Offline read-only cache routes for reflection
const READ_ONLY_API_PATHS = new Set([
  "/api/backend/api/v1/player",
  "/api/backend/api/v1/chronicle",
  "/api/backend/api/v1/agents",
  "/api/backend/api/v1/relationships/history",
  "/api/backend/api/v1/archive/snapshots",
  "/api/backend/api/v1/archive/epoch-summary",
]);

function isReadOnlyApiPath(pathname) {
  return READ_ONLY_API_PATHS.has(pathname) ||
    /^\/api\/backend\/api\/v1\/agents\/[0-9a-f-]+\/memories$/i.test(pathname);
}

function dataCacheName(ownerId) {
  return `${DATA_CACHE_PREFIX}${ownerId}`;
}

async function purgeUserDataCaches() {
  const names = await caches.keys();
  await Promise.all(
    names
      .filter((name) => name === LEGACY_DATA_CACHE_NAME || name.startsWith(DATA_CACHE_PREFIX))
      .map((name) => caches.delete(name)),
  );
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) =>
      Promise.all(
        cacheNames
          .filter((name) => name !== CACHE_NAME && !name.startsWith(DATA_CACHE_PREFIX))
          .map((name) => caches.delete(name))
      )
    ).then(() => caches.delete(LEGACY_DATA_CACHE_NAME))
      .then(() => self.clients.claim())
  );
});

// User-scoped data must not outlive the session (logout, expiry, account switch).
self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "PURGE_USER_DATA") {
    event.waitUntil(purgeUserDataCaches());
  }
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);

  if (request.method !== "GET" || url.origin !== self.location.origin) {
    return;
  }

  // Handle read-only API requests with Network-First, falling back to cached historical data for offline reflection
  const isReadOnlyApi = isReadOnlyApiPath(url.pathname);

  if (isReadOnlyApi) {
    const ownerId = request.headers.get(CACHE_OWNER_HEADER);
    if (!ownerId || !PLAYER_ID_PATTERN.test(ownerId)) {
      event.respondWith(fetch(request));
      return;
    }

    event.respondWith((async () => {
      const cache = await caches.open(dataCacheName(ownerId));
      try {
        const response = await fetch(request);
        if (response.status === 200) await cache.put(request, response.clone());
        return response;
      } catch {
        return (await cache.match(request)) || new Response(
          JSON.stringify({ detail: "Offline; no saved record is available for this account." }),
          { status: 503, headers: { "content-type": "application/json" } },
        );
      }
    })());
    return;
  }

  // Skip other mutating or dynamic non-cacheable API calls
  if (url.pathname.includes("/api/")) {
    return;
  }

  // Static Assets & Shell Pages: Stale-While-Revalidate
  event.respondWith(
    caches.match(request).then((cached) => {
      const networkFetch = fetch(request)
        .then((response) => {
          if (response.status === 200) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(() => cached);

      return cached || networkFetch;
    })
  );
});

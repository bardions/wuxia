const CACHE_NAME = "wuxia-living-chronicle-v2";
const DATA_CACHE_NAME = "wuxia-data-cache-v2";

const APP_SHELL = [
  "/",
  "/manifest.webmanifest",
  "/icon.svg",
  "/chronicles",
  "/agents",
  "/archive",
];

// Offline read-only cache routes for reflection
const READ_ONLY_API_PATTERNS = [
  "/api/v1/player",
  "/api/v1/chronicles",
  "/api/v1/agents",
  "/api/v1/relationships/history",
  "/api/v1/archive/snapshots",
  "/api/v1/archive/epoch-summary",
];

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
          .filter((name) => name !== CACHE_NAME && name !== DATA_CACHE_NAME)
          .map((name) => caches.delete(name))
      )
    ).then(() => self.clients.claim())
  );
});

// User-scoped data must not outlive the session (logout, expiry, account switch).
self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "PURGE_USER_DATA") {
    event.waitUntil(caches.delete(DATA_CACHE_NAME));
  }
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);

  if (request.method !== "GET" || url.origin !== self.location.origin) {
    return;
  }

  // Handle read-only API requests with Network-First, falling back to cached historical data for offline reflection
  const isReadOnlyApi = READ_ONLY_API_PATTERNS.some((pattern) => url.pathname.includes(pattern));

  if (isReadOnlyApi) {
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response.status === 200) {
            const copy = response.clone();
            caches.open(DATA_CACHE_NAME).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(() => caches.match(request))
    );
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

"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { CACHE_OWNER_KEY, SESSION_DATA_RESET_EVENT } from "@/lib/purge-user-cache";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(() => new QueryClient({
    defaultOptions: {
      queries: { staleTime: 30_000, gcTime: 15 * 60_000, retry: 1, refetchOnWindowFocus: true },
      mutations: { retry: 0 },
    },
  }));

  useEffect(() => {
    const resetSessionData = (event: Event) => {
      const detail = (event as CustomEvent<{ preservePlayerQuery?: boolean }>).detail;
      if (detail?.preservePlayerQuery) {
        queryClient.removeQueries({
          predicate: (query) => query.queryKey[0] !== "player",
        });
      } else {
        queryClient.clear();
      }
    };
    const handleStorage = (event: StorageEvent) => {
      if (event.key === CACHE_OWNER_KEY && event.oldValue !== event.newValue) {
        queryClient.clear();
        window.location.reload();
      }
    };

    window.addEventListener(SESSION_DATA_RESET_EVENT, resetSessionData);
    window.addEventListener("storage", handleStorage);
    return () => {
      window.removeEventListener(SESSION_DATA_RESET_EVENT, resetSessionData);
      window.removeEventListener("storage", handleStorage);
    };
  }, [queryClient]);

  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}

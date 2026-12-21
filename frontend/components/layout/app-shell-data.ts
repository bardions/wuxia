import { useEvents, useNotificationSummary, useNotifications, usePlayer, useRelationshipHistory } from "@/lib/hooks";
import { useQuery } from "@tanstack/react-query";
import { useOnlineStatus } from "@/lib/use-online-status";
import { useEffect, useState } from "react";
import { SESSION_DATA_RESET_EVENT } from "@/lib/purge-user-cache";
import { getPlayer } from "@/lib/api";

export function useAppShellData() {
  const player = usePlayer();
  const online = useOnlineStatus();
  const [resetPlayerId, setResetPlayerId] = useState<string>();
  useEffect(() => {
    const reset = () => setResetPlayerId(player.data?.id);
    window.addEventListener(SESSION_DATA_RESET_EVENT, reset);
    return () => window.removeEventListener(SESSION_DATA_RESET_EVENT, reset);
  }, [player.data?.id]);
  const canReadOperator = Boolean(player.data?.id && player.data.id !== resetPlayerId && online && !player.isError);
  const operator = useQuery({
    queryKey: ["operator-eligibility", player.data?.id],
    enabled: canReadOperator,
    queryFn: async ({ signal }) => {
      const readEligibility = () => fetch("/api/auth/operator-eligibility", { cache: "no-store", signal });
      let response = await readEligibility();
      if (response.status === 401) {
        const refreshedPlayer = await getPlayer();
        if (refreshedPlayer.id !== player.data?.id) {
          throw new Error("The current player changed during operator eligibility verification.");
        }
        response = await readEligibility();
      }
      if (!response.ok) throw new Error(`Operator eligibility read failed (${response.status}).`);
      const result: unknown = await response.json();
      if (!result || typeof result !== "object" || !("eligible" in result) || typeof result.eligible !== "boolean") {
        throw new Error("Invalid operator eligibility response.");
      }
      return result.eligible;
    },
    retry: false,
    gcTime: 0,
    staleTime: 0,
  });
  const sect = player.data?.sects[0];
  const notifications = useNotifications();
  const notificationSummary = useNotificationSummary();
  const events = useEvents(sect?.id);
  const relationships = useRelationshipHistory(sect?.id);

  const unreadCount =
    notificationSummary.data?.unread_count ??
    notifications.data?.filter((notification) => notification.unread).length ??
    0;

  return {
    sect,
    events: events.data ?? [],
    relationships: relationships.data ?? [],
    unreadCount,
    operatorEligible: canReadOperator && !operator.isError && operator.data === true,
  };
}
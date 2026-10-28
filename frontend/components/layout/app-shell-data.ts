import { useEvents, useNotificationSummary, useNotifications, usePlayer, useRelationshipHistory } from "@/lib/hooks";

export function useAppShellData() {
  const player = usePlayer();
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
  };
}
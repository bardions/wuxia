"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Check, ChevronLeft, X } from "lucide-react";
import { getNotifications } from "@/lib/api";
import type { Notification } from "@/lib/types";

async function setNotificationState(eventId: string, action: "acknowledge" | "dismiss") {
  const response = await fetch(`/api/backend/api/v1/notifications/${eventId}/${action}`, { method: "POST", credentials: "include" });
  if (!response.ok) throw new Error(`API_${response.status}`);
  return response.json();
}

function NotificationItem({ notification, onAction }: { notification: Notification; onAction: (eventId: string, action: "acknowledge" | "dismiss") => void }) {
  return <article className={`rounded-panel border p-5 ${notification.unread ? "border-[rgba(210,170,98,0.35)] bg-[rgba(210,170,98,0.06)]" : "border-[var(--border-subtle)] bg-[var(--surface)]"}`}><div className="flex items-start gap-3"><Bell className={`mt-1 h-4 w-4 shrink-0 ${notification.unread ? "text-[var(--gold)]" : "text-[var(--text-muted)]"}`} /><div className="min-w-0 flex-1"><div className="flex flex-wrap items-start justify-between gap-2"><h2 className="font-serif text-lg text-[var(--text-primary)]">{notification.headline}</h2><time className="font-mono text-[11px] text-[var(--text-muted)]">{new Date(notification.occurred_at).toLocaleDateString()}</time></div><p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{notification.summary}</p><p className="mt-3 text-xs text-[var(--text-muted)]">{notification.sect_name} · {notification.notification_kind}</p><div className="mt-4 flex gap-2"><button onClick={() => onAction(notification.event_id, "acknowledge")} className="inline-flex h-9 items-center gap-2 rounded border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)]"><Check className="h-3.5 w-3.5" /> Acknowledge</button><button onClick={() => onAction(notification.event_id, "dismiss")} aria-label="Dismiss notification" title="Dismiss notification" className="grid h-9 w-9 place-items-center rounded border border-[var(--border-strong)] text-[var(--text-secondary)] hover:border-[var(--cinnabar)]"><X className="h-3.5 w-3.5" /></button></div></div></div></article>;
}

export function NotificationsScreen() {
  const queryClient = useQueryClient();
  const notifications = useQuery({ queryKey: ["notifications"], queryFn: getNotifications });
  const mutation = useMutation({ mutationFn: ({ eventId, action }: { eventId: string; action: "acknowledge" | "dismiss" }) => setNotificationState(eventId, action), onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notifications"] }) });
  const items = notifications.data || [];
  return <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12"><div className="mx-auto max-w-3xl"><a href="/" className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"><ChevronLeft className="h-4 w-4" /> Today</a><header className="mb-8"><p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">The keeper&apos;s inbox</p><h1 className="mt-2 font-serif text-3xl">Notifications</h1><p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">Canonical discoveries and identity changes that need your attention.</p></header><div className="space-y-4">{items.length ? items.map((notification) => <NotificationItem notification={notification} onAction={(eventId, action) => mutation.mutate({ eventId, action })} key={notification.event_id} />) : <div className="rounded-panel border border-dashed border-[var(--border-strong)] p-8 text-center"><Bell className="mx-auto h-6 w-6 text-[var(--gold)]" /><p className="mt-3 font-serif text-lg">The archive is quiet</p><p className="mt-2 text-sm text-[var(--text-secondary)]">No new sect discoveries need your attention.</p></div>}</div></div></main>;
}
"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Check, ChevronLeft, ChevronRight, EyeOff, X } from "lucide-react";
import { getNotificationSummary, getNotificationsPage, setNotificationsBatchState, setNotificationState } from "@/lib/api";
import { queryKeys } from "@/lib/query-keys";
import type { Notification } from "@/lib/types";

const PAGE_SIZE = 25;

function NotificationItem({
  notification,
  onAction,
  pending,
}: {
  notification: Notification;
  onAction: (eventId: string, action: "acknowledge" | "dismiss", idempotencyKey: string) => void;
  pending: boolean;
}) {
  return (
    <article
      className={`rounded-panel border p-5 ${
        notification.unread
          ? "border-[rgba(210,170,98,0.35)] bg-[rgba(210,170,98,0.06)]"
          : "border-[var(--border-subtle)] bg-[var(--surface)]"
      }`}
    >
      <div className="flex items-start gap-3">
        <Bell className={`mt-1 h-4 w-4 shrink-0 ${notification.unread ? "text-[var(--gold)]" : "text-[var(--text-muted)]"}`} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <h2 className="font-serif text-lg text-[var(--text-primary)]">{notification.headline}</h2>
            <time className="font-mono text-[11px] text-[var(--text-muted)]">
              {new Date(notification.occurred_at).toLocaleDateString()}
            </time>
          </div>
          <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{notification.summary}</p>
          <p className="mt-3 text-xs text-[var(--text-muted)]">
            {notification.sect_name} · {notification.notification_kind}
          </p>
          <div className="mt-4 flex gap-2">
            <button
              onClick={() => onAction(notification.event_id, "acknowledge", crypto.randomUUID())}
              disabled={pending}
              className="inline-flex h-9 items-center gap-2 rounded border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Check className="h-3.5 w-3.5" />
              {pending ? "Updating..." : "Acknowledge"}
            </button>
            <button
              onClick={() => onAction(notification.event_id, "dismiss", crypto.randomUUID())}
              disabled={pending}
              aria-label="Dismiss notification"
              title="Dismiss notification"
              className="grid h-9 w-9 place-items-center rounded border border-[var(--border-strong)] text-[var(--text-secondary)] hover:border-[var(--cinnabar)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>
    </article>
  );
}

export function NotificationsScreen() {
  const [page, setPage] = useState(1);
  const [includeDismissed, setIncludeDismissed] = useState(false);
  const queryClient = useQueryClient();
  const notifications = useQuery({
    queryKey: queryKeys.notificationsList(page, PAGE_SIZE, includeDismissed),
    queryFn: () => getNotificationsPage({ page, pageSize: PAGE_SIZE, includeDismissed }),
  });
  const summary = useQuery({ queryKey: queryKeys.notificationsSummary, queryFn: getNotificationSummary });
  const mutation = useMutation({
    mutationFn: ({ eventId, action, idempotencyKey }: { eventId: string; action: "acknowledge" | "dismiss"; idempotencyKey: string }) =>
      setNotificationState({ eventId, action, idempotencyKey }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.notifications }),
  });
  const batchMutation = useMutation({
    mutationFn: ({ eventIds, action, idempotencyKey }: { eventIds: string[]; action: "acknowledge" | "dismiss"; idempotencyKey: string }) =>
      setNotificationsBatchState({ eventIds, action, idempotencyKey }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.notifications }),
  });
  const items = notifications.data || [];
  const unreadOnPage = items.filter((notification) => notification.unread).length;
  const canGoNext = items.length === PAGE_SIZE;
  const isPending = mutation.isPending || batchMutation.isPending;

  const runBatchAction = (action: "acknowledge" | "dismiss") => {
    const eventIds = items.map((notification) => notification.event_id);
    if (!eventIds.length) return;
    batchMutation.mutate({ eventIds, action, idempotencyKey: crypto.randomUUID() });
  };

  return (
    <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12">
      <div className="mx-auto max-w-3xl">
        <a href="/" className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]">
          <ChevronLeft className="h-4 w-4" /> Today
        </a>

        <header className="mb-8">
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Chronicles of the Unknown</p>
          <h1 className="mt-2 font-serif text-3xl">What changed while you were away</h1>
          <p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">
            Canonical discoveries and identity changes that give the next Chronicle its shape.
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-3 text-xs text-[var(--text-muted)]">
            <span>{summary.data?.unread_count ?? unreadOnPage} unread</span>
            <span>Page {page}</span>
            <span>{includeDismissed ? "Showing dismissed entries" : "Inbox view hides dismissed entries"}</span>
          </div>
        </header>

        {(mutation.isError || batchMutation.isError) && (
          <p role="alert" className="mb-4 rounded border border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.12)] p-3 text-sm text-[var(--cinnabar)]">
            {mutation.error instanceof Error
              ? mutation.error.message
              : batchMutation.error instanceof Error
                ? batchMutation.error.message
                : "The notification update could not be saved."}
          </p>
        )}

        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-panel border border-[var(--border-subtle)] p-4">
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => runBatchAction("acknowledge")}
              disabled={isPending || !items.length}
              className="inline-flex h-9 items-center gap-2 rounded border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Check className="h-3.5 w-3.5" />
              {batchMutation.isPending ? "Updating..." : `Acknowledge page (${unreadOnPage})`}
            </button>
            <button
              onClick={() => runBatchAction("dismiss")}
              disabled={isPending || !items.length}
              className="inline-flex h-9 items-center gap-2 rounded border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--cinnabar)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <EyeOff className="h-3.5 w-3.5" />
              Dismiss page
            </button>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => {
                setPage(1);
                setIncludeDismissed((value) => !value);
              }}
              className="inline-flex h-9 items-center gap-2 rounded border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)]"
            >
              {includeDismissed ? "Hide dismissed" : "Show dismissed"}
            </button>
            <button
              onClick={() => setPage((current) => Math.max(1, current - 1))}
              disabled={page === 1 || notifications.isFetching}
              className="inline-flex h-9 items-center gap-1 rounded border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Previous
            </button>
            <button
              onClick={() => setPage((current) => current + 1)}
              disabled={!canGoNext || notifications.isFetching}
              className="inline-flex h-9 items-center gap-1 rounded border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              Next <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <div className="space-y-4">
          {items.length ? (
            items.map((notification) => (
              <NotificationItem
                notification={notification}
                pending={isPending}
                onAction={(eventId, action, idempotencyKey) => mutation.mutate({ eventId, action, idempotencyKey })}
                key={notification.event_id}
              />
            ))
          ) : (
            <div className="rounded-panel border border-dashed border-[var(--border-strong)] p-8 text-center">
              <Bell className="mx-auto h-6 w-6 text-[var(--gold)]" />
              <p className="mt-3 font-serif text-lg">The archive is quiet</p>
              <p className="mt-2 text-sm text-[var(--text-secondary)]">
                No new changes need your attention.
              </p>
              <a href="/chronicles" className="mt-4 inline-flex text-xs text-[var(--jade)]">
                Read the latest Chronicle →
              </a>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}

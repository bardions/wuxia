"use client";

import React, { useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Bell, Check, ChevronLeft, ChevronRight, EyeOff, RefreshCw, X } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import {
  mutationMessage,
  useNotificationSummary,
  useNotificationsPage,
  useSetNotificationsBatchState,
  useSetNotificationState,
} from "@/lib/hooks";
import type { Notification } from "@/lib/types";

const PAGE_SIZE = 25;

function NotificationItem({
  notification,
  onAction,
  pending,
  deepLinked,
}: {
  notification: Notification;
  onAction: (eventId: string, action: "acknowledge" | "dismiss") => void;
  pending: boolean;
  deepLinked?: boolean;
}) {
  return (
    <article
      id={`notification-${notification.event_id}`}
      className={`rounded-xl border p-5 transition-all ${
        deepLinked
          ? "border-[var(--jade)] bg-[rgba(61,118,104,0.12)]"
          : notification.unread
            ? "border-[rgba(210,170,98,0.35)] bg-[rgba(210,170,98,0.06)]"
            : "border-[var(--border-subtle)] bg-[var(--surface)]"
      }`}
    >
      <div className="flex items-start gap-3">
        <Bell
          className={`mt-1 h-4 w-4 shrink-0 ${
            notification.unread ? "text-[var(--gold)]" : "text-[var(--text-muted)]"
          }`}
        />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <h2 className="font-serif text-lg font-semibold text-[var(--text-primary)]">
              {notification.headline}
            </h2>
            <time className="font-mono text-[11px] text-[var(--text-muted)]">
              {new Date(notification.occurred_at).toLocaleDateString()}
            </time>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
            {notification.summary}
          </p>
          <p className="mt-3 text-[11px] text-[var(--text-muted)]">
            {notification.sect_name} · {notification.notification_kind}
          </p>
          <div className="mt-4 flex gap-2">
            <button
              onClick={() => onAction(notification.event_id, "acknowledge")}
              disabled={pending}
              className="inline-flex h-9 items-center gap-2 rounded-md border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] active:scale-95 transition-all disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Check className="h-3.5 w-3.5" />
              {pending ? "Updating..." : "Acknowledge"}
            </button>
            <button
              onClick={() => onAction(notification.event_id, "dismiss")}
              disabled={pending}
              aria-label="Dismiss notification"
              title="Dismiss notification"
              className="grid h-9 w-9 place-items-center rounded-md border border-[var(--border-strong)] text-[var(--text-secondary)] hover:border-[var(--cinnabar)] active:scale-95 transition-all disabled:cursor-not-allowed disabled:opacity-50"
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
  const searchParams = useSearchParams();
  const [page, setPage] = useState(1);
  const [includeDismissed, setIncludeDismissed] = useState(false);
  const deepLinkedEventId = searchParams.get("event");
  const notifications = useNotificationsPage({ page, pageSize: PAGE_SIZE, includeDismissed });
  const summary = useNotificationSummary();
  const mutation = useSetNotificationState();
  const batchMutation = useSetNotificationsBatchState();
  const notificationActionKeys = useRef(new Map<string, string>());
  const batchActionKeys = useRef(new Map<string, string>());
  const items = notifications.data || [];
  const unreadOnPage = items.filter((notification) => notification.unread).length;
  const canGoNext = items.length === PAGE_SIZE;
  const isPending = mutation.isPending || batchMutation.isPending;
  const featuredNotification = items.find((notification) => notification.unread) || items[0];

  const runBatchAction = (action: "acknowledge" | "dismiss") => {
    const eventIds = items.map((notification) => notification.event_id);
    if (!eventIds.length) return;
    const actionKey = `${action}:${[...eventIds].sort().join(",")}`;
    const idempotencyKey = batchActionKeys.current.get(actionKey) || crypto.randomUUID();
    batchActionKeys.current.set(actionKey, idempotencyKey);
    batchMutation.mutate(
      { eventIds, action, idempotencyKey },
      { onSuccess: () => batchActionKeys.current.delete(actionKey) },
    );
  };

  const runNotificationAction = (eventId: string, action: "acknowledge" | "dismiss") => {
    const actionKey = `${eventId}:${action}`;
    const idempotencyKey = notificationActionKeys.current.get(actionKey) || crypto.randomUUID();
    notificationActionKeys.current.set(actionKey, idempotencyKey);
    mutation.mutate(
      { eventId, action, idempotencyKey },
      { onSuccess: () => notificationActionKeys.current.delete(actionKey) },
    );
  };

  return (
    <AppShell headerTitle="Notifications Inbox" headerSubtitle="Notices of the Sect">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Today
      </Link>

      <header className="mb-8">
        <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Chronicles of the Unknown</p>
        <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Notifications</h1>
        <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
          Canonical discoveries, tradition advances, and identity changes that give future chronicles their shape.
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-[var(--text-muted)]">
          <span>{summary.isError && !summary.data ? "Unread count unavailable" : summary.isPending && !summary.data ? "Loading unread count…" : `${summary.data?.unread_count ?? unreadOnPage} unread`}</span>
          <span>·</span>
          <span>Page {page}</span>
          <span>·</span>
          <span>{includeDismissed ? "Showing dismissed" : "Active notices"}</span>
        </div>
      </header>

      {(notifications.isError || summary.isError) && (
        <div role="alert" className="mb-6 space-y-2 rounded-xl border border-[var(--cinnabar)] bg-[var(--surface)] p-4 text-xs text-[var(--text-secondary)]">
          {notifications.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Notifications could not be loaded{notifications.data?.length ? "; showing the last available page." : "."}</p><button type="button" onClick={() => void notifications.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry notifications</button></div>}
          {summary.isError && <div className="flex flex-wrap items-center justify-between gap-2"><p>Unread count could not be refreshed{summary.data ? "; showing the last available count." : "."}</p><button type="button" onClick={() => void summary.refetch()} className="inline-flex min-h-11 items-center gap-2 font-semibold text-[var(--jade)]"><RefreshCw className="h-4 w-4" /> Retry unread count</button></div>}
        </div>
      )}
      {((notifications.isPending && !notifications.data) || (summary.isPending && !summary.data)) && (
        <p role="status" className="mb-4 text-xs text-[var(--text-secondary)]">Loading notification records…</p>
      )}

      {featuredNotification && (
        <section className="mb-6 rounded-2xl border border-[rgba(217,160,91,0.35)] bg-[linear-gradient(135deg,rgba(29,25,19,0.96),rgba(18,22,24,0.96))] p-5 shadow-sm">
          <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Consequence loop</p>
          <h2 className="mt-2 font-serif text-xl font-bold text-[var(--text-primary)]">{featuredNotification.headline}</h2>
          <p className="mt-3 text-sm leading-7 text-[var(--text-secondary)]">{featuredNotification.summary}</p>
          <div className="mt-4 flex flex-wrap items-center gap-3 text-[11px] text-[var(--text-muted)]">
            <span>{featuredNotification.notification_kind}</span>
            <span>·</span>
            <span>{new Date(featuredNotification.occurred_at).toLocaleDateString()}</span>
          </div>
        </section>
      )}

      {(mutation.isError || batchMutation.isError) && (
        <p
          role="alert"
          className="mb-4 rounded-lg border border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.12)] p-3 text-xs text-[var(--cinnabar)]"
        >
          {mutation.error instanceof Error
            ? mutationMessage(mutation.error)
            : batchMutation.error instanceof Error
              ? mutationMessage(batchMutation.error)
              : "The notification update could not be saved."}
        </p>
      )}

      <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => runBatchAction("acknowledge")}
            disabled={isPending || !items.length}
            className="inline-flex h-9 items-center gap-2 rounded-md border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] active:scale-95 transition-all disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Check className="h-3.5 w-3.5" />
            {batchMutation.isPending ? "Updating..." : `Acknowledge Page (${unreadOnPage})`}
          </button>
          <button
            onClick={() => runBatchAction("dismiss")}
            disabled={isPending || !items.length}
            className="inline-flex h-9 items-center gap-2 rounded-md border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--cinnabar)] active:scale-95 transition-all disabled:cursor-not-allowed disabled:opacity-50"
          >
            <EyeOff className="h-3.5 w-3.5" />
            Dismiss Page
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => {
              setPage(1);
              setIncludeDismissed((value) => !value);
            }}
            className="inline-flex h-9 items-center gap-2 rounded-md border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] active:scale-95 transition-all"
          >
            {includeDismissed ? "Hide dismissed" : "Show dismissed"}
          </button>
          <button
            onClick={() => setPage((current) => Math.max(1, current - 1))}
            disabled={page === 1 || notifications.isFetching}
            className="inline-flex h-9 items-center gap-1 rounded-md border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] active:scale-95 transition-all disabled:cursor-not-allowed disabled:opacity-50"
          >
            <ChevronLeft className="h-3.5 w-3.5" /> Previous
          </button>
          <button
            onClick={() => setPage((current) => current + 1)}
            disabled={!canGoNext || notifications.isFetching}
            className="inline-flex h-9 items-center gap-1 rounded-md border border-[var(--border-strong)] px-3 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)] active:scale-95 transition-all disabled:cursor-not-allowed disabled:opacity-50"
          >
            Next <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <div className="space-y-4">
        {notifications.isPending && !notifications.data ? (
          <div role="status" className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-xs text-[var(--text-secondary)]">Loading notifications…</div>
        ) : notifications.isError && !notifications.data?.length ? (
          <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-xs text-[var(--text-secondary)]">The inbox is unavailable until notifications can be read.</div>
        ) : items.length ? (
          items.map((notification) => (
            <NotificationItem
              notification={notification}
              pending={isPending}
              deepLinked={Boolean(deepLinkedEventId && deepLinkedEventId === notification.event_id)}
              onAction={runNotificationAction}
              key={notification.event_id}
            />
          ))
        ) : (
          <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center">
            <Bell className="mx-auto h-6 w-6 text-[var(--gold)]" />
            <p className="mt-3 font-serif text-lg font-semibold">The archive is quiet</p>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              No unread notices needing attention right now.
            </p>
            <Link href="/chronicles" className="mt-4 inline-flex text-xs font-semibold text-[var(--jade)] hover:underline">
              Read the latest Chronicle →
            </Link>
          </div>
        )}
      </div>
    </AppShell>
  );
}

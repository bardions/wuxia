"use client";

import { AlertTriangle, CheckCircle2, ChevronLeft, ServerCog, TriangleAlert } from "lucide-react";
import { ApiClientError } from "@/lib/api-client";
import { useOperationalDashboard } from "@/lib/hooks";

function Metric({
  label,
  value,
  detail,
  warning = false,
}: {
  label: string;
  value: string;
  detail: string;
  warning?: boolean;
}) {
  return (
    <article
      className={`rounded-panel border p-5 ${
        warning
          ? "border-[rgba(207,106,93,0.38)] bg-[rgba(145,69,63,0.08)]"
          : "border-[var(--border-subtle)] bg-[var(--surface)]"
      }`}
    >
      <p className="text-xs uppercase tracking-[0.15em] text-[var(--text-muted)]">{label}</p>
      <p className={`mt-3 font-serif text-2xl ${warning ? "text-[var(--cinnabar)]" : "text-[var(--text-primary)]"}`}>
        {value}
      </p>
      <p className="mt-2 text-xs leading-5 text-[var(--text-secondary)]">{detail}</p>
    </article>
  );
}

function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`;
}

function errorMessage(error: unknown): { title: string; detail: string } {
  if (error instanceof ApiClientError) {
    if (error.status === 401) {
      return {
        title: "Your session expired",
        detail: "Sign in again to view operational telemetry.",
      };
    }
    if (error.status === 403) {
      return {
        title: "Admin access required",
        detail: "This dashboard is available only to administrator accounts.",
      };
    }
  }

  return {
    title: "Operational metrics unavailable",
    detail: "The admin metrics surface could not be loaded. Please retry shortly.",
  };
}

export function OperationsScreen() {
  const metricDate = new Date().toISOString().slice(0, 10);
  const dashboard = useOperationalDashboard(metricDate);
  const data = dashboard.data;
  const activeAlerts = data?.alerts.filter((alert) => alert.triggered) || [];

  return (
    <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12">
      <div className="mx-auto max-w-6xl">
        <a
          href="/"
          className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          <ChevronLeft className="h-4 w-4" /> Today
        </a>

        <header className="mb-8 flex flex-wrap items-end justify-between gap-5">
          <div>
            <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">
              Chronicles of the Unknown · internal
            </p>
            <h1 className="mt-2 font-serif text-3xl">Operational pulse</h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
              Release-facing telemetry for chronicle reliability and player return behavior.
            </p>
          </div>
          <span className="inline-flex items-center gap-2 rounded-full border border-[var(--border-strong)] px-3 py-1.5 text-xs text-[var(--text-muted)]">
            <ServerCog className="h-3.5 w-3.5" /> Admin surface
          </span>
        </header>

        {dashboard.isError && (
          <div
            role="alert"
            className="mb-6 rounded-panel border border-[rgba(207,106,93,0.38)] bg-[rgba(145,69,63,0.08)] p-5 text-sm text-[var(--cinnabar)]"
          >
            <p className="font-medium">{errorMessage(dashboard.error).title}</p>
            <p className="mt-1">{errorMessage(dashboard.error).detail}</p>
            <div className="mt-4 flex gap-2">
              <button
                type="button"
                onClick={() => dashboard.refetch()}
                className="rounded border border-[var(--border-strong)] px-3 py-1.5 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)]"
              >
                Retry
              </button>
              <a
                href="/login?next=%2Foperations"
                className="rounded border border-[var(--border-strong)] px-3 py-1.5 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)]"
              >
                Sign in
              </a>
            </div>
          </div>
        )}

        {data && (
          <>
            <section className="mb-8 flex items-center gap-3 rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
              {activeAlerts.length ? (
                <TriangleAlert className="h-5 w-5 text-[var(--cinnabar)]" />
              ) : (
                <CheckCircle2 className="h-5 w-5 text-[var(--jade)]" />
              )}
              <div>
                <p className="text-sm font-medium">
                  {activeAlerts.length
                    ? `${activeAlerts.length} threshold${activeAlerts.length === 1 ? "" : "s"} need attention`
                    : "The story pipeline is within thresholds"}
                </p>
                <p className="mt-1 text-xs text-[var(--text-secondary)]">
                  Metric date {data.metric_date} · {data.simulation_failures} simulation failures
                </p>
              </div>
            </section>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Metric
                label="Chronicle success"
                value={formatPercent(data.chronicle_success_rate)}
                detail="Share of chronicle generation requests completed successfully."
                warning={data.chronicle_success_rate < 0.95}
              />
              <Metric
                label="P95 chronicle latency"
                value={`${data.p95_chronicle_latency_seconds.toFixed(1)}s`}
                detail="Observed p95 latency for chronicle generation."
                warning={data.p95_chronicle_latency_seconds > 7}
              />
              <Metric
                label="Queue backlog"
                value={String(data.queue_pending)}
                detail={`${Math.round(data.queue_oldest_pending_age_seconds)}s oldest pending event.`}
                warning={data.queue_pending > 0}
              />
              <Metric
                label="Daily return"
                value={formatPercent(data.daily_return_rate)}
                detail="Share of players who returned for another daily read."
                warning={data.daily_return_rate < 0.2}
              />
            </div>

            <section className="mt-8 rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
              <h2 className="font-serif text-xl">Alert thresholds</h2>
              <p className="mt-2 text-sm text-[var(--text-secondary)]">
                Triggered alerts are based on configured operational thresholds.
              </p>

              <div className="mt-4 space-y-3">
                {data.alerts.map((alert) => (
                  <article
                    key={alert.code}
                    className={`rounded border p-3 ${
                      alert.triggered
                        ? "border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.1)]"
                        : "border-[var(--border-subtle)]"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-3">
                      <p className="text-sm font-medium text-[var(--text-primary)]">{alert.message}</p>
                      {alert.triggered ? (
                        <span className="inline-flex items-center gap-1 text-xs text-[var(--cinnabar)]">
                          <AlertTriangle className="h-3.5 w-3.5" /> Triggered
                        </span>
                      ) : (
                        <span className="text-xs text-[var(--text-muted)]">Within threshold</span>
                      )}
                    </div>
                    <p className="mt-2 text-xs text-[var(--text-secondary)]">
                      {alert.code} · value {alert.value} · threshold {alert.threshold}
                    </p>
                  </article>
                ))}
              </div>
            </section>
          </>
        )}
      </div>
    </main>
  );
}

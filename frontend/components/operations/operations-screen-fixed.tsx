"use client";

import React from "react";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, ChevronLeft, ChevronRight, ServerCog, Sparkles, TriangleAlert } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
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
      className={`rounded-xl border p-5 ${
        warning
          ? "border-[rgba(207,106,93,0.38)] bg-[rgba(145,69,63,0.08)]"
          : "border-[var(--border-subtle)] bg-[var(--surface)]"
      }`}
    >
      <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">{label}</p>
      <p
        className={`mt-2 font-serif text-2xl font-bold ${
          warning ? "text-[var(--cinnabar)]" : "text-[var(--text-primary)]"
        }`}
      >
        {value}
      </p>
      <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">{detail}</p>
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
    <AppShell headerTitle="Operational Pulse" headerSubtitle="Internal Reliability & SRE">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Today
      </Link>

      <header className="mb-8 flex flex-wrap items-end justify-between gap-5">
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">
            Chronicles of the Unknown · SRE Dashboard
          </p>
          <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Operational Pulse</h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            Release-facing telemetry for chronicle reliability, outbox queue health, and player return rates.
          </p>
        </div>
        <span className="inline-flex items-center gap-2 rounded-full border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-1.5 text-xs text-[var(--text-muted)]">
          <ServerCog className="h-3.5 w-3.5" /> Admin surface
        </span>
      </header>

      {dashboard.isError && (
        <div
          role="alert"
          className="mb-6 rounded-xl border border-[rgba(207,106,93,0.38)] bg-[rgba(145,69,63,0.08)] p-5 text-xs text-[var(--cinnabar)]"
        >
          <p className="font-semibold text-sm">{errorMessage(dashboard.error).title}</p>
          <p className="mt-1">{errorMessage(dashboard.error).detail}</p>
          <div className="mt-4 flex gap-2">
            <button
              type="button"
              onClick={() => dashboard.refetch()}
              className="rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-3 py-1.5 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)]"
            >
              Retry
            </button>
            <Link
              href="/login?next=%2Foperations"
              className="rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-3 py-1.5 text-xs text-[var(--text-secondary)] hover:border-[var(--jade)]"
            >
              Sign In
            </Link>
          </div>
        </div>
      )}

      {data && (
        <>
          <section className="mb-6 flex items-center gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            {activeAlerts.length ? (
              <TriangleAlert className="h-5 w-5 text-[var(--cinnabar)] shrink-0" />
            ) : (
              <CheckCircle2 className="h-5 w-5 text-[var(--jade)] shrink-0" />
            )}
            <div>
              <p className="text-xs font-semibold sm:text-sm">
                {activeAlerts.length
                  ? `${activeAlerts.length} threshold${activeAlerts.length === 1 ? "" : "s"} need attention`
                  : "The story pipeline is within safe operational thresholds"}
              </p>
              <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
                Metric date {data.metric_date} · {data.simulation_failures} simulation failures
              </p>
            </div>
          </section>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
            <Metric
              label="Chronicle Success"
              value={formatPercent(data.chronicle_success_rate)}
              detail="Share of chronicle generation requests completed successfully."
              warning={data.chronicle_success_rate < 0.95}
            />
            <Metric
              label="P95 Chronicle Latency"
              value={`${data.p95_chronicle_latency_seconds.toFixed(1)}s`}
              detail="Observed p95 latency for chronicle narrative generation."
              warning={data.p95_chronicle_latency_seconds > 7}
            />
            <Metric
              label="Queue Backlog"
              value={String(data.queue_pending)}
              detail={`${Math.round(data.queue_oldest_pending_age_seconds)}s oldest pending event.`}
              warning={data.queue_pending > 0}
            />
            <Metric
              label="Decision Completion"
              value={String(data.decision_completed_players ?? 0)}
              detail="Unique players who completed a sect decision this period."
            />
            <Metric
              label="Return After Consequence"
              value={String(data.return_after_consequence_players ?? 0)}
              detail="Players who came back after a decisive consequence."
            />
            <Metric
              label="Daily Return Rate"
              value={formatPercent(data.daily_return_rate)}
              detail="Share of players who returned for another daily read."
              warning={data.daily_return_rate < 0.2}
            />
          </div>

          <section className="mt-8 border-y border-[var(--border-subtle)] py-5">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 className="font-serif text-lg font-bold">Alpha Funnel</h2>
              <span className="font-mono text-xs text-[var(--text-muted)]">Unique players · {data.metric_date}</span>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-x-4 gap-y-5 sm:grid-cols-4 lg:grid-cols-8">
              <Metric label="Registered" value={String(data.registration_players ?? 0)} detail="Players registered today." />
              <Metric label="Onboarded" value={String(data.onboarding_completed_players ?? 0)} detail="Players who completed the Arrival Letter." />
              <Metric label="Day Enqueued" value={String(data.daily_runs_enqueued_players ?? 0)} detail="Players who enqueued a daily simulation." />
              <Metric label="Actions" value={String(data.action_submitted_players ?? 0)} detail="Players who submitted a sect action." />
              <Metric label="Chronicles Opened" value={String(data.chronicle_open_players ?? 0)} detail="Players who opened the Chronicle." />
              <Metric label="Sites Viewed" value={String(data.historical_sites_viewed_players ?? 0)} detail="Players who opened Historical Sites." />
              <Metric label="Expeditions" value={String(data.expeditions_submitted_players ?? 0)} detail="Players who submitted a site expedition." />
              <Metric label="Results Viewed" value={String(data.expedition_results_viewed_players ?? 0)} detail="Players who viewed a resolved expedition result." />
            </div>
            <div className="mt-5 grid grid-cols-2 gap-x-4 gap-y-5 border-t border-[var(--border-subtle)] pt-4 sm:grid-cols-3 lg:grid-cols-6">
              <Metric label="Registration → Onboarding" value={formatPercent(data.registration_to_onboarding_rate ?? 0)} detail="Same-day unique-player conversion." />
              <Metric label="Onboarding → Daily Run" value={formatPercent(data.onboarding_to_daily_run_rate ?? 0)} detail="Same-day unique-player conversion." />
              <Metric label="Action → Chronicle Open" value={formatPercent(data.action_to_chronicle_open_rate ?? 0)} detail="Same-day unique-player conversion." />
              <Metric label="Site → Expedition" value={formatPercent(data.site_to_expedition_rate ?? 0)} detail="Same-day unique-player conversion." />
              <Metric label="Expedition → Result" value={formatPercent(data.expedition_to_result_rate ?? 0)} detail="Same-day unique-player conversion." />
              <Metric label="Time to First Chronicle" value={`${((data.avg_time_to_first_chronicle_seconds ?? 0) / 60).toFixed(1)}m`} detail="Average registration-to-first-Chronicle time for today's first Chronicles." />
            </div>
          </section>

          <section className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Metric label="Storyteller Fallbacks" value={String(data.storyteller_fallbacks ?? 0)} detail="Daily chronicles rendered with deterministic fallback." />
            <Metric label="Storyteller Failures" value={String(data.storyteller_failures ?? 0)} detail="Fallbacks specifically caused by a storyteller generation failure." warning={(data.storyteller_failures ?? 0) > 0} />
            <Metric label="Simulation Failures" value={String(data.simulation_failures)} detail="Daily runs currently failed or dead-lettered." warning={data.simulation_failures > 0} />
            <Metric label="Worker Failure Ticks" value={String(data.worker_failure_ticks ?? 0)} detail={`${data.worker_failures ?? 0} loop failures recorded across worker ticks.`} warning={(data.worker_failures ?? 0) > 0} />
          </section>

          <section className="mt-8 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6">
            <h2 className="font-serif text-lg font-bold">Alert Thresholds</h2>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              Operational alerts computed from threshold policies.
            </p>

            <div className="mt-4 space-y-3">
              {data.alerts.map((alert) => (
                <article
                  key={alert.code}
                  className={`rounded-lg border p-3.5 ${
                    alert.triggered
                      ? "border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.1)]"
                      : "border-[var(--border-subtle)] bg-[var(--surface-raised)]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-xs font-semibold text-[var(--text-primary)]">{alert.message}</p>
                    {alert.triggered ? (
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[var(--cinnabar)]">
                        <AlertTriangle className="h-3.5 w-3.5" /> Triggered
                      </span>
                    ) : (
                      <span className="text-[11px] text-[var(--text-muted)]">Normal</span>
                    )}
                  </div>
                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-2 text-[11px]">
                    <span className="text-[var(--text-secondary)] font-mono">
                      {alert.code} · value: {alert.value} · threshold: {alert.threshold}
                    </span>
                    {alert.triggered && (
                      <Link
                        href={
                          alert.code.includes("CHRONICLE") || alert.code.includes("LATENCY")
                            ? "/chronicles"
                            : alert.code.includes("QUEUE") || alert.code.includes("SIMULATION")
                            ? "/story-chains"
                            : "/notifications"
                        }
                        className="inline-flex items-center gap-1 font-semibold text-[var(--gold)] hover:underline"
                      >
                        <span>Investigate pipeline traces</span>
                        <ChevronRight className="h-3.5 w-3.5" />
                      </Link>
                    )}
                  </div>
                </article>
              ))}
            </div>
          </section>
        </>
      )}
    </AppShell>
  );
}

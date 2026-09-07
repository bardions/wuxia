"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, ChevronLeft, Clock3, Gauge, ServerCog, TriangleAlert } from "lucide-react";

export type OperationalAlert = { code: string; severity: string; triggered: boolean; value: number; threshold: number; message: string };
export type OperationalDashboard = {
  metric_date: string;
  queue_pending: number;
  queue_processing: number;
  queue_failed: number;
  queue_dead_letter: number;
  queue_published: number;
  queue_oldest_pending_age_seconds: number;
  chronicle_success_rate: number;
  simulation_failures: number;
  avg_chronicle_latency_seconds: number;
  p95_chronicle_latency_seconds: number;
  chronicle_open_rate: number;
  notification_interaction_rate: number;
  daily_return_rate: number;
  alerts: OperationalAlert[];
};

async function getOperationalDashboard(): Promise<OperationalDashboard> {
  const response = await fetch(`/api/admin/operational-dashboard?metric_date=${new Date().toISOString().slice(0, 10)}`, { credentials: "include" });
  if (!response.ok) throw new Error(`OPS_${response.status}`);
  return response.json() as Promise<OperationalDashboard>;
+}

export function OperationsScreen() {
  const metricDate = new Date().toISOString().slice(0, 10);
  const dashboard = useQuery({ queryKey: queryKeys.operations(metricDate), queryFn: getOperationalDashboard, staleTime: 30_000 });
  const data = dashboard.data;
  const activeAlerts = data?.alerts.filter((alert) => alert.triggered) || [];
+export function OperationsScreen() {
+  const dashboard = useQuery({ queryKey: ["operations", "dashboard", new Date().toISOString().slice(0, 10)], queryFn: getOperationalDashboard, staleTime: 30_000 });
+  const data = dashboard.data;
+  const activeAlerts = data?.alerts.filter((alert) => alert.triggered) || [];
+  return <main className="min-h-screen bg-[var(--background)] px-5 py-8 pb-20 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12"><div className="mx-auto max-w-6xl"><a href="/" className="mb-8 inline-flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"><ChevronLeft className="h-4 w-4" /> Today</a><header className="mb-8 flex flex-wrap items-end justify-between gap-5"><div><p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Chronicles of the Unknown · internal</p><h1 className="mt-2 font-serif text-3xl">Operational pulse</h1><p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">A release-facing view of whether the world is delivering stories reliably and whether players are returning to read them.</p></div><span className="inline-flex items-center gap-2 rounded-full border border-[var(--border-strong)] px-3 py-1.5 text-xs text-[var(--text-muted)]"><ServerCog className="h-3.5 w-3.5" /> Admin surface</span></header>{dashboard.isError && <div role="alert" className="mb-6 rounded-panel border border-[rgba(207,106,93,0.38)] bg-[rgba(145,69,63,0.08)] p-5 text-sm text-[var(--cinnabar)]">Operational metrics are unavailable or this account is not an administrator.</div>}{data && <><section className="mb-8 flex items-center gap-3 rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5">{activeAlerts.length ? <TriangleAlert className="h-5 w-5 text-[var(--cinnabar)]" /> : <CheckCircle2 className="h-5 w-5 text-[var(--jade)]" />}<div><p className="text-sm font-medium">{activeAlerts.length ? `${activeAlerts.length} threshold${activeAlerts.length === 1 ? "" : "s"} need attention` : "The story pipeline is within thresholds"}</p><p className="mt-1 text-xs text-[var(--text-secondary)]">Metric date {data.metric_date} · {data.simulation_failures} simulation failures</p></div></section><div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Chronicle success" value={`${Math.round(data.chronicle_success_rate * 100)}%`} detail={`P95 latency ${Math.round(data.p95_chronicle_latency_seconds)}s`} warning={data.chronicle_success_rate < 0.9} /><Metric label="Queue pending" value={String(data.queue_pending)} detail={`${data.queue_oldest_pending_age_seconds}s oldest pending`} warning={data.queue_oldest_pending_age_seconds > 180} /><Metric label="Daily return" value={`${Math.round(data.daily_return_rate * 100)}%`} detail={`${Math.round(data.chronicle_open_rate * 100)}% Chronicle open rate`} warning={data.daily_return_rate < 0.2} /><Metric label="Notifications" value={`${Math.round(data.notification_interaction_rate * 100)}%`} detail="Interaction rate" warning={data.notification_interaction_rate < 0.2} /></div><section className="mt-8"><div className="mb-4 flex items-center gap-2"><AlertTriangle className="h-4 w-4 text-[var(--gold)]" /><h2 className="font-serif text-xl">Threshold watch</h2></div><div className="space-y-3">{data.alerts.map((alert) => <article className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--border-subtle)] py-4" key={alert.code}><div><p className="text-sm text-[var(--text-primary)]">{alert.message}</p><p className="mt-1 text-xs text-[var(--text-muted)]">{alert.code} · threshold {alert.threshold}</p></div><span className={`rounded-full border px-3 py-1 text-xs ${alert.triggered ? "border-[rgba(207,106,93,0.38)] text-[var(--cinnabar)]" : "border-[rgba(118,170,152,0.35)] text-[var(--jade)]"}`}>{alert.triggered ? "Attention" : "Within range"}</span></article>)}</div></section></>}</div></main>;
+}

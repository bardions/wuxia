"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, Compass, LoaderCircle, MapPin, Send } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { ApiClientError } from "@/lib/api-client";
import {
  useAgents,
  useExplorationRoutes,
  useHistoricalExpeditions,
  useHistoricalSites,
  usePlayer,
  useRecordExplorationRoute,
  useSubmitHistoricalExpedition,
} from "@/lib/hooks";
import { recordHistoricalExpeditionResultViewed } from "@/lib/api";
import { EventSourceLink } from "@/components/events/consequence-timeline";
import { useOnlineStatus } from "@/lib/use-online-status";
import { SafeRetreatResponse } from "./safe-retreat-response";

const blockerCopy: Record<string, string> = {
  site_resolution_profile_missing: "This site has no expedition profile yet.",
  site_not_expedition_ready: "The site is not in an expedition-ready state.",
  private_site_ownership_changed: "Your sect no longer owns this private site.",
  unsupported_site_resolution_profile: "The site's expedition profile is not supported.",
  roster_agent_not_found: "A selected disciple is no longer available.",
  expedition_leader_not_in_roster: "Choose a leader who is included in the roster.",
  route_not_traversable: "The recorded route is no longer traversable.",
  route_roster_ownership_changed: "A selected disciple is no longer in your sect.",
  route_traversal_worker_retry: "Route traversal is still awaiting a worker retry.",
  route_traversal_worker_dead_lettered: "Route traversal needs operational review.",
  hazard_response_required: "The passage is paused for an explicit hazard response.",
  hazard_response_failed: "The response failed; the passage remains unresolved.",
  passage_withdrawn: "The group withdrew. This expedition cannot progress.",
};

export function HistoricalSitesScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const agents = useAgents(sect?.id);
  const sites = useHistoricalSites(sect?.id);
  const expeditions = useHistoricalExpeditions(sect?.id);
  const submit = useSubmitHistoricalExpedition(sect?.id);
  const routeFeatureEnabled = process.env.NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED === "true";
  const perceptionDetectionEnabled = process.env.NEXT_PUBLIC_PERCEPTION_DETECTION_ENABLED === "true";
  const isOnline = useOnlineStatus();
  const [siteId, setSiteId] = useState("");
  const [routeId, setRouteId] = useState("");
  const [leaderId, setLeaderId] = useState("");
  const [memberIds, setMemberIds] = useState<string[]>([]);
  const [recoveryAgentId, setRecoveryAgentId] = useState("");
  const [detectorAgentId, setDetectorAgentId] = useState("");
  const [detectionKind, setDetectionKind] = useState<"" | "clue" | "hazard">("");
  const [strategy, setStrategy] = useState<"grouped" | "split">("grouped");
  const viewedSubmissionIds = useRef(new Set<string>());
  const expeditionAttempt = useRef<{ fingerprint: string; idempotencyKey: string } | null>(null);
  useEffect(() => { expeditionAttempt.current = null; }, [player.data?.id, sect?.id]);

  const selectedSite = sites.data?.find((site) => site.id === siteId) ?? sites.data?.[0];
  const routes = useExplorationRoutes(
    player.data?.id,
    sect?.id,
    selectedSite?.id,
    routeFeatureEnabled && isOnline,
  );
  const routeSourceUnsupported =
    routes.error instanceof ApiClientError &&
    routes.error.code === "CROSS_SECT_ROUTE_PROVENANCE_UNSUPPORTED";
  const recordRoute = useRecordExplorationRoute(
    player.data?.id,
    sect?.id,
    selectedSite?.id,
  );
  const resetRecordRoute = recordRoute.reset;
  const selectedRoute = isOnline ? routes.data?.find((route) => route.id === routeId) : undefined;
  const sortedExpeditions = useMemo(
    () => [...(expeditions.data ?? [])].sort((a, b) => b.submitted_at.localeCompare(a.submitted_at)),
    [expeditions.data],
  );
  const visibleExpeditions = isOnline ? sortedExpeditions : [];
  const agentsById = useMemo(
    () => new Map((agents.data ?? []).map((agent) => [agent.id, agent])),
    [agents.data],
  );

  useEffect(() => {
    if (!sect || !isOnline) return;
    for (const expedition of sortedExpeditions) {
      if (expedition.resolution_status !== "resolved" || viewedSubmissionIds.current.has(expedition.id)) continue;
      viewedSubmissionIds.current.add(expedition.id);
      void recordHistoricalExpeditionResultViewed(sect.id, expedition.id).catch(() => {
        viewedSubmissionIds.current.delete(expedition.id);
      });
    }
  }, [isOnline, sect, sortedExpeditions]);
  useEffect(() => {
    setRouteId("");
    setDetectionKind("");
    setDetectorAgentId("");
    resetRecordRoute();
  }, [resetRecordRoute, selectedSite?.id]);
  const chosenLeader = leaderId || agents.data?.[0]?.id || "";
  const roster = chosenLeader && !memberIds.includes(chosenLeader) ? [...memberIds, chosenLeader] : memberIds;
  const selectedRecoveryAgentId = roster.includes(recoveryAgentId) ? recoveryAgentId : "";
  const selectedDetectorAgentId = perceptionDetectionEnabled && selectedRoute?.has_detection_fact && roster.includes(detectorAgentId) ? detectorAgentId : "";
  const canSubmit = Boolean(
    selectedSite &&
      selectedSite.has_resolution_profile &&
      ["declining", "ruined"].includes(selectedSite.lifecycle_state) &&
      chosenLeader &&
      roster.length > 0 &&
      isOnline &&
      !submit.isPending,
  );
  const canRecordRoute = Boolean(
    routeFeatureEnabled &&
      selectedSite &&
      selectedSite.has_resolution_profile &&
      ["declining", "ruined"].includes(selectedSite.lifecycle_state) &&
      (routes.data?.length === 0 || (perceptionDetectionEnabled && routes.data?.every((route) => !route.has_detection_fact))) &&
      isOnline &&
      !recordRoute.isPending,
  );

  const toggleMember = (agentId: string) => {
    setMemberIds((current) =>
      current.includes(agentId) ? current.filter((id) => id !== agentId) : [...current, agentId],
    );
    if (recoveryAgentId === agentId) setRecoveryAgentId("");
  };

  const sendExpedition = () => {
    if (!selectedSite || !chosenLeader) return;
    const selectedRoster = Array.from(new Set([...memberIds, chosenLeader]));
    const input = {
      siteId: selectedSite.id,
      leaderAgentId: chosenLeader,
      memberAgentIds: selectedRoster,
      recoveryAgentId: selectedRecoveryAgentId || undefined,
      detectorAgentId: selectedDetectorAgentId || undefined,
      strategy,
      routeId: selectedRoute?.id,
    };
    const fingerprint = JSON.stringify({ playerId: player.data?.id, sectId: sect?.id, ...input });
    if (expeditionAttempt.current?.fingerprint !== fingerprint) {
      expeditionAttempt.current = { fingerprint, idempotencyKey: crypto.randomUUID() };
    }
    const idempotencyKey = expeditionAttempt.current.idempotencyKey;
    submit.mutate({ ...input, idempotencyKey }, {
      onSuccess: () => {
        if (expeditionAttempt.current?.idempotencyKey === idempotencyKey) expeditionAttempt.current = null;
      },
    });
  };

  return (
    <AppShell headerTitle="Historical Sites" headerSubtitle="Field records and expeditions">
      <div className="mx-auto max-w-5xl space-y-8 px-4 py-6 sm:px-6">
        {!sect && <p className="text-sm text-[var(--text-secondary)]">Create a sect to view its site records.</p>}
        {sect && !sites.data && sites.isPending && <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading site records…" : "Site records are not cached for offline use."} />}
        {sites.isError && <AsyncStateNotice kind={sites.data ? "stale" : isOnline ? "error" : "offline"} message={sites.data ? "Site-record refresh failed; cached results are unchanged." : isOnline ? "Site records could not be loaded." : "Site records are not cached for offline use."} onRetry={isOnline ? () => void sites.refetch() : undefined} retryLabel="Retry site records" />}
        {sect && !sites.data && !sites.isPending && !sites.isError && !isOnline && <AsyncStateNotice kind="offline" message="Site records are not cached for offline use." />}
        {sect && sites.data && sites.data.length === 0 && (
          <section className="border-y border-[var(--border-subtle)] py-8">
            <div className="flex items-center gap-3">
              <Compass className="h-5 w-5 text-[var(--jade)]" aria-hidden="true" />
              <h1 className="font-serif text-xl text-[var(--text-primary)]">No sites recorded</h1>
            </div>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
              No qualifying site source has been recorded for this sect. Expeditions can visit existing eligible sites; they do not create new sites.
            </p>
          </section>
        )}

        {sites.data && sites.data.length > 0 && (
          <div className="grid gap-8 lg:grid-cols-[minmax(0,1.1fr)_minmax(320px,0.9fr)]">
            <section aria-labelledby="site-list-heading">
              <div className="mb-4 flex items-baseline justify-between border-b border-[var(--border-subtle)] pb-3">
                <h1 id="site-list-heading" className="font-serif text-xl text-[var(--text-primary)]">Recorded Sites</h1>
                <span className="font-mono text-xs text-[var(--text-secondary)]">{sites.data.length} recorded</span>
              </div>
              <ul className="divide-y divide-[var(--border-subtle)]">
                {sites.data.map((site) => (
                  <li key={site.id}>
                    <button
                      type="button"
                      onClick={() => setSiteId(site.id)}
                      aria-pressed={selectedSite?.id === site.id}
                      className="flex w-full items-start gap-3 py-4 text-left hover:bg-[var(--surface-raised)] aria-pressed:bg-[var(--surface-raised)]"
                    >
                      <MapPin className="mt-1 h-4 w-4 shrink-0 text-[var(--jade)]" aria-hidden="true" />
                      <span className="min-w-0 flex-1">
                        <span className="block font-medium text-[var(--text-primary)]">{site.site_kind.replaceAll("_", " ")}</span>
                        <span className="mt-1 block text-xs capitalize text-[var(--text-secondary)]">
                          {site.origin_family} · {site.lifecycle_state} · {site.visibility_scope}
                        </span>
                        <span className="mt-1 block font-mono text-[10px] text-[var(--text-secondary)]">Region {site.region_id.slice(0, 8)}</span>
                      </span>
                      {!site.has_resolution_profile && <span className="text-xs text-[var(--text-secondary)]">No expedition profile</span>}
                    </button>
                  </li>
                ))}
              </ul>
            </section>

            <section aria-labelledby="expedition-heading" className="border-t border-[var(--border-subtle)] pt-4 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-0">
              <h2 id="expedition-heading" className="font-serif text-xl text-[var(--text-primary)]">Send an Expedition</h2>
              {!isOnline && <AsyncStateNotice kind="offline" message="Expeditions are online-only. Reconnect before submitting." />}
              {selectedSite && !["declining", "ruined"].includes(selectedSite.lifecycle_state) && (
                <p className="mt-3 text-sm text-[var(--text-secondary)]">This site is recorded, but its current state is not expedition-ready.</p>
              )}
              {selectedSite && !selectedSite.has_resolution_profile && (
                <p className="mt-3 text-sm text-[var(--text-secondary)]">No deterministic expedition profile has been recorded for this site.</p>
              )}
              {selectedSite?.has_resolution_profile && (
                <p role="note" className="mt-3 text-sm text-[var(--text-secondary)]">
                  An expedition profile is recorded. The server still validates the selected roster and resolver inputs; a profile alone does not guarantee readiness or success. A submission receipt is pending, not a completed expedition.
                </p>
              )}
              {routeFeatureEnabled && selectedSite && (
                <details className="mt-4 rounded-lg border border-[var(--border-subtle)] px-3">
                  <summary className="min-h-11 cursor-pointer py-3 text-sm font-medium text-[var(--text-primary)]">Optional approach and detection</summary>
                <section aria-labelledby="route-heading" className="pb-4">
                  <h3 id="route-heading" className="font-serif text-lg text-[var(--text-primary)]">Known approach</h3>
                  <p className="mt-1 text-xs leading-5 text-[var(--text-secondary)]">
                    Record one route for this existing site, then explicitly choose whether this expedition follows it. Route completion is resolved by the worker.
                  </p>
                  {!isOnline && <AsyncStateNotice kind="offline" message="Route records are private and available online only." />}
                  {isOnline && perceptionDetectionEnabled && (
                    <p role="note" className="mt-2 text-xs leading-5 text-[var(--text-secondary)]">
                      Choose an optional clue or active hazard. The server must validate an explicit canonical source and its difficulty; missing or inactive facts remain unavailable. Detection does not mitigate hazards.
                    </p>
                  )}
                  {isOnline && routes.isPending && <p className="mt-2 text-xs text-[var(--text-secondary)]">Loading recorded routes…</p>}
                  {isOnline && routes.isError && (routeSourceUnsupported ? (
                    <p role="status" className="mt-2 text-sm text-[var(--text-secondary)]">
                      This site is visible to your sect, but route traversal requires a canonical source in your sect.
                    </p>
                  ) : (
                    <AsyncStateNotice kind="error" message="Recorded routes could not be loaded." onRetry={() => void routes.refetch()} retryLabel="Retry routes" />
                  ))}
                  {isOnline && routes.data && (routes.data.length === 0 || (perceptionDetectionEnabled && routes.data.every((route) => !route.has_detection_fact))) && (
                    <div className="mt-3">
                      <p className="text-sm text-[var(--text-secondary)]">{routes.data.length === 0 ? "No route has been recorded for this site." : "This route has no detection source. Only a valid canonical source can be attached."}</p>
                      {perceptionDetectionEnabled && (
                        <label className="mt-3 block text-sm text-[var(--text-primary)]">
                          Optional detection source
                          <select value={detectionKind} onChange={(event) => setDetectionKind(event.target.value as "" | "clue" | "hazard")} className="mt-1 block min-h-11 w-full border border-[var(--border-subtle)] bg-[var(--surface)] px-3 py-2">
                            <option value="">No detection</option>
                            <option value="clue">Canonical site-origin clue</option>
                            <option value="hazard">Canonical active passage hazard</option>
                          </select>
                        </label>
                      )}
                      <button
                        type="button"
                        disabled={!canRecordRoute || (routes.data.length > 0 && !detectionKind)}
                        onClick={() => recordRoute.mutate(perceptionDetectionEnabled ? detectionKind || undefined : undefined)}
                        className="mt-3 inline-flex min-h-11 items-center gap-2 border border-[var(--jade)] px-4 py-2 text-sm font-medium text-[var(--jade)] disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {recordRoute.isPending && <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />}
                        Record approach
                      </button>
                    </div>
                  )}
                  {isOnline && perceptionDetectionEnabled && selectedRoute?.has_detection_fact && (
                    <label className="mt-3 block text-sm text-[var(--text-primary)]">
                      Perception investigator
                      <select value={selectedDetectorAgentId} onChange={(event) => setDetectorAgentId(event.target.value)} className="mt-1 block min-h-11 w-full border border-[var(--border-subtle)] bg-[var(--surface)] px-3 py-2">
                        <option value="">Skip detection</option>
                        {roster.map((agentId) => <option key={agentId} value={agentId}>{agentsById.get(agentId)?.name ?? agentId}</option>)}
                      </select>
                    </label>
                  )}
                  {isOnline && routes.data && routes.data.length > 0 && (
                    <label className="mt-3 block text-sm text-[var(--text-primary)]">
                      Route for this expedition
                      <select
                        value={routeId}
                        onChange={(event) => setRouteId(event.target.value)}
                        className="mt-1 block min-h-11 w-full border border-[var(--border-subtle)] bg-[var(--surface)] px-3 py-2 text-sm"
                      >
                        <option value="">No route selected</option>
                        {routes.data.map((route) => (
                          <option key={route.id} value={route.id} disabled={!route.traversable}>
                            Route v{route.route_version} · {Math.round(route.base_duration_seconds / 60)} min
                            {!route.traversable ? " · blocked" : ""}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  {isOnline && recordRoute.error && <AsyncStateNotice kind="error" message={recordRoute.error.message} />}
                  {isOnline && recordRoute.data?.site_id === selectedSite.id && <p role="status" className="mt-2 text-xs text-[var(--jade)]">Route recorded. Choose it above to include traversal.</p>}
                  {selectedRoute && (
                    <p className="mt-2 text-xs text-[var(--text-secondary)]">
                      The worker will resolve this route after the server-recorded expected return time.
                    </p>
                  )}
                </section>
                </details>
              )}
              <div className="mt-5 space-y-4">
                <h3 className="font-serif text-lg text-[var(--text-primary)]">Required expedition choices</h3>
                <label className="block text-sm text-[var(--text-primary)]">
                  Leader
                  <select value={chosenLeader} onChange={(event) => setLeaderId(event.target.value)} className="mt-1 block min-h-11 w-full border border-[var(--border-subtle)] bg-[var(--surface)] px-3 py-2 text-sm">
                    <option value="">Choose a leader</option>
                    {(agents.data ?? []).map((agent) => <option key={agent.id} value={agent.id}>{agent.name}</option>)}
                  </select>
                </label>
                <fieldset>
                  <legend className="mb-2 text-sm text-[var(--text-primary)]">Expedition roster</legend>
                  <div className="max-h-48 space-y-2 overflow-y-auto border border-[var(--border-subtle)] p-3">
                    {(agents.data ?? []).map((agent) => (
                      <label key={agent.id} className="flex min-h-11 items-center gap-2 text-sm text-[var(--text-secondary)]">
                        <input type="checkbox" checked={agent.id === chosenLeader || memberIds.includes(agent.id)} disabled={agent.id === chosenLeader} onChange={() => toggleMember(agent.id)} />
                        <span>{agent.name}</span>
                        {agent.id === chosenLeader && <span className="text-xs">Leader</span>}
                      </label>
                    ))}
                  </div>
                </fieldset>
                <fieldset>
                  <legend className="mb-2 text-sm text-[var(--text-primary)]">Strategy</legend>
                  <div className="flex gap-4">
                    {(["grouped", "split"] as const).map((value) => (
                      <label key={value} className="flex min-h-11 items-center gap-2 text-sm capitalize text-[var(--text-secondary)]">
                        <input type="radio" name="expedition-strategy" value={value} checked={strategy === value} onChange={() => setStrategy(value)} />
                        {value}
                      </label>
                    ))}
                  </div>
                </fieldset>
                <details className="rounded-lg border border-[var(--border-subtle)] px-3">
                  <summary className="min-h-11 cursor-pointer py-3 text-sm font-medium text-[var(--text-primary)]">Optional evidence investigator</summary>
                <label className="block text-sm text-[var(--text-primary)]">
                  Evidence investigator (optional)
                  <select
                    value={selectedRecoveryAgentId}
                    onChange={(event) => setRecoveryAgentId(event.target.value)}
                    className="mt-1 block min-h-11 w-full border border-[var(--border-subtle)] bg-[var(--surface)] px-3 py-2 text-sm"
                  >
                    <option value="">No investigator selected</option>
                    {(agents.data ?? []).filter((agent) => roster.includes(agent.id)).map((agent) => (
                      <option key={agent.id} value={agent.id}>{agent.name}</option>
                    ))}
                  </select>
                  <span className="mt-1 block text-xs text-[var(--text-secondary)]">
                    Only this selected roster member can gain Discovery from a successful artifact recovery.
                    Combat participation alone does not grant Discovery.
                  </span>
                </label>
                </details>
                <button type="button" disabled={!canSubmit} onClick={sendExpedition} className="inline-flex min-h-11 items-center gap-2 border border-[var(--jade)] bg-[var(--jade)] px-4 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50">
                  {submit.isPending ? <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" /> : <Send className="h-4 w-4" aria-hidden="true" />}
                  Submit expedition
                </button>
                {submit.error && <AsyncStateNotice kind="error" message={submit.error.message} />}
                {submit.data && <p role="status" className="text-sm text-[var(--jade)]">Expedition submitted. Its result will appear below.</p>}
              </div>
            </section>
          </div>
        )}

        <section aria-labelledby="expedition-history-heading" className="border-t border-[var(--border-subtle)] pt-5">
          <h2 id="expedition-history-heading" className="font-serif text-xl text-[var(--text-primary)]">Expedition Records</h2>
          {!isOnline && <AsyncStateNotice kind="offline" message="Expedition records are not cached for offline use." />}
          {isOnline && sect && !expeditions.data && expeditions.isPending && <AsyncStateNotice kind="loading" message="Loading expedition records…" />}
          {isOnline && expeditions.isError && <AsyncStateNotice kind={expeditions.data ? "stale" : "error"} message={expeditions.data ? "Expedition-record refresh failed; cached results are unchanged." : "Expedition records could not be loaded."} onRetry={() => void expeditions.refetch()} retryLabel="Retry expedition records" />}
          {isOnline && expeditions.data?.length === 0 && !expeditions.isError && <p className="mt-3 text-sm text-[var(--text-secondary)]">No expedition submissions yet.</p>}
          <ul className="mt-3 divide-y divide-[var(--border-subtle)]">
            {visibleExpeditions.map((expedition) => {
              const site = sites.data?.find((item) => item.id === expedition.site_id);
              const resolved = expedition.resolution_status === "resolved";
              const traversalBlocked = expedition.traversal_status === "blocked";
              const outcome = expedition.outcome;
              const summary = readString(outcome, "summary");
              const returningPeople = expedition.member_agent_ids
                .map((agentId) => agentsById.get(agentId)?.name)
                .filter((name): name is string => Boolean(name));
              const artifactNames = readRecords(outcome?.artifacts_acquired)
                .map((artifact) => readString(artifact, "name"))
                .filter((name): name is string => Boolean(name));
              const relationshipImpact = readRecord(outcome?.relationship_impact);
              const relationshipPairs = readRecords(relationshipImpact?.pairs);
              const recoveryInvestigation = readRecord(outcome?.recovery_investigation);
              const recoveryAgentId = readString(recoveryInvestigation, "agent_id");
              const recoveryAgentName = recoveryAgentId ? agentsById.get(recoveryAgentId)?.name : undefined;
              const routeSnapshot = expedition.route_snapshot;
              const routeResult = expedition.traversal_result;
              const routeParticipants = routeSnapshot?.participants ?? [];
              const routeBaseSeconds = routeSnapshot?.base_duration_seconds ?? null;
              const routeScheduledSeconds = routeResult?.scheduled_duration_seconds ??
                routeSnapshot?.scheduled_duration_seconds ?? null;
              const routeSavedSeconds = routeResult?.saved_duration_seconds ??
                routeSnapshot?.saved_duration_seconds ?? null;
              return (
                <li key={expedition.id} className="py-4">
                  <div className="flex items-start gap-3">
                    {resolved ? <CheckCircle2 className="mt-0.5 h-4 w-4 text-[var(--jade)]" aria-hidden="true" /> : <AlertCircle className="mt-0.5 h-4 w-4 text-[var(--gold)]" aria-hidden="true" />}
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium capitalize text-[var(--text-primary)]">
                        {site?.site_kind.replaceAll("_", " ") ?? "Historical site"} · {resolved
                          ? (expedition.outcome?.success ? "Success" : "Setback")
                          : expedition.traversal_status === "withdrawn" ? "Passage withdrawn"
                          : expedition.traversal_status === "awaiting_response" ? "Passage awaiting response"
                          : traversalBlocked ? "Route blocked before expedition resolution" : "Pending resolution"}
                      </p>
                      {!resolved && expedition.resolution_blockers.length > 0 && <p className="mt-1 text-sm text-[var(--cinnabar)]">{expedition.resolution_blockers.map((item) => blockerCopy[item] ?? "The expedition is waiting for a required condition.").join(" ")}</p>}
                      {isOnline && sect && routeResult?.survival_exposure && (
                        <SafeRetreatResponse sectId={sect.id} submissionId={expedition.id}
                          exposure={routeResult.survival_exposure} agents={agents.data ?? []} />
                      )}
                      {expedition.route_id && (
                        <div className="mt-2 border-l border-[var(--border-subtle)] pl-3 text-xs text-[var(--text-secondary)]">
                          {expedition.traversal_status === "completed" && routeResult?.status === "completed" ? (
                            <>
                              <p>Recorded route traversal completed. Actual traversers: {describeAgentIds(routeResult.actual_traverser_ids, agentsById)}.</p>
                              <p>
                                First-time on this route: {describeAgentIds(routeResult.novel_traverser_ids, agentsById)}.
                                Previously familiar: {describeAgentIds(routeResult.known_traverser_ids, agentsById)}.
                              </p>
                              {routeResult.exploration_growth.length > 0 ? (
                                <ul>
                                  {routeResult.exploration_growth.map((growth) => {
                                    const agentId = growth.agent_id;
                                    return (
                                      <li key={agentId}>
                                        {agentsById.get(agentId)?.name ?? "Unavailable member"}
                                        {" "}gained {growth.gained_value} Exploration
                                        {" "}({growth.previous_value} to {growth.new_value}).
                                      </li>
                                    );
                                  })}
                                </ul>
                              ) : (
                                <p>No positive Exploration increase was recorded for this traversal.</p>
                              )}
                              {routeResult.detection?.status === "detected" && (
                                <p>
                                  {agentsById.get(routeResult.detection.detector_agent_id)?.name ?? "Selected investigator"}
                                  {" "}detected the authored {routeResult.detection.detection_kind}
                                  {" "}with pre-award Perception {routeResult.detection.perception_state === "recorded"
                                    ? routeResult.detection.perception_snapshot
                                    : "0 (baseline; not recorded)"}
                                  {" "}against threshold {routeResult.detection.detection_threshold}.
                                  {routeResult.detection.perception_growth
                                    ? ` Perception increased from ${routeResult.detection.perception_growth.previous_value} to ${routeResult.detection.perception_growth.new_value}.`
                                    : " No Perception increase was recorded."}
                                </p>
                              )}
                              {routeResult.detection?.status === "missed" && (
                                <p>
                                  {agentsById.get(routeResult.detection.detector_agent_id)?.name ?? "Selected investigator"}
                                  {" "}did not detect a route fact. Pre-award Perception was
                                  {" "}{routeResult.detection.perception_state === "recorded"
                                    ? `${routeResult.detection.perception_snapshot} (recorded)`
                                    : "0 (baseline; not recorded)"}.
                                </p>
                              )}
                              {routeResult.detection?.status === "known" && (
                                <p>
                                  {agentsById.get(routeResult.detection.detector_agent_id)?.name ?? "Selected investigator"}
                                  {" "}followed a route with a previously detected authored {routeResult.detection.detection_kind}.
                                </p>
                              )}
                              {routeResult.detection && routeResult.detection.status !== "missed" && (
                                routeResult.detection.detection_fact ? (
                                  <div className="mt-1">
                                    <p>
                                      {routeResult.detection.detection_fact.fact_type === "site_origin_record"
                                        ? `Confirmed site-origin record: ${routeResult.detection.detection_fact.origin_family}`
                                        : "Confirmed active passage hazard"}
                                      {" "}for subject {routeResult.detection.detection_fact.subject_id}.
                                    </p>
                                    <ul>
                                      {Object.entries(routeResult.detection.detection_fact.source_facts).map(([key, value]) => (
                                        <li key={key}>{key.replaceAll("_", " ")}: {String(value)}</li>
                                      ))}
                                    </ul>
                                    <EventSourceLink eventId={routeResult.detection.detection_fact.source_event_id}>
                                      View canonical detection source
                                    </EventSourceLink>
                                  </div>
                                ) : (
                                  <p>Legacy marker only; no structured clue content was recorded.</p>
                                )
                              )}
                              {!routeResult.detection && !expedition.detector_agent_id && (
                                <p>No route detection attempt was selected for this traversal.</p>
                              )}
                              {expedition.traversal_completed_at && (
                                <p>Worker recorded completion at {new Date(expedition.traversal_completed_at).toLocaleString()}.</p>
                              )}
                              {expedition.traversal_event_id && <EventSourceLink eventId={expedition.traversal_event_id}>View traversal event</EventSourceLink>}
                            </>
                          ) : expedition.traversal_status === "awaiting_response" || expedition.traversal_status === "withdrawn" ? (
                            <>
                              <p>Passage {expedition.traversal_status === "withdrawn" ? "withdrawn permanently" : "paused for a hazard response"}; no route completion or expedition progression.</p>
                              {routeResult?.detection && routeResult.detection.status !== "missed" && (
                                <p>
                                  {agentsById.get(routeResult.detection.detector_agent_id)?.name ?? "Recorded detector"}
                                  {routeResult.detection.status === "detected" ? " detected the active passage hazard" : " followed a previously known passage hazard"}.
                                  {" "}Pre-award Perception: {routeResult.detection.perception_snapshot} ({routeResult.detection.perception_state}).
                                  {routeResult.detection.status === "detected" && routeResult.detection.perception_growth
                                    ? ` Perception increased from ${routeResult.detection.perception_growth.previous_value} to ${routeResult.detection.perception_growth.new_value}.`
                                    : " No new Perception increase was recorded."}
                                  {" "}Detection is separate from the chosen retreat response.
                                </p>
                              )}
                            </>
                          ) : expedition.traversal_status === "blocked" || expedition.traversal_status === "failed" ? (
                            <p className="text-[var(--cinnabar)]">
                              Route traversal {expedition.traversal_status === "failed" ? "failed" : "was blocked"}: {(expedition.traversal_blockers ?? []).length > 0
                                ? (expedition.traversal_blockers ?? []).map((item) => blockerCopy[item] ?? "A required condition was not met.").join(" ")
                                : expedition.traversal_status === "failed"
                                  ? "No failure details were returned."
                                  : "No blocker details were returned."}
                            </p>
                          ) : expedition.traversal_status === "completed" ? (
                            <p className="text-[var(--cinnabar)]">Traversal is marked completed, but its canonical result is unavailable or inconsistent.</p>
                          ) : (expedition.traversal_blockers ?? []).includes("route_traversal_worker_dead_lettered") ? (
                            <p className="text-[var(--cinnabar)]">Route traversal needs operational review.</p>
                          ) : (expedition.traversal_blockers ?? []).includes("route_traversal_worker_retry") ? (
                            <p>{blockerCopy.route_traversal_worker_retry}</p>
                          ) : (
                            <p>
                              Route traversal pending
                              {expedition.traversal_expected_return_at
                                ? `; expected return ${new Date(expedition.traversal_expected_return_at).toLocaleString()}.`
                                : ". The worker has not recorded an outcome yet."}
                            </p>
                          )}
                          {routeBaseSeconds !== null && routeScheduledSeconds !== null && routeSavedSeconds !== null && (
                            <p>
                              Submitted eligibility snapshot: {formatDurationSeconds(routeScheduledSeconds)}
                              {" "}versus {formatDurationSeconds(routeBaseSeconds)} base; {formatDurationSeconds(routeSavedSeconds)} saved.
                              {" "}This is not a wall-clock completion guarantee.
                            </p>
                          )}
                          {routeParticipants.length > 0 && (
                            <ul className="space-y-1">
                              <li>Submitted participant inputs:</li>
                              {routeParticipants.map((participant) => {
                                const agentId = participant.agent_id;
                                const explorationLabel = participant.exploration_state === "recorded"
                                  ? `${participant.exploration_snapshot ?? "unknown"} (recorded)`
                                  : "not recorded (baseline)";
                                return (
                                  <li key={agentId}>
                                    {agentsById.get(agentId)?.name ?? "Unavailable member"}:
                                    {" "}pre-award Exploration {explorationLabel}
                                    {`; individual eligibility ${formatDurationSeconds(participant.effective_duration_seconds)}`}
                                    {`; ${participant.familiar_before ? "already familiar" : "not previously familiar"}`}
                                  </li>
                                );
                              })}
                            </ul>
                          )}
                        </div>
                      )}
                      {resolved && (
                        <div className="mt-2 space-y-2 text-sm text-[var(--text-secondary)]" data-testid={`expedition-return-${expedition.id}`}>
                          <p>
                            <span className="font-medium text-[var(--text-primary)]">Returned:</span>{" "}
                            {returningPeople.length > 0
                              ? expedition.member_agent_ids.map((agentId, index) => {
                                  const name = agentsById.get(agentId)?.name;
                                  return name ? (
                                    <span key={agentId}>
                                      {index > 0 ? ", " : ""}
                                      <Link href={`/agents/${agentId}`} className="font-medium text-[var(--text-primary)] hover:underline">{name}</Link>
                                    </span>
                                  ) : null;
                                })
                              : `${expedition.member_agent_ids.length} recorded members; names unavailable`}
                          </p>
                          {summary && <p>{summary}</p>}
                          {artifactNames.length > 0 && (
                            <p><span className="font-medium text-[var(--text-primary)]">Recovered:</span> {artifactNames.join(", ")}</p>
                          )}
                          {recoveryAgentName && (
                            <p><span className="font-medium text-[var(--text-primary)]">Evidence investigator:</span> {recoveryAgentName}</p>
                          )}
                          {expedition.outcome?.success === true && artifactNames.length === 0 && (
                            <p>No artifact was recorded from this successful expedition.</p>
                          )}
                          {relationshipPairs.length > 0 ? (
                            <ul className="space-y-2 border-l border-[var(--border-subtle)] pl-3">
                              {relationshipPairs.map((pair) => {
                                const sourceId = readString(pair, "source_agent_id");
                                const targetId = readString(pair, "target_agent_id");
                                const sourceName = sourceId ? agentsById.get(sourceId)?.name : undefined;
                                const targetName = targetId ? agentsById.get(targetId)?.name : undefined;
                                const eventId = readString(pair, "event_id");
                                const sourceTypeBefore = readString(pair, "source_type_before");
                                const sourceTypeAfter = readString(pair, "source_type_after");
                                const targetTypeBefore = readString(pair, "target_type_before");
                                const targetTypeAfter = readString(pair, "target_type_after");
                                const sourceDelta = readNumber(pair, "source_delta");
                                const targetDelta = readNumber(pair, "target_delta");
                                return (
                                  <li key={eventId ?? `${sourceId}:${targetId}`}>
                                    <p>
                                      Recorded relationship interaction: {sourceName && sourceId
                                        ? <Link href={`/agents/${sourceId}`} className="font-medium text-[var(--text-primary)] hover:underline">{sourceName}</Link>
                                        : "one returning member"} and {targetName && targetId
                                          ? <Link href={`/agents/${targetId}`} className="font-medium text-[var(--text-primary)] hover:underline">{targetName}</Link>
                                          : "another returning member"}.
                                      {sourceTypeBefore && sourceTypeAfter && sourceTypeBefore !== sourceTypeAfter
                                        ? ` ${sourceName ?? "Their"}: ${sourceTypeBefore} to ${sourceTypeAfter}.`
                                        : ""}
                                      {targetTypeBefore && targetTypeAfter && targetTypeBefore !== targetTypeAfter
                                        ? ` ${targetName ?? "Their companion"}: ${targetTypeBefore} to ${targetTypeAfter}.`
                                        : ""}
                                    </p>
                                    {(sourceDelta !== null || targetDelta !== null) && (
                                      <ul className="mt-1 space-y-1 text-xs">
                                        {sourceDelta !== null && <li>{describeRelationshipChange(sourceName, sourceDelta, sourceTypeBefore, sourceTypeAfter)}</li>}
                                        {targetDelta !== null && <li>{describeRelationshipChange(targetName, targetDelta, targetTypeBefore, targetTypeAfter)}</li>}
                                      </ul>
                                    )}
                                    {eventId && <EventSourceLink eventId={eventId}>View relationship record</EventSourceLink>}
                                  </li>
                                );
                              })}
                            </ul>
                          ) : (
                            <p>No relationship change was recorded for this result.</p>
                          )}
                        </div>
                      )}
                      {resolved && expedition.resolution_event_id && <div className="mt-2"><EventSourceLink eventId={expedition.resolution_event_id}>View expedition consequence</EventSourceLink></div>}
                      <p className="mt-1 font-mono text-xs text-[var(--text-secondary)]">{new Date(expedition.submitted_at).toLocaleString()}</p>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      </div>
    </AppShell>
  );
}

function readRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? value as Record<string, unknown>
    : null;
}

function readRecords(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.map(readRecord).filter((item): item is Record<string, unknown> => item !== null)
    : [];
}

function readStrings(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}

function describeAgentIds(
  agentIds: string[],
  agentsById: ReadonlyMap<string, { name: string }>,
): string {
  return agentIds.length > 0
    ? agentIds.map((agentId) => agentsById.get(agentId)?.name ?? "Unavailable member").join(", ")
    : "none recorded";
}

function formatDurationSeconds(seconds: number): string {
  if (!Number.isSafeInteger(seconds) || seconds < 0) return "unknown duration";
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;
  if (minutes === 0) return `${remainder} seconds`;
  return remainder === 0 ? `${minutes} minutes` : `${minutes} minutes ${remainder} seconds`;
}

function readString(record: Record<string, unknown> | null | undefined, key: string): string | null {
  const value = record?.[key];
  return typeof value === "string" && value.trim() ? value : null;
}

function readNumber(record: Record<string, unknown>, key: string): number | null {
  const value = record[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function describeRelationshipChange(
  name: string | undefined,
  delta: number,
  typeBefore: string | null,
  typeAfter: string | null,
): string {
  const scoreChange = delta > 0
    ? `rose by ${delta}`
    : delta < 0
      ? `fell by ${Math.abs(delta)}`
      : "did not change";
  const typeChange = typeBefore && typeAfter
    ? typeBefore === typeAfter
      ? `; type remained ${typeAfter}`
      : `; type changed from ${typeBefore} to ${typeAfter}`
    : "";
  return `${name ?? "Member"}'s recorded relationship score ${scoreChange}${typeChange}.`;
}

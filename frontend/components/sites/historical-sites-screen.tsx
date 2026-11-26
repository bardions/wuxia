"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, Compass, LoaderCircle, MapPin, Send } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import {
  useAgents,
  useHistoricalExpeditions,
  useHistoricalSites,
  usePlayer,
  useSubmitHistoricalExpedition,
} from "@/lib/hooks";
import { recordHistoricalExpeditionResultViewed } from "@/lib/api";
import { EventSourceLink } from "@/components/events/consequence-timeline";
import { useOnlineStatus } from "@/lib/use-online-status";

const blockerCopy: Record<string, string> = {
  site_resolution_profile_missing: "This site has no expedition profile yet.",
  site_not_expedition_ready: "The site is not in an expedition-ready state.",
  private_site_ownership_changed: "Your sect no longer owns this private site.",
  unsupported_site_resolution_profile: "The site's expedition profile is not supported.",
  roster_agent_not_found: "A selected disciple is no longer available.",
  expedition_leader_not_in_roster: "Choose a leader who is included in the roster.",
};

export function HistoricalSitesScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const agents = useAgents(sect?.id);
  const sites = useHistoricalSites(sect?.id);
  const expeditions = useHistoricalExpeditions(sect?.id);
  const submit = useSubmitHistoricalExpedition(sect?.id);
  const isOnline = useOnlineStatus();
  const [siteId, setSiteId] = useState("");
  const [leaderId, setLeaderId] = useState("");
  const [memberIds, setMemberIds] = useState<string[]>([]);
  const [strategy, setStrategy] = useState<"grouped" | "split">("grouped");
  const viewedSubmissionIds = useRef(new Set<string>());

  const selectedSite = sites.data?.find((site) => site.id === siteId) ?? sites.data?.[0];
  const sortedExpeditions = useMemo(
    () => [...(expeditions.data ?? [])].sort((a, b) => b.submitted_at.localeCompare(a.submitted_at)),
    [expeditions.data],
  );
  const agentsById = useMemo(
    () => new Map((agents.data ?? []).map((agent) => [agent.id, agent])),
    [agents.data],
  );

  useEffect(() => {
    if (!sect) return;
    for (const expedition of sortedExpeditions) {
      if (expedition.resolution_status !== "resolved" || viewedSubmissionIds.current.has(expedition.id)) continue;
      viewedSubmissionIds.current.add(expedition.id);
      void recordHistoricalExpeditionResultViewed(sect.id, expedition.id).catch(() => {
        viewedSubmissionIds.current.delete(expedition.id);
      });
    }
  }, [sect, sortedExpeditions]);
  const chosenLeader = leaderId || agents.data?.[0]?.id || "";
  const roster = chosenLeader && !memberIds.includes(chosenLeader) ? [...memberIds, chosenLeader] : memberIds;
  const canSubmit = Boolean(
    selectedSite &&
      selectedSite.has_resolution_profile &&
      ["declining", "ruined"].includes(selectedSite.lifecycle_state) &&
      chosenLeader &&
      roster.length > 0 &&
      isOnline &&
      !submit.isPending,
  );

  const toggleMember = (agentId: string) => {
    setMemberIds((current) =>
      current.includes(agentId) ? current.filter((id) => id !== agentId) : [...current, agentId],
    );
  };

  const sendExpedition = () => {
    if (!selectedSite || !chosenLeader) return;
    const selectedRoster = Array.from(new Set([...memberIds, chosenLeader]));
    submit.mutate({
      siteId: selectedSite.id,
      leaderAgentId: chosenLeader,
      memberAgentIds: selectedRoster,
      strategy,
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
              <div className="mt-5 space-y-4">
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
          {sect && !expeditions.data && expeditions.isPending && <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading expedition records…" : "Expedition records are not cached for offline use."} />}
          {expeditions.isError && <AsyncStateNotice kind={expeditions.data ? "stale" : isOnline ? "error" : "offline"} message={expeditions.data ? "Expedition-record refresh failed; cached results are unchanged." : isOnline ? "Expedition records could not be loaded." : "Expedition records are not cached for offline use."} onRetry={isOnline ? () => void expeditions.refetch() : undefined} retryLabel="Retry expedition records" />}
          {sect && !expeditions.data && !expeditions.isPending && !expeditions.isError && !isOnline && <AsyncStateNotice kind="offline" message="Expedition records are not cached for offline use." />}
          {expeditions.data?.length === 0 && !expeditions.isError && <p className="mt-3 text-sm text-[var(--text-secondary)]">No expedition submissions yet.</p>}
          <ul className="mt-3 divide-y divide-[var(--border-subtle)]">
            {sortedExpeditions.map((expedition) => {
              const site = sites.data?.find((item) => item.id === expedition.site_id);
              const resolved = expedition.resolution_status === "resolved";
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
              return (
                <li key={expedition.id} className="py-4">
                  <div className="flex items-start gap-3">
                    {resolved ? <CheckCircle2 className="mt-0.5 h-4 w-4 text-[var(--jade)]" aria-hidden="true" /> : <AlertCircle className="mt-0.5 h-4 w-4 text-[var(--gold)]" aria-hidden="true" />}
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium capitalize text-[var(--text-primary)]">{site?.site_kind.replaceAll("_", " ") ?? "Historical site"} · {resolved ? (expedition.outcome?.success ? "Success" : "Setback") : "Pending resolution"}</p>
                      {!resolved && expedition.resolution_blockers.length > 0 && <p className="mt-1 text-sm text-[var(--cinnabar)]">{expedition.resolution_blockers.map((item) => blockerCopy[item] ?? "The expedition is waiting for a required condition.").join(" ")}</p>}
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

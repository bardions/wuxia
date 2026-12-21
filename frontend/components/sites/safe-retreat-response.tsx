"use client";

import { useRef, useState } from "react";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { EventSourceLink } from "@/components/events/consequence-timeline";
import { useSafeRetreat } from "@/lib/hooks";
import type { SurvivalExposure } from "@/lib/types";

export function SafeRetreatResponse({ sectId, submissionId, exposure, agents }: {
  sectId: string; submissionId: string; exposure: SurvivalExposure;
  agents: { id: string; name: string }[];
}) {
  const [responder, setResponder] = useState("");
  const keys = useRef(new Map<string, string>());
  const mutation = useSafeRetreat(sectId, submissionId, exposure.id);
  const result = exposure.response ?? mutation.data;
  const eligible = agents.filter((agent) => exposure.roster.includes(agent.id));
  return (
    <div className="mt-3 space-y-2 border-l border-[var(--border-subtle)] pl-3 text-sm text-[var(--text-secondary)]">
      <p className="font-medium text-[var(--text-primary)]">
        {result?.outcome === "success"
          ? "Passage withdrawn"
          : result?.outcome === "failure"
            ? "Passage unresolved"
            : "Passage awaiting response"}
      </p>
      <p>Structured unstable passage. Independent retreat difficulty: {exposure.retreat_difficulty}.
        Preparation: 0 (no recorded preparation producer). No passage completion or Exploration growth.</p>
      <EventSourceLink eventId={exposure.hazard_source_event_id}>View canonical hazard source</EventSourceLink>
      {result ? (
        <>
          <p role="status">{agents.find((agent) => agent.id === result.responder_agent_id)?.name ?? "Recorded responder"}: safe retreat {result.outcome}.
            {result.outcome === "success" ? " The group withdrew; this expedition cannot progress." : " The passage remains unresolved. This response cannot be retried with another choice."}</p>
          <p>Pre-award Survival: {result.survival_snapshot} ({result.survival_state}).
            {result.survival_growth
              ? ` Survival increased from ${result.survival_growth.previous_value} to ${result.survival_growth.new_value} (+${result.survival_growth.gained_value}).`
              : " No Survival increase was earned."}</p>
          <EventSourceLink eventId={result.event_id}>View canonical retreat response</EventSourceLink>
        </>
      ) : (
        <>
          <label className="block">Safe retreat responder
            <select value={responder} disabled={mutation.isPending} onChange={(event) => setResponder(event.target.value)}
              className="mt-1 block min-h-11 w-full border border-[var(--border-subtle)] bg-[var(--surface)] px-3 py-2">
              <option value="">Choose an eligible roster member</option>
              {eligible.map((agent) => <option key={agent.id} value={agent.id}>{agent.name}</option>)}
            </select>
          </label>
          <button type="button" disabled={!responder || mutation.isPending}
            className="min-h-11 border border-[var(--border-subtle)] px-3 py-2 disabled:opacity-50"
            onClick={() => {
              if (!keys.current.has(responder)) keys.current.set(responder, crypto.randomUUID());
              mutation.mutate({ responderAgentId: responder, idempotencyKey: keys.current.get(responder)! });
            }}>{mutation.isPending ? "Recording safe retreat…" : "Attempt safe retreat"}</button>
          {mutation.isPending && <p role="status">Response pending. No outcome or growth is committed yet.</p>}
          {mutation.error && <AsyncStateNotice kind="error" message={mutation.error.message} />}
        </>
      )}
    </div>
  );
}

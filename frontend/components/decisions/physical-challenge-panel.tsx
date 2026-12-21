"use client";

import { useEffect, useRef, useState } from "react";
import { EventSourceLink } from "@/components/events/consequence-timeline";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { useCompletePhysicalChallenge, usePhysicalChallenges } from "@/lib/hooks";
import { useOnlineStatus } from "@/lib/use-online-status";
import { ApiClientError } from "@/lib/api-client";
import {
  clearPhysicalChallengeAttempt, readPhysicalChallengeAttempt, savePhysicalChallengeAttempt,
  type PhysicalChallengeAttempt,
} from "@/lib/physical-challenge-attempt";

export function PhysicalChallengePanel({ playerId, sectId, agents }: {
  playerId: string; sectId: string; agents: { id: string; name: string }[];
}) {
  const online = useOnlineStatus();
  const catalog = usePhysicalChallenges(playerId, sectId, online);
  const mutation = useCompletePhysicalChallenge(playerId, sectId);
  const [performer, setPerformer] = useState("");
  const [challenge, setChallenge] = useState("");
  const [storageError, setStorageError] = useState("");
  const attempt = useRef<PhysicalChallengeAttempt | null>(null);
  useEffect(() => {
    try {
      attempt.current = readPhysicalChallengeAttempt(playerId, sectId);
      if (attempt.current) {
        setPerformer(attempt.current.performerAgentId);
        setChallenge(attempt.current.challengeId);
      }
    } catch (error) {
      console.error("Could not restore physical challenge retry state.", error);
      setStorageError("Challenge retry storage is unavailable. Reload before submitting a paid attempt.");
    }
  }, [playerId, sectId]);
  const featureEnabled = process.env.NEXT_PUBLIC_PHYSICAL_CHALLENGES_ENABLED === "true";
  const selected = catalog.data?.challenges.find((item) => item.id === challenge);
  const results = catalog.data?.recent_results ?? [];
  const result = mutation.data;
  if (!featureEnabled && !attempt.current && results.length === 0) return null;
  return <section className="mt-6 space-y-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
    <h2 className="font-serif text-lg">Physical training challenge</h2>
    {!online ? <AsyncStateNotice kind="offline" message="Physical training results are not cached offline. Reconnect to view or attempt a challenge." /> : <>
      {catalog.isPending && <p role="status">Loading physical challenges…</p>}
      {catalog.error && <AsyncStateNotice kind="error" message={catalog.error.message} />}
      {storageError && <AsyncStateNotice kind="error" message={storageError} />}
      {catalog.data && !catalog.data.enabled && <p>New physical challenges are unavailable. Recorded results remain below.</p>}
      {((featureEnabled && catalog.data?.enabled) || attempt.current) && <>
        {attempt.current && !result && !mutation.isPending && <p role="status">An earlier paid attempt needs a confirmed receipt. Retry uses the same identity, not a new charge.</p>}
        <label className="block">Physical challenge
          <select value={challenge} disabled={mutation.isPending || Boolean(attempt.current)}
            onChange={(event) => setChallenge(event.target.value)} className="mt-1 min-h-11 w-full bg-[var(--surface)]">
            <option value="">Choose a challenge</option>
            {catalog.data?.challenges.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            {attempt.current && !selected && <option value={challenge}>Recorded attempt: {challenge}</option>}
          </select>
        </label>
        <label className="block">Challenge performer
          <select value={performer} disabled={mutation.isPending || Boolean(attempt.current)}
            onChange={(event) => setPerformer(event.target.value)} className="mt-1 min-h-11 w-full bg-[var(--surface)]">
            <option value="">Choose an owned disciple</option>
            {agents.map((agent) => <option key={agent.id} value={agent.id}>{agent.name}</option>)}
          </select>
        </label>
        {selected && <p>Required force: {selected.required_force} simulation units. Base force: {selected.base_force}.
          Cost: {selected.momentum_cost} Momentum, including failed attempts. Strength contributes bounded force;
          a performer can earn +1 Strength from at most one successful challenge per simulation date, up to 100.
          Each challenge can be attempted once per simulation date. After a successful challenge, further attempts
          for that performer are blocked without charge. Failed attempts still cost Momentum. No skill XP or Endurance.</p>}
        {!result && <button type="button" disabled={Boolean(storageError) || !performer || (!selected && !attempt.current) || mutation.isPending}
          className="min-h-11 border border-[var(--border-subtle)] px-3 py-2 disabled:opacity-50"
          onClick={() => {
            try {
              attempt.current ??= { playerId, sectId, performerAgentId: performer, challengeId: challenge, idempotencyKey: crypto.randomUUID() };
              savePhysicalChallengeAttempt(attempt.current);
            } catch (error) {
              console.error("Could not persist physical challenge retry identity.", error);
              setStorageError("Challenge retry storage is unavailable. No attempt was submitted.");
              return;
            }
            mutation.mutate(attempt.current, { onSuccess: () => {
              try { clearPhysicalChallengeAttempt(); } catch (error) {
                console.error("Could not clear committed physical challenge retry state.", error);
                setStorageError("The challenge committed, but retry storage could not be cleared. Reload before starting another attempt.");
              }
            } });
          }}>{mutation.isPending ? "Recording challenge…" : mutation.error || attempt.current ? "Retry same challenge attempt" : "Attempt physical challenge"}</button>}
        {mutation.isPending && <p role="status">Challenge pending. No result or growth is committed yet.</p>}
        {mutation.error && <AsyncStateNotice kind="error" message={mutation.error.message} />}
        {(result || (mutation.error instanceof ApiClientError && mutation.error.status < 500)) && <button type="button" disabled={Boolean(storageError)} className="min-h-11 underline" onClick={() => {
          try { clearPhysicalChallengeAttempt(); } catch (error) {
            console.error("Could not clear physical challenge attempt.", error);
            setStorageError("Could not clear retry state. Reload before starting another attempt.");
            return;
          }
          attempt.current = null; mutation.reset();
        }}>Start another paid attempt</button>}
      </>}
      {(result ? [result, ...results.filter((item) => item.id !== result.id)] : results).map((item) => {
        const growthMessage = item.growth
          ? `Strength increased from ${item.growth.previous_value} to ${item.growth.new_value} (+${item.growth.gained_value}).`
          : item.growth_status === "daily_limit_reached"
            ? "No Strength growth: this performer already earned an increase for this simulation date."
            : item.growth_status === "attribute_cap"
              ? "No Strength growth: Strength is already at its cap."
              : item.outcome === "failure"
                ? "No Strength growth: this challenge failed."
                : "No Strength growth recorded.";
        return <article key={item.id} className="border-t border-[var(--border-subtle)] pt-3">
          <p role="status">{agents.find((agent) => agent.id === item.performer_agent_id)?.name ?? "Recorded performer"}: {item.challenge_name} — {item.outcome}.</p>
          <p>Achieved force {item.achieved_force}; required {item.required_force}. Strength {item.strength_snapshot} ({item.strength_state})
            added {item.strength_effect} force. Spent {item.momentum_cost} Momentum.</p>
          {item.simulation_date && <p>Recorded simulation date: {item.simulation_date}.</p>}
          <p>{growthMessage}</p>
          <EventSourceLink eventId={item.event_id}>View canonical physical challenge</EventSourceLink>
        </article>;
      })}
      {catalog.data?.history_truncated && <p>Showing the latest ten results.</p>}
    </>}
  </section>;
}

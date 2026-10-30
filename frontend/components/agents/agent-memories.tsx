"use client";

import React, { useState } from "react";
import { Sparkles } from "lucide-react";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { useAgentMemories } from "@/lib/hooks";
import { useOnlineStatus } from "@/lib/use-online-status";
import { EventSourceLink } from "@/components/events/consequence-timeline";

export function AgentMemories({ agentId, limit = 5 }: { agentId: string; limit?: number }) {
  const pageSize = 50;
  const [expanded, setExpanded] = useState(false);
  const [offset, setOffset] = useState(0);
  const query = useAgentMemories(agentId, offset, pageSize);
  const isOnline = useOnlineStatus();
  const memories = expanded ? query.data || [] : (query.data || []).slice(0, limit);

  return (
    <section aria-labelledby="agent-memories-heading" className="space-y-3">
      <h2 id="agent-memories-heading" className="flex items-center gap-2 font-serif text-lg font-bold text-[var(--text-primary)]">
        <Sparkles className="h-4 w-4 text-[var(--gold)]" /> Remembered
      </h2>
      {query.isPending && !query.data && <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Recalling memories…" : "Memories are not available offline."} />}
      {query.isError && <AsyncStateNotice kind={query.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={query.data !== undefined ? "Memory refresh failed; cached results are unchanged." : isOnline ? "Memories could not be read. No conclusion can be drawn from this failure." : "Memories are not available offline."} onRetry={isOnline ? () => void query.refetch() : undefined} />}
      {query.data !== undefined && memories.length === 0 ? (
        <p className="text-xs italic leading-5 text-[var(--text-secondary)]">{offset ? "No older memories are available on this page." : "Nothing has settled into memory yet."}</p>
      ) : query.data !== undefined ? (
        <ul className="space-y-2">
          {memories.map((memory) => (
            <li
              key={memory.id}
              data-testid="agent-memory"
              className="border-l-2 border-[var(--gold)] pl-3 font-serif text-sm leading-6 text-[var(--text-primary)]"
            >
              <p>{memory.summary}</p>
              <p className="text-xs text-[var(--text-muted)]">{memory.memory_type.replaceAll("_", " ")} · {new Date(memory.created_at).toLocaleDateString("en-US", { timeZone: "UTC" })}</p>
              <EventSourceLink eventId={memory.source_event_id || memory.event_id} />
            </li>
          ))}
        </ul>
      ) : null}
      {(query.data?.length || 0) > limit && <button type="button" onClick={() => setExpanded(!expanded)} className="min-h-11 text-xs font-semibold text-[var(--jade)]">{expanded ? "Show fewer" : "Show more memories"}</button>}
      {offset > 0 && <button type="button" onClick={() => { setOffset(Math.max(0, offset - pageSize)); setExpanded(false); }} className="min-h-11 text-xs font-semibold text-[var(--jade)]">Newer memories</button>}
      {query.data?.length === pageSize && <button type="button" onClick={() => { setOffset(offset + pageSize); setExpanded(false); }} className="min-h-11 text-xs font-semibold text-[var(--jade)]">Older memories</button>}
    </section>
  );
}

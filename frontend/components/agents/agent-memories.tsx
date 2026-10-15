"use client";

import React from "react";
import { Sparkles } from "lucide-react";
import { useAgentMemories } from "@/lib/hooks";

export function AgentMemories({ agentId, limit = 5 }: { agentId: string; limit?: number }) {
  const query = useAgentMemories(agentId);
  const memories = (query.data || []).slice(0, limit);

  return (
    <section aria-labelledby="agent-memories-heading" className="space-y-3">
      <h2 id="agent-memories-heading" className="flex items-center gap-2 font-serif text-lg font-bold text-[var(--text-primary)]">
        <Sparkles className="h-4 w-4 text-[var(--gold)]" /> Remembered
      </h2>
      {query.isPending ? (
        <p role="status" className="text-xs text-[var(--text-secondary)]">Recalling…</p>
      ) : query.isError ? (
        <p role="alert" className="text-xs text-[var(--text-secondary)]">
          Memories could not be read. No conclusion can be drawn from this failure.
        </p>
      ) : memories.length === 0 ? (
        <p className="text-xs italic leading-5 text-[var(--text-secondary)]">Nothing has settled into memory yet.</p>
      ) : (
        <ul className="space-y-2">
          {memories.map((memory) => (
            <li
              key={memory.id}
              data-testid="agent-memory"
              className="border-l-2 border-[var(--gold)] pl-3 font-serif text-sm leading-6 text-[var(--text-primary)]"
            >
              {memory.summary}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

"use client";

import React from "react";
import Link from "next/link";
import { ChevronRight, Sparkles, Users } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAgents, usePlayer } from "@/lib/hooks";

export default function AgentsPage() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const agents = useAgents(sect?.id);

  return (
    <AppShell
      headerTitle="Disciples & Elders"
      headerSubtitle="Those Who Carry the Sect"
    >
      <div className="mb-8 flex items-start gap-4">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
          <Users className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Those who remain</p>
          <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">People of the Sect</h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            The sect is carried by people: their loyalties, memories, ambitions, and unfinished conversations.
          </p>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {agents.data && agents.data.length > 0 ? (
          agents.data.map((agent) => (
            <Link
              className="group flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-all hover:border-[var(--jade)] hover:bg-[var(--surface-raised)] active:scale-[0.99]"
              href={`/agents/${agent.id}`}
              key={agent.id}
            >
              <div>
                <div className="flex items-center gap-3">
                  <div className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-[var(--surface-selected)] font-serif text-lg font-semibold text-[var(--jade)] border border-[rgba(118,170,152,0.2)]">
                    {agent.name.slice(0, 1)}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-serif text-lg font-semibold text-[var(--text-primary)] group-hover:text-[var(--jade)] transition-colors">
                      {agent.name}
                    </p>
                    <p className="text-xs text-[var(--text-muted)]">{agent.cultivation_stage}</p>
                  </div>
                  <ChevronRight className="h-4 w-4 text-[var(--text-muted)] transition-transform group-hover:translate-x-1 group-hover:text-[var(--jade)]" />
                </div>
              </div>

              <div className="mt-5 flex flex-wrap gap-2 text-xs text-[var(--text-secondary)] border-t border-[var(--border-subtle)] pt-3">
                <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px]">
                  Loyalty {Math.round(agent.loyalty * 100)}%
                </span>
                <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px]">
                  {agent.traits?.length || 0} traits
                </span>
                <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-1 text-[11px]">
                  {agent.goals?.length || 0} goals
                </span>
              </div>
            </Link>
          ))
        ) : (
          <div className="col-span-2 rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-xs text-[var(--text-muted)]">
            No disciples found in this sect record.
          </div>
        )}
      </div>
    </AppShell>
  );
}

"use client";

import { useQuery } from "@tanstack/react-query";
import { ChevronRight, Users } from "lucide-react";
import { getAgents, getPlayer } from "@/lib/api";

export default function AgentsPage() {
	const player = useQuery({ queryKey: ["player"], queryFn: getPlayer });
	const sect = player.data?.sects[0];
	const agents = useQuery({ queryKey: ["agents", sect?.id], queryFn: () => getAgents(sect?.id), enabled: Boolean(sect) });
	return <main className="min-h-screen bg-[var(--background)] px-5 py-8 text-[var(--text-primary)] lg:ml-60 lg:px-12 lg:py-12"><div className="mx-auto max-w-4xl"><div className="mb-10 flex items-start gap-4"><div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] text-[var(--gold)]"><Users className="h-5 w-5" /></div><div><p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Those who remain</p><h1 className="mt-2 font-serif text-3xl">People</h1><p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">The sect is carried by people: their loyalties, memories, ambitions, and unfinished conversations.</p></div></div><div className="grid gap-3 sm:grid-cols-2">{agents.data?.map((agent) => <a className="group rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-colors hover:border-[var(--jade)]" href={`/agents/${agent.id}`} key={agent.id}><div className="flex items-center gap-3"><div className="grid h-10 w-10 place-items-center rounded-full bg-[var(--surface-selected)] font-serif text-lg text-[var(--jade)]">{agent.name.slice(0, 1)}</div><div className="min-w-0"><p className="truncate font-serif text-lg text-[var(--text-primary)]">{agent.name}</p><p className="text-xs text-[var(--text-muted)]">{agent.cultivation_stage}</p></div><ChevronRight className="ml-auto h-4 w-4 text-[var(--text-muted)] transition-transform group-hover:translate-x-1 group-hover:text-[var(--jade)]" /></div><div className="mt-5 flex gap-2 text-xs text-[var(--text-secondary)]"><span className="rounded-full border border-[var(--border-strong)] px-2.5 py-1">Loyalty {Math.round(agent.loyalty * 100)}%</span><span className="rounded-full border border-[var(--border-strong)] px-2.5 py-1">{agent.traits?.length || 0} traits</span></div></a>)}</div></div></main>;
}

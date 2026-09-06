"use client";

import { useQuery } from "@tanstack/react-query";
import { Bell, BookOpen, ChevronRight, CircleHelp, Compass, History, Menu, Mountain, ScrollText, Sparkles, Users, WifiOff } from "lucide-react";
import { getAgents, getChronicles, getEvents, getNotifications, getPlayer } from "@/lib/api";
import { DashboardScreen } from "@/components/dashboard/dashboard-screen";

const formatDate = (value: string, options: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat("en-US", options).format(new Date(value));
const titleCase = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function IconButton({ label, children }: { label: string; children: React.ReactNode }) {
  return <button aria-label={label} title={label} className="grid h-10 w-10 place-items-center rounded-full text-[var(--text-secondary)] transition-colors hover:bg-[var(--surface-selected)] hover:text-[var(--text-primary)]">{children}</button>;
}

function NavItem({ active, label, icon }: { active?: boolean; label: string; icon: React.ReactNode }) {
  return <a href="#" className={`flex min-h-11 items-center gap-3 border-l-2 px-3 text-sm transition-colors ${active ? "border-[var(--jade)] bg-[var(--surface-selected)] text-[var(--text-primary)]" : "border-transparent text-[var(--text-secondary)] hover:bg-[var(--surface)] hover:text-[var(--text-primary)]"}`}>{icon}<span>{label}</span></a>;
}

function Momentum({ current, cap }: { current: number; cap: number }) {
  const percentage = cap > 0 ? Math.round((current / cap) * 100) : 0;
  return <section className="border-b border-[var(--border-subtle)] px-5 py-5">
    <div className="mb-3 flex items-end justify-between"><div><p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">Momentum</p><p className="mt-1 font-mono text-2xl tabular-nums text-[var(--text-primary)]">{percentage}<span className="text-sm text-[var(--text-muted)]">%</span></p></div><span className="rounded-full border border-[rgba(118,170,152,0.35)] px-2 py-1 text-xs text-[var(--jade)]">Flourishing</span></div>
    <div className="meter-track" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={percentage} aria-label={`Sect Momentum, ${percentage} percent`}><div className="meter-fill" style={{ width: `${percentage}%` }} /></div>
    <p className="mt-2 text-xs text-[var(--text-muted)]">+8 since yesterday</p>
  </section>;
}

function IdentitySignal({ headline, name }: { headline?: string; name?: string | null }) {
  return <section className="border-b border-[var(--border-subtle)] px-5 py-5"><div className="mb-3 flex items-center gap-2"><Sparkles className="h-4 w-4 text-[var(--gold)]" /><p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">Emerging tradition</p></div><p className="font-serif text-lg text-[var(--text-primary)]">{name || "A pattern is forming"}</p><p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{headline || "The sect's history has not yet gathered a clear direction."}</p><a href="#identity" className="mt-4 inline-flex items-center gap-1 text-xs text-[var(--jade)]">View identity history <ChevronRight className="h-3 w-3" /></a></section>;
}

function EventRow({ event, index }: { event: { id: string; event_type: string; severity: number; occurred_at: string }; index: number }) {
  const important = event.severity >= 0.7;
  return <article className="group flex gap-3 border-b border-[var(--border-subtle)] py-4 last:border-0"><div className={`mt-1 grid h-8 w-8 shrink-0 place-items-center rounded-full border ${important ? "border-[rgba(210,170,98,0.45)] text-[var(--gold)]" : "border-[var(--border-strong)] text-[var(--text-muted)]"}`}>{important ? <Sparkles className="h-4 w-4" /> : <History className="h-4 w-4" />}</div><div className="min-w-0 flex-1"><div className="flex items-center justify-between gap-3"><p className="text-sm font-medium text-[var(--text-primary)]">{titleCase(event.event_type)}</p><time className="shrink-0 font-mono text-[11px] text-[var(--text-muted)]">{formatDate(event.occurred_at, { hour: "numeric", minute: "2-digit" })}</time></div><p className="mt-1 text-sm leading-6 text-[var(--text-secondary)]">{index === 0 ? "A question from the western archive has taken root in the training hall." : index === 1 ? "The morning forms held longer than they have all season." : "Two old companions have begun speaking with unusual care."}</p></div></article>;
}

export default function LegacyHomePage() {
  return <DashboardScreen />;

  const player = useQuery({ queryKey: ["player"], queryFn: getPlayer });
  const sect = player.data?.sects[0];
  const chronicles = useQuery({ queryKey: ["chronicles", sect?.id], queryFn: () => getChronicles(sect?.id), enabled: Boolean(sect) });
  const events = useQuery({ queryKey: ["events", sect?.id], queryFn: () => getEvents(sect?.id), enabled: Boolean(sect) });
  const agents = useQuery({ queryKey: ["agents", sect?.id], queryFn: () => getAgents(sect?.id), enabled: Boolean(sect) });
  const notifications = useQuery({ queryKey: ["notifications"], queryFn: getNotifications });
  const chronicle = chronicles.data?.[0];
  const isDemo = !process.env.NEXT_PUBLIC_API_URL;

  return <div className="min-h-screen bg-[var(--background)] pb-20 text-[var(--text-primary)] lg:pb-0">
    <aside className="fixed inset-y-0 left-0 z-20 hidden w-60 border-r border-[var(--border-subtle)] bg-[var(--surface)] lg:flex lg:flex-col">
      <div className="flex h-20 items-center gap-3 border-b border-[var(--border-subtle)] px-6"><div className="grid h-9 w-9 place-items-center rounded-full border border-[var(--gold)] text-[var(--gold)]"><Mountain className="h-4 w-4" /></div><div><p className="font-serif text-base">Wuxia Steps</p><p className="text-[10px] uppercase tracking-[0.18em] text-[var(--text-muted)]">Living sect</p></div></div>
      <nav className="space-y-1 p-4"><NavItem active label="Today" icon={<ScrollText className="h-4 w-4" />} /><NavItem label="Chronicles" icon={<BookOpen className="h-4 w-4" />} /><NavItem label="Sect" icon={<Mountain className="h-4 w-4" />} /><NavItem label="People" icon={<Users className="h-4 w-4" />} /><NavItem label="Story chains" icon={<Compass className="h-4 w-4" />} /></nav>
      <div className="mt-auto p-4"><NavItem label="Settings" icon={<Menu className="h-4 w-4" />} /></div>
    </aside>

    <header className="sticky top-0 z-10 flex h-16 items-center justify-between border-b border-[var(--border-subtle)] bg-[rgba(13,17,19,0.94)] px-5 backdrop-blur lg:ml-60 lg:px-10"><div className="flex items-center gap-3"><div className="grid h-8 w-8 place-items-center rounded-full border border-[var(--gold)] text-[var(--gold)] lg:hidden"><Mountain className="h-4 w-4" /></div><div><p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">Today</p><p className="font-serif text-lg">{sect?.name || "Your sect"}</p></div></div><div className="flex items-center gap-1"><div className="hidden items-center gap-2 pr-3 text-xs text-[var(--text-muted)] sm:flex"><span className="h-2 w-2 rounded-full bg-[var(--jade)]" /> {isDemo ? "Preview chronicle" : "Connected"}</div><IconButton label="Notifications"><Bell className="h-5 w-5" /></IconButton><IconButton label="Open menu"><Menu className="h-5 w-5 lg:hidden" /></IconButton></div></header>

    <main className="lg:ml-60"><div className="mx-auto grid max-w-7xl gap-8 px-5 py-8 sm:px-8 lg:grid-cols-[minmax(0,1fr)_300px] lg:px-12 lg:py-12">
      <div className="min-w-0"><div className="mb-8 reveal"><p className="mb-2 text-xs uppercase tracking-[0.2em] text-[var(--gold)]">Sixth day of the ninth month</p><h1 className="font-serif text-3xl leading-tight tracking-normal sm:text-4xl">The day leaves a trace.</h1><p className="mt-3 max-w-xl text-sm leading-6 text-[var(--text-secondary)]">A quiet account of the people, pressures, and discoveries shaping your sect.</p></div>
        <section className="reveal reveal-delay-1 rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-[0_18px_60px_rgba(0,0,0,0.18)] sm:p-8"><div className="mb-7 flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-5"><div><p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">Daily chronicle</p><h2 className="mt-1 font-serif text-2xl">A question worth carrying</h2></div><time className="font-mono text-xs text-[var(--text-muted)]">{chronicle ? formatDate(chronicle.generated_at, { month: "short", day: "numeric", year: "numeric" }) : "Awaiting record"}</time></div>{chronicle ? <p className="chronicle-copy">{chronicle.narrative}</p> : <div className="space-y-3"><div className="h-4 animate-pulse rounded bg-[var(--surface-selected)]" /><div className="h-4 animate-pulse rounded bg-[var(--surface-selected)]" /><div className="h-4 w-3/4 animate-pulse rounded bg-[var(--surface-selected)]" /></div>}<div className="mt-8 flex flex-wrap items-center gap-3 border-t border-[var(--border-subtle)] pt-5"><span className="inline-flex items-center gap-2 rounded-full border border-[rgba(210,170,98,0.35)] px-3 py-1.5 text-xs text-[var(--gold)]"><Sparkles className="h-3.5 w-3.5" /> {chronicle?.event ? titleCase(chronicle.event.event_type) : "Discovery"}</span><button className="ml-auto inline-flex items-center gap-1 text-xs text-[var(--jade)] hover:text-[var(--text-primary)]">Read source event <ChevronRight className="h-3 w-3" /></button></div></section>
        <section className="mt-10 reveal reveal-delay-2"><div className="mb-2 flex items-end justify-between"><div><p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">Recent turning points</p><h2 className="mt-1 font-serif text-xl">What moved beneath the surface</h2></div><span className="font-mono text-xs text-[var(--text-muted)]">{events.data?.length || 0} events</span></div><div className="mt-3">{events.data?.map((event, index) => <EventRow event={event} index={index} key={event.id} />)}</div></section>
      </div>
      <aside className="reveal reveal-delay-3 divide-y divide-[var(--border-subtle)] self-start rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)]"><Momentum current={sect?.momentum_current || 0} cap={sect?.momentum_cap || 100} /><IdentitySignal name={sect?.identity_summary?.identity_name} headline={sect?.identity_trend?.headline} /><section className="px-5 py-5"><div className="mb-3 flex items-center justify-between"><p className="text-xs uppercase tracking-[0.16em] text-[var(--text-muted)]">People present</p><span className="font-mono text-xs text-[var(--text-muted)]">{agents.data?.length || 0}</span></div><div className="space-y-3">{agents.data?.slice(0, 3).map((agent) => <div className="flex items-center gap-3" key={agent.id}><div className="grid h-8 w-8 place-items-center rounded-full bg-[var(--surface-selected)] font-serif text-sm text-[var(--jade)]">{agent.name.slice(0, 1)}</div><div className="min-w-0"><p className="truncate text-sm text-[var(--text-primary)]">{agent.name}</p><p className="text-xs text-[var(--text-muted)]">{agent.cultivation_stage}</p></div></div>)}</div><a href="#people" className="mt-4 inline-flex items-center gap-1 text-xs text-[var(--jade)]">Open people <ChevronRight className="h-3 w-3" /></a></section><section className="px-5 py-5"><div className="flex items-start gap-3"><Bell className="mt-0.5 h-4 w-4 text-[var(--gold)]" /><div><p className="text-sm text-[var(--text-primary)]">{notifications.data?.[0]?.headline || "The archive is quiet"}</p><p className="mt-1 text-xs leading-5 text-[var(--text-secondary)]">{notifications.data?.[0]?.summary || "No new turning points need your attention."}</p></div></div></section></aside>
    </div></main>

    <nav className="fixed inset-x-0 bottom-0 z-20 grid h-16 grid-cols-5 border-t border-[var(--border-subtle)] bg-[rgba(20,26,28,0.97)] px-2 backdrop-blur lg:hidden"><a href="#" className="flex flex-col items-center justify-center gap-1 text-[var(--jade)]"><ScrollText className="h-5 w-5" /><span className="text-[10px]">Today</span></a><a href="#chronicles" className="flex flex-col items-center justify-center gap-1 text-[var(--text-muted)]"><BookOpen className="h-5 w-5" /><span className="text-[10px]">Chronicles</span></a><a href="#sect" className="flex flex-col items-center justify-center gap-1 text-[var(--text-muted)]"><Mountain className="h-5 w-5" /><span className="text-[10px]">Sect</span></a><a href="#people" className="flex flex-col items-center justify-center gap-1 text-[var(--text-muted)]"><Users className="h-5 w-5" /><span className="text-[10px]">People</span></a><a href="#more" className="flex flex-col items-center justify-center gap-1 text-[var(--text-muted)]"><CircleHelp className="h-5 w-5" /><span className="text-[10px]">More</span></a></nav>
    {isDemo && <div className="fixed bottom-20 left-1/2 z-30 flex -translate-x-1/2 items-center gap-2 rounded-full border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-2 text-xs text-[var(--text-secondary)] shadow-xl lg:bottom-5"><WifiOff className="h-3.5 w-3.5 text-[var(--mist)]" /> Preview mode · API not configured</div>}
  </div>;
}

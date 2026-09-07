import { Mountain } from "lucide-react";

export function AuthShell({ children }: { children: React.ReactNode }) {
  return <main className="grid min-h-screen bg-[var(--background)] p-5 lg:grid-cols-2 lg:p-0"><div className="hidden flex-col justify-between bg-[var(--surface)] p-12 lg:flex"><div className="flex items-center gap-3"><div className="grid h-10 w-10 place-items-center rounded-full border border-[var(--gold)] text-[var(--gold)]"><Mountain className="h-5 w-5" /></div><span className="font-serif text-xl">Chronicles of the Unknown</span></div><p className="max-w-md font-serif text-4xl leading-tight text-[var(--text-primary)]">Every sect leaves a history.</p><p className="text-sm text-[var(--text-muted)]">A living chronicle of people, memory, and consequence.</p></div><div className="grid place-items-center">{children}</div></main>;
}

export function AuthCard({ children }: { children: React.ReactNode }) {
  return <section className="w-full max-w-[420px] rounded-panel border border-[var(--border-subtle)] bg-[var(--surface)] p-6 sm:p-8">{children}</section>;
}

export function AuthHeader({ title, description }: { title: string; description: string }) {
  return <header className="mb-7"><p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Chronicles of the Unknown</p><h1 className="mt-2 font-serif text-2xl text-[var(--text-primary)]">{title}</h1><p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">{description}</p></header>;
}

export function AuthLinks({ children }: { children: React.ReactNode }) {
  return <div className="mt-6 text-center text-sm text-[var(--text-muted)]">{children}</div>;
}

export function FieldError({ id, children }: { id: string; children: React.ReactNode }) {
  return <p id={id} role="alert" className="mt-1.5 text-xs text-[var(--cinnabar)]">{children}</p>;
}

export const fieldClass = "mt-2 h-11 w-full rounded border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 text-sm text-[var(--text-primary)] outline-none transition-colors placeholder:text-[var(--text-muted)] focus:border-[var(--jade)] focus:ring-2 focus:ring-[rgba(118,170,152,0.18)]";
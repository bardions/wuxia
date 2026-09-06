"use client";

export default function GlobalRouteError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return <main className="grid min-h-screen place-items-center bg-[var(--background)] p-5 text-center text-[var(--text-primary)]"><div className="max-w-sm"><p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">The archive faltered</p><h1 className="mt-3 font-serif text-2xl">This page could not be read.</h1><p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">The sect record is still safe. Try the page again or return to Today.</p><div className="mt-6 flex justify-center gap-3"><button onClick={reset} className="h-11 rounded bg-[var(--jade-deep)] px-4 text-sm text-[var(--text-primary)] hover:bg-[var(--jade)]">Try again</button><a href="/" className="inline-flex h-11 items-center rounded border border-[var(--border-strong)] px-4 text-sm text-[var(--text-secondary)]">Today</a></div></div></main>;
}

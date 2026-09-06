"use client";

export default function NotificationsError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return <main className="grid min-h-screen place-items-center bg-[var(--background)] p-5 text-center text-[var(--text-primary)]"><div><h1 className="font-serif text-2xl">Notifications could not be loaded.</h1><button onClick={reset} className="mt-5 h-11 rounded bg-[var(--jade-deep)] px-4 text-sm text-[var(--text-primary)]">Try again</button></div></main>;
}

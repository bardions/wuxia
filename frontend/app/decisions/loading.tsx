export default function DecisionsLoading() {
  return (
    <div className="min-h-screen bg-[var(--background)] p-5">
      <div className="mx-auto max-w-5xl space-y-4 py-12">
        <div className="h-10 w-56 animate-pulse rounded bg-[var(--surface-selected)]" />
        <div className="h-28 animate-pulse rounded-xl bg-[var(--surface)]" />
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="h-36 animate-pulse rounded-xl bg-[var(--surface)]" />
          <div className="h-36 animate-pulse rounded-xl bg-[var(--surface)]" />
        </div>
      </div>
    </div>
  );
}

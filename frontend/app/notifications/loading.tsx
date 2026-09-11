export default function NotificationsLoading() {
  return (
    <div className="min-h-screen bg-[var(--background)] p-5">
      <div className="mx-auto max-w-3xl space-y-4 py-12">
        <div className="h-10 w-48 animate-pulse rounded bg-[var(--surface-selected)]" />
        <div className="h-32 animate-pulse rounded-xl bg-[var(--surface)]" />
        <div className="h-32 animate-pulse rounded-xl bg-[var(--surface)]" />
      </div>
    </div>
  );
}

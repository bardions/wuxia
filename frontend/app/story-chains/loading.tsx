export default function StoryChainsLoading() {
  return (
    <div className="grid min-h-screen place-items-center bg-[var(--background)] text-[var(--text-secondary)]">
      <div className="text-center">
        <div className="mx-auto h-8 w-8 animate-pulse rounded-full border border-[var(--gold)]" />
        <p className="mt-4 font-serif text-lg text-[var(--text-primary)]">Tracing story pressure...</p>
      </div>
    </div>
  );
}

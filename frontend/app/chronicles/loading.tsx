export default function ChroniclesLoading() {
  return (
    <main className="grid min-h-screen place-items-center bg-[var(--background)] text-[var(--text-secondary)] lg:ml-60">
      <div className="text-center">
        <div className="mx-auto h-8 w-8 animate-pulse rounded-full border border-[var(--gold)]" />
        <p className="mt-4 font-serif text-lg">Gathering the Chronicle...</p>
      </div>
    </main>
  );
}

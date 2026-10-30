import Link from "next/link";
import { ChevronRight } from "lucide-react";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { StoryStatus } from "@/components/chronicles/story-status";
import { titleCase, type FoundingRecapViewModel } from "@/components/dashboard/today-view-model";

export function FoundingRecapPanel({
  recap,
  agentsLoading,
  agentsError,
  agentsHasData,
  onRetryAgents,
  relationshipsLoading,
  relationshipsError,
  relationshipsHasData,
  onRetryRelationships,
  isOnline,
}: {
  recap: FoundingRecapViewModel;
  agentsLoading: boolean;
  agentsError: boolean;
  agentsHasData: boolean;
  onRetryAgents: () => void;
  relationshipsLoading: boolean;
  relationshipsError: boolean;
  relationshipsHasData: boolean;
  onRetryRelationships: () => void;
  isOnline: boolean;
}) {
  return (
    <section aria-label="Founding record summary" className="mb-8 border-y border-[var(--border-strong)] bg-[var(--surface)] px-4 py-5 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
        <div>
          <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-[var(--gold)]">The founding chapter closes</p>
          <h1 className="mt-1 font-serif text-xl font-bold text-[var(--text-primary)]">What these people carried forward</h1>
        </div>
        <StoryStatus label={`${recap.completedFoundingActions} responses recorded`} tone="positive" />
      </div>

      <div className="mt-4 grid gap-5 md:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
        <div>
          <p className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)]">People in this history</p>
          {agentsLoading && !agentsHasData && <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading founding participants…" : "Founding participants may be unavailable offline unless already cached."} />}
          {agentsError && <AsyncStateNotice kind={agentsHasData ? "stale" : isOnline ? "error" : "offline"} message={agentsHasData ? "Founding participant refresh failed; cached results are unchanged." : isOnline ? "Founding participants could not be loaded." : "Founding participants are not available offline."} onRetry={isOnline ? onRetryAgents : undefined} retryLabel="Retry participants" />}
          {agentsHasData && recap.foundingPeople.length > 0 ? (
            <div className="mt-2 flex flex-wrap gap-2">
              {recap.foundingPeople.map((agent) => (
                <Link key={agent.id} href={`/agents/${agent.id}`} className="inline-flex min-h-9 items-center rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-3 text-xs font-semibold text-[var(--text-primary)] hover:border-[var(--jade)]">
                  {agent.name}
                </Link>
              ))}
            </div>
          ) : agentsHasData ? (
            <p className="mt-2 text-xs text-[var(--text-secondary)]">No founding participant links are available in this record.</p>
          ) : null}
        </div>

        <div>
          <p className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)]">Relationships remembered</p>
          {relationshipsLoading && !relationshipsHasData && <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading relationship history…" : "Relationship history may be unavailable offline unless already cached."} />}
          {relationshipsError && <AsyncStateNotice kind={relationshipsHasData ? "stale" : isOnline ? "error" : "offline"} message={relationshipsHasData ? "Relationship refresh failed; cached results are unchanged." : isOnline ? "Relationship history could not be loaded." : "Relationship history is not available offline."} onRetry={isOnline ? onRetryRelationships : undefined} retryLabel="Retry relationships" />}
          {relationshipsHasData && recap.foundingRelationshipChanges.length > 0 ? (
            <div className="mt-2 space-y-2">
              {recap.foundingRelationshipChanges.map((entry) => (
                <div key={entry.id} className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
                  <StoryStatus label={entry.meaning.directionLabel} tone={entry.meaning.directionTone === "negative" ? "caution" : entry.meaning.directionTone} />
                  <span className="font-semibold text-[var(--text-primary)]">{entry.sourceName} · {titleCase(entry.old_type)} to {titleCase(entry.new_type)} · {entry.targetName}</span>
                  {entry.relationship_event_id && <Link href={`/story-chains/${entry.relationship_event_id}`} className="inline-flex min-h-9 items-center text-[var(--jade)] hover:underline"><span>Source</span><ChevronRight className="ml-0.5 h-3 w-3" /></Link>}
                  {entry.story_hook && <p className="basis-full leading-relaxed text-[var(--text-secondary)]">{entry.story_hook}</p>}
                </div>
              ))}
            </div>
          ) : relationshipsHasData ? (
            <p className="mt-2 text-xs text-[var(--text-secondary)]">No founding relationship changes are recorded.</p>
          ) : null}
        </div>
      </div>

      <p className="mt-4 border-l-2 border-[var(--gold)] pl-3 text-xs leading-relaxed text-[var(--text-secondary)]">
        {recap.latestFoundingQuestion || "No unresolved founding question is recorded."}
      </p>
    </section>
  );
}
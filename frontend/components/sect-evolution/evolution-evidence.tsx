import Link from "next/link";
import { ChevronRight, History } from "lucide-react";
import type { MemoryInterpretation, MemoryInterpretationCandidate, SectEvolutionDiscovery } from "@/lib/types";

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

const formatDate = (value: string) =>
  new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(new Date(value));

export function DiscoveryCard({ discovery }: { discovery: SectEvolutionDiscovery }) {
  return (
    <article className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
      <div className="flex items-center justify-between">
        <span className="text-[10px] font-mono font-bold uppercase tracking-widest text-[var(--gold)]">
          {discovery.is_drift ? "Identity Drift" : "Martial Discovery"}
        </span>
        <span className="text-[10px] font-mono text-[var(--text-muted)]">{formatDate(discovery.occurred_at)}</span>
      </div>
      <h3 className="mt-1 font-serif text-base font-bold text-[var(--text-primary)]">
        {discovery.identity_name || discovery.mastery || titleCase(discovery.discovery_type)}
      </h3>
      <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{discovery.summary}</p>
      <Link href={`/story-chains/${discovery.event_id}`} className="inline-flex min-h-11 items-center gap-1 text-xs font-semibold text-[var(--jade)] hover:underline">
        View discovery record <ChevronRight className="h-3.5 w-3.5" />
      </Link>
    </article>
  );
}

function interpretationLabel(key: MemoryInterpretationCandidate["key"]): string {
  return key === "living_legacy" ? "Living Legacy" : "Open Knowledge";
}

export function MemoryInterpretationSection({
  interpretation,
  loading,
  unavailable,
  agentNames,
}: {
  interpretation?: MemoryInterpretation | null;
  loading: boolean;
  unavailable: boolean;
  agentNames: Map<string, string>;
}) {
  return (
    <section aria-labelledby="memory-interpretation-title" className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-[var(--gold)]" />
          <h2 id="memory-interpretation-title" className="font-serif text-base font-bold text-[var(--text-primary)]">Memory Interpretations</h2>
        </div>
        {interpretation && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[10px] font-mono text-[var(--text-muted)]">Evaluated {formatDate(interpretation.evaluated_at)}</span>
            <span className={`rounded-full border px-2.5 py-1 text-[10px] font-mono font-semibold uppercase ${
              interpretation.status === "contested"
                ? "border-[var(--gold)] bg-[rgba(217,160,91,0.12)] text-[var(--gold)]"
                : "border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--text-secondary)]"
            }`}>
              {interpretation.status === "contested" ? "Contested" : titleCase(interpretation.status)}
            </span>
          </div>
        )}
      </div>

      {loading ? (
        <p role="status" className="mt-4 text-xs text-[var(--text-secondary)]">Loading recorded interpretations…</p>
      ) : unavailable ? (
        <p role="alert" className="mt-4 text-xs text-[var(--text-secondary)]">Interpretation records could not be loaded.</p>
      ) : !interpretation ? (
        <p className="mt-4 text-xs leading-relaxed text-[var(--text-secondary)]">No interpretation record is available for this history yet.</p>
      ) : interpretation.status === "none" || interpretation.candidates.length === 0 ? (
        <p className="mt-4 text-xs leading-relaxed text-[var(--text-secondary)]">No reading currently has enough independent event and character evidence.</p>
      ) : (
        <div className="mt-4 space-y-4">
          {interpretation.status === "contested" && (
            <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
              More than one reading has support in the recorded history. The record leaves the question unresolved.
            </p>
          )}
          {interpretation.status === "single" && interpretation.selected_key && (
            <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
              Current supported reading: <span className="font-semibold text-[var(--text-primary)]">{interpretationLabel(interpretation.selected_key)}</span>.
            </p>
          )}
          {interpretation.candidates.map((candidate) => (
            <article key={candidate.key} className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h3 className="font-serif text-sm font-semibold text-[var(--text-primary)]">{interpretationLabel(candidate.key)}</h3>
                <span className="font-mono text-[10px] text-[var(--text-muted)]">Evidence score {candidate.score}</span>
              </div>
              <p className="mt-2 text-[10px] uppercase tracking-wider text-[var(--text-muted)]">Evidence types</p>
              <p className="mt-1 text-xs text-[var(--text-secondary)]">
                {candidate.evidence_kinds.length ? candidate.evidence_kinds.map(titleCase).join(", ") : "Not recorded"}
              </p>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <EvidenceSourceList title="Supporting events" emptyLabel="No supporting event recorded." eventIds={candidate.supporting_event_ids} />
                <EvidenceSourceList title="Contradicting events" emptyLabel="No contrary event recorded." eventIds={candidate.contradicting_event_ids} />
              </div>
              <div className="mt-3">
                <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">Contributing people</p>
                {candidate.supporting_character_ids.length ? (
                  <ul className="mt-1 flex flex-wrap gap-x-3 gap-y-1">
                    {candidate.supporting_character_ids.map((agentId) => (
                      <li key={agentId}>
                        <Link href={`/agents/${agentId}`} className="inline-flex min-h-9 items-center gap-1 text-xs font-medium text-[var(--jade)] hover:underline">
                          {agentNames.get(agentId) || "Recorded sect member"}<ChevronRight className="h-3 w-3" />
                        </Link>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1 text-xs text-[var(--text-secondary)]">No character source recorded.</p>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

export function EvidenceSourceList({ title, emptyLabel, eventIds }: { title: string; emptyLabel: string; eventIds: string[] }) {
  return (
    <div>
      <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">{title}</p>
      {eventIds.length ? (
        <ul className="mt-1 space-y-1">
          {eventIds.map((eventId) => (
            <li key={eventId}>
              <Link href={`/story-chains/${eventId}`} className="inline-flex min-h-8 items-center gap-1 text-xs font-medium text-[var(--jade)] hover:underline">
                View event <ChevronRight className="h-3 w-3" />
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-1 text-xs text-[var(--text-secondary)]">{emptyLabel}</p>
      )}
    </div>
  );
}
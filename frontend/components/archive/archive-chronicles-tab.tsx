import Link from "next/link";
import { BookOpen, Check, ChevronRight, Copy, Crown, Download, History, Scroll, Share2, Sparkles, Swords, Trophy } from "lucide-react";
import { estimateReadingTime } from "@/lib/reading-time";
import { formatSimulationDate } from "@/lib/event-chronology";
import { getArchiveSeasonColor } from "@/components/archive/archive-view-model";
import { ArchiveMilestoneTimeline } from "@/components/archive/archive-milestone-timeline";
import type { Agent, Event, HistoricalEpochSummary, SeasonalRealmSnapshot } from "@/lib/types";

export function ArchiveChroniclesTab({
  events,
  eventsLoading,
  eventsError,
  agents,
  epochSummary,
  snapshots,
  snapshotsLoading,
  snapshotsError,
  snapshotsHasData,
  eventsHasData,
  filteredSnapshots,
  activeSnapshot,
  seasonFilter,
  copiedEpoch,
  copiedSnapshot,
  onSeasonFilterChange,
  onSelectSnapshot,
  onCopyEpoch,
  onCopySnapshot,
  onDownloadSnapshot,
}: {
  events: Event[];
  eventsLoading: boolean;
  eventsError: boolean;
  agents: Agent[];
  epochSummary?: HistoricalEpochSummary;
  snapshots: SeasonalRealmSnapshot[];
  snapshotsLoading: boolean;
  snapshotsError: boolean;
  snapshotsHasData: boolean;
  eventsHasData: boolean;
  filteredSnapshots: SeasonalRealmSnapshot[];
  activeSnapshot: SeasonalRealmSnapshot | null;
  seasonFilter: string;
  copiedEpoch: boolean;
  copiedSnapshot: boolean;
  onSeasonFilterChange: (season: string) => void;
  onSelectSnapshot: (snapshotId: string) => void;
  onCopyEpoch: () => void;
  onCopySnapshot: (snapshot: SeasonalRealmSnapshot) => void;
  onDownloadSnapshot: (snapshot: SeasonalRealmSnapshot) => void;
}) {
  return (
    <div className="space-y-8">
      {eventsLoading && <p role="status" className="text-xs text-[var(--text-secondary)]">Loading canonical archive events…</p>}
      {eventsError && !eventsHasData ? (
        <p className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-sm text-[var(--text-muted)]">The timeline is unavailable until canonical events can be read.</p>
      ) : !eventsLoading ? (
        <ArchiveMilestoneTimeline events={events} agents={agents} />
      ) : null}

      {epochSummary && (
        <div className="relative overflow-hidden rounded-2xl border border-[var(--border-strong)] bg-gradient-to-r from-[rgba(217,160,91,0.12)] via-[var(--surface)] to-[rgba(118,170,152,0.08)] p-6 shadow-md sm:p-8">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-2xl space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                <div className="inline-flex items-center gap-2 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-3 py-1 text-[11px] font-mono font-bold uppercase tracking-widest text-[var(--gold)]">
                  <History className="h-3.5 w-3.5" />
                  <span>Historical Epoch Record (Years {epochSummary.start_year}–{epochSummary.end_year})</span>
                </div>
                <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2.5 py-0.5 text-[10px] font-mono text-[var(--gold)]">
                  {estimateReadingTime(epochSummary.epoch_narrative)}
                </span>
              </div>
              <h2 className="font-serif text-xl font-bold tracking-tight text-[var(--text-primary)] sm:text-2xl">Annals of the Living Realm</h2>
              <p className="text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">{epochSummary.epoch_narrative}</p>
              <div className="flex items-center gap-3 pt-2">
                <button type="button" onClick={onCopyEpoch} className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--gold)] bg-[rgba(217,160,91,0.1)] px-3 py-1.5 text-xs font-semibold text-[var(--gold)] transition-all hover:bg-[rgba(217,160,91,0.2)] active:scale-95">
                  {copiedEpoch ? <><Check className="h-3.5 w-3.5" /><span>Copied Annal!</span></> : <><Copy className="h-3.5 w-3.5" /><span>Export Epoch Annal</span></>}
                </button>
              </div>
            </div>
            <p className="max-w-xl border-l-2 border-[var(--gold)] pl-4 text-sm leading-6 text-[var(--text-secondary)]">
              {epochSummary.total_snapshots} seasons have left a record. The names below are remembered for the traditions, people, and turning points they carried forward.
            </p>
          </div>
        </div>
      )}

      <div className="space-y-4">
        <div className="flex flex-col gap-3 border-b border-[var(--border-subtle)] pb-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2">
            <Scroll className="h-4 w-4 text-[var(--gold)]" />
            <h3 className="font-serif text-sm font-semibold uppercase tracking-wider text-[var(--text-primary)]">Seasonal Snapshots</h3>
          </div>
          <div className="flex items-center gap-2 overflow-x-auto no-scrollbar">
            {(["all", "spring", "summer", "autumn", "winter"]).map((season) => (
              <button type="button" key={season} onClick={() => onSeasonFilterChange(season)} className={`min-h-8 shrink-0 rounded-full border px-3 text-xs capitalize transition-all ${
                seasonFilter === season
                  ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] font-medium text-[var(--gold)]"
                  : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
              }`}>
                {season}
              </button>
            ))}
          </div>
        </div>

        <div className="flex gap-3 overflow-x-auto pb-2 no-scrollbar">
          {snapshotsLoading ? (
            <div className="py-6 text-xs text-[var(--text-muted)]">Loading historical chronicles...</div>
          ) : snapshotsError && !snapshotsHasData ? (
            <div role="alert" className="py-6 text-xs text-[var(--text-muted)]">Snapshot state is unavailable until the archive can be read.</div>
          ) : filteredSnapshots.length === 0 ? (
            <div className="py-6 text-xs italic text-[var(--text-muted)]">No snapshots for selected filter.</div>
          ) : filteredSnapshots.map((snapshot) => {
            const selected = activeSnapshot?.id === snapshot.id;
            return (
              <button type="button" key={snapshot.id} onClick={() => onSelectSnapshot(snapshot.id)} className={`flex min-w-[220px] flex-col justify-between rounded-xl border p-4 text-left transition-all ${
                selected
                  ? "border-[var(--gold)] bg-[var(--surface-raised)] ring-1 ring-[var(--gold)] shadow-md"
                  : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--border-strong)]"
              }`}>
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-[var(--text-primary)]">Year {snapshot.year}</span>
                  <span className={`rounded-full border px-2 py-0.5 text-[9px] font-mono font-bold uppercase ${getArchiveSeasonColor(snapshot.season)}`}>{snapshot.season}</span>
                </div>
                <p className="mt-3 text-xs font-medium text-[var(--text-secondary)]">Remembered continuity</p>
                <p className="mt-1 text-[11px] leading-5 text-[var(--text-primary)]">{snapshot.sect_records[0]?.seasonal_legacy_summary || "A chapter of the realm remains to be written."}</p>
              </button>
            );
          })}
        </div>
      </div>

      {activeSnapshot && (
        <div className="space-y-6 rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 shadow-sm sm:p-8">
          <div className="flex flex-col gap-3 border-b border-[var(--border-subtle)] pb-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="flex items-center gap-2">
                <span className={`rounded-full border px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase ${getArchiveSeasonColor(activeSnapshot.season)}`}>{activeSnapshot.season} Season</span>
                <span className="font-mono text-xs font-semibold text-[var(--text-muted)]">Year {activeSnapshot.year}</span>
              </div>
              <h3 className="mt-1 font-serif text-lg font-bold text-[var(--text-primary)] sm:text-xl">
                Realm Record of Year {activeSnapshot.year}, {activeSnapshot.season.toUpperCase()}
              </h3>
            </div>
            <div className="flex items-center gap-2">
              <button type="button" onClick={() => onCopySnapshot(activeSnapshot)} className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--text-primary)] transition-all hover:border-[var(--jade)] hover:text-[var(--jade)] active:scale-95">
                {copiedSnapshot ? <><Check className="h-3.5 w-3.5 text-[var(--jade)]" /><span>Copied!</span></> : <><Share2 className="h-3.5 w-3.5 text-[var(--gold)]" /><span>Share Chronicle</span></>}
              </button>
              <button type="button" onClick={() => onDownloadSnapshot(activeSnapshot)} className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--jade)] px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition-all hover:bg-[#5f8f80] active:scale-95">
                <Download className="h-3.5 w-3.5" /><span>Download .txt</span>
              </button>
            </div>
          </div>

          <div className="space-y-2 rounded-xl border border-[rgba(118,170,152,0.2)] bg-[rgba(118,170,152,0.05)] p-5">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2 text-[11px] font-mono text-[var(--text-muted)]">
              <span className="flex items-center gap-1.5 font-medium text-[var(--jade)]"><BookOpen className="h-3.5 w-3.5" /> Seasonal Record</span>
              <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2 py-0.5 text-[10px] text-[var(--gold)]">{estimateReadingTime(activeSnapshot.realm_chronicle)}</span>
            </div>
            <p className="font-serif text-sm italic leading-relaxed text-[var(--text-primary)]">&ldquo;{activeSnapshot.realm_chronicle}&rdquo;</p>
          </div>

          {activeSnapshot.major_milestone_headlines.length > 0 && (
            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">Major Historical Turning Points</p>
              <div className="grid gap-2 sm:grid-cols-2">
                {activeSnapshot.major_milestone_headlines.map((headline, index) => (
                  <div key={index} className="flex items-center gap-2.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 text-xs text-[var(--text-secondary)]">
                    <Sparkles className="h-3.5 w-3.5 shrink-0 text-[var(--gold)]" /><span className="leading-snug">{headline}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <TournamentAnnals events={events} />

          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">What the sects became</p>
              <span className="text-[11px] text-[var(--text-muted)]">{activeSnapshot.sect_records.length} histories</span>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              {activeSnapshot.sect_records.map((record) => (
                <article key={record.sect_id} className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
                  <div className="flex items-start gap-3">
                    <Crown className="mt-1 h-4 w-4 shrink-0 text-[var(--gold)]" />
                    <div>
                      <h4 className="font-serif text-base font-semibold text-[var(--text-primary)]">{record.sect_name}</h4>
                      <p className="mt-0.5 text-xs italic text-[var(--gold)]">{record.historical_title}</p>
                      <p className="mt-3 text-xs leading-5 text-[var(--text-secondary)]">{record.seasonal_legacy_summary}</p>
                      <p className="mt-3 text-[11px] leading-5 text-[var(--text-muted)]">Remembered for {record.active_traditions.join(", ") || "the deeds recorded in this season"}.</p>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function TournamentAnnals({ events }: { events: Event[] }) {
  const tournamentEvents = events.filter((event) =>
    event.event_type.includes("tournament") ||
    event.event_type.includes("duel") ||
    event.event_type.includes("circuit") ||
    event.event_type.includes("competition"),
  );

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
        <div className="flex items-center gap-2">
          <Trophy className="h-4 w-4 text-[var(--gold)]" />
          <h4 className="font-serif text-sm font-bold uppercase tracking-wider text-[var(--text-primary)]">Martial Circuits &amp; Tournament Annals</h4>
        </div>
        <span className="text-[10px] font-mono text-[var(--text-muted)]">{tournamentEvents.length > 0 ? `${tournamentEvents.length} Recorded Duels` : "Seasonal Circuit"}</span>
      </div>
      {tournamentEvents.length > 0 ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {tournamentEvents.map((event) => {
            const winner = typeof event.context?.winner_name === "string" ? event.context.winner_name : undefined;
            const runnerUp = typeof event.context?.runner_up_name === "string" ? event.context.runner_up_name : undefined;
            const scene = typeof event.context?.scene === "string" ? event.context.scene : undefined;
            const consequence = typeof event.context?.consequence === "string" ? event.context.consequence : undefined;
            return (
              <article key={event.id} className="ink-surface flex flex-col justify-between space-y-2 rounded-xl border border-[rgba(217,160,91,0.25)] bg-[linear-gradient(145deg,rgba(26,22,18,0.9),rgba(20,24,26,0.9))] p-4">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2 py-0.5 text-[9px] font-mono text-[var(--gold)]"><Swords className="h-3 w-3" /> Martial Bout</span>
                    <span className="text-[10px] font-mono text-[var(--text-muted)]">{formatSimulationDate(event.simulation_date)}</span>
                  </div>
                  <h5 className="mt-2 font-serif text-sm font-bold text-[var(--text-primary)]">{winner && runnerUp ? `${winner} vs ${runnerUp}` : event.event_type.replaceAll("_", " ")}</h5>
                  <p className="mt-1 font-serif text-xs italic leading-relaxed text-[var(--text-secondary)]">&ldquo;{consequence || scene || "Disciples gathered before the central arena to witness the decisive match."}&rdquo;</p>
                </div>
                <div className="mt-2 flex items-center justify-between border-t border-[var(--border-subtle)] pt-2 text-[11px]">
                  <span className="font-medium text-[var(--jade)]">{winner ? `Victor: ${winner}` : "Match Concluded"}</span>
                  <Link href={`/story-chains/${event.id}`} className="inline-flex items-center gap-1 text-[10px] font-semibold text-[var(--gold)] hover:underline"><span>Duel thread</span><ChevronRight className="h-3 w-3" /></Link>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="flex items-start gap-3 rounded-xl border border-dashed border-[var(--border-strong)] bg-[var(--surface-raised)] p-4 text-xs text-[var(--text-muted)]">
          <Trophy className="mt-0.5 h-4 w-4 shrink-0 text-[var(--gold)]" />
          <div>
            <p className="font-serif font-semibold text-[var(--text-primary)]">Grand Martial Circuit</p>
            <p className="mt-0.5 text-[11px] leading-relaxed">No tournament records are available in this archive view.</p>
          </div>
        </div>
      )}
    </div>
  );
}
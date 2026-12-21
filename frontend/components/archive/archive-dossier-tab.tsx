import Link from "next/link";
import { ChevronRight, Compass, Crown, Handshake, Landmark, Scroll, Sparkles, Swords, Trophy } from "lucide-react";
import { getArchiveDossierAvailability } from "@/components/archive/archive-view-model";
import type { PublicSectDossier } from "@/lib/types";

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

export function ArchiveDossierTab({
  dossier,
  sectName,
  sectTier,
  isPending,
  isError,
}: {
  dossier?: PublicSectDossier;
  sectName?: string;
  sectTier?: string;
  isPending: boolean;
  isError: boolean;
}) {
  const dossierAvailability = getArchiveDossierAvailability(Boolean(dossier), isPending, isError);
  const unavailable = dossierAvailability === "unavailable" || dossierAvailability === "loading";
  const metric = (value?: number) => unavailable ? "—" : value ?? 0;

  return (
    <div className="space-y-8">
      <div className="ink-surface relative overflow-hidden rounded-2xl border border-[rgba(217,160,91,0.35)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-6 shadow-lg sm:p-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-3 py-0.5 text-[10px] font-mono font-bold uppercase tracking-widest text-[var(--gold)]">
                <Crown className="h-3.5 w-3.5" /> Public Sect Dossier
              </span>
              <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--surface-raised)] px-2.5 py-0.5 text-[10px] font-mono text-[var(--jade)]">
                {dossier?.tradition_stage ? `${titleCase(dossier.tradition_stage)} Stage` : isError ? "Stage unavailable" : isPending ? "Loading stage…" : "Stage not recorded"}
              </span>
            </div>
            <h2 className="font-serif text-2xl font-bold tracking-tight text-[var(--text-primary)] sm:text-3xl">
              {dossier?.sect_name || sectName || "The Living Sect"}
            </h2>
            <p className="font-serif text-sm italic text-[var(--gold)]">
              &ldquo;{dossier?.historical_title || (isError ? "Historical title unavailable" : isPending ? "Loading historical title…" : "No historical title recorded")}&rdquo;
            </p>
            <p className="text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
              {dossier?.world_reputation_summary || (isError ? "Public reputation summary unavailable." : isPending ? "Loading public reputation summary…" : "No public reputation summary has entered the record yet.")}
            </p>
          </div>
          <div className="min-w-[200px] rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-5 text-center">
            <span className="block text-[10px] font-mono uppercase tracking-widest text-[var(--text-muted)]">Accumulated Prestige</span>
            <p className="mt-1 font-mono text-3xl font-bold text-[var(--gold)]">{unavailable || dossier?.accumulated_prestige == null ? "—" : Math.round(dossier.accumulated_prestige)}</p>
            <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
              {unavailable && isError ? "Dossier unavailable" : unavailable && isPending ? "Loading dossier…" : `${titleCase(dossier?.tier || sectTier || "Mortal")} Tier Footprint`}
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 text-center sm:grid-cols-5">
        <DossierMetric icon={Handshake} label="Active Accords" value={metric(dossier?.active_treaties_count)} tone="jade" />
        <DossierMetric icon={Landmark} label="Landmarks Held" value={metric(dossier?.landmarks_controlled_count)} tone="gold" />
        <DossierMetric icon={Trophy} label="Tourney Laurels" value={metric(dossier?.tournaments_won_count)} tone="gold" />
        <DossierMetric icon={Compass} label="Ruins Conquered" value={metric(dossier?.ruins_conquered_count)} tone="cinnabar" />
        <DossierMetric icon={Swords} label="Feuds Resolved" value={metric(dossier?.feuds_won_count)} tone="mist" className="col-span-2 sm:col-span-1" />
      </div>

      <section className="space-y-3 rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 shadow-sm">
        <div className="flex items-center gap-2 text-[var(--gold)]">
          <Scroll className="h-4 w-4" />
          <h3 className="font-serif text-sm font-bold uppercase tracking-wider">Rivalry &amp; Alliance World Impact</h3>
        </div>
        <p className="text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
          {dossier?.alliance_rivalry_summary || (isError ? "Alliance and rivalry summary unavailable." : isPending ? "Loading alliance and rivalry summary…" : "No alliance or rivalry summary has entered the record yet.")}
        </p>
      </section>

      <section className="space-y-3">
        <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
          <h3 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)]">Long-Term Sect Milestones</h3>
          <span className="text-[11px] font-mono text-[var(--text-muted)]">{dossier?.legacy_milestones?.length || 0} Milestones</span>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          {unavailable ? (
            <p className="text-xs text-[var(--text-muted)]">{isError ? "Historical milestones are unavailable." : "Loading historical milestones…"}</p>
          ) : (dossier?.legacy_milestones || []).map((milestone, index) => (
            <div key={index} className="flex items-start gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
              <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-[var(--gold)]" />
              <p className="text-xs font-medium leading-relaxed text-[var(--text-primary)]">{milestone}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-4">
        <div className="border-b border-[var(--border-subtle)] pb-2">
          <h3 className="font-serif text-base font-bold uppercase tracking-wider text-[var(--text-primary)]">Long-Horizon Recall References</h3>
          <p className="mt-0.5 text-xs text-[var(--text-muted)]">Foundational turning points that forged the sect&apos;s memory across seasons and sessions.</p>
        </div>
        {dossier?.long_horizon_recall_references?.length ? (
          <div className="space-y-3">
            {dossier.long_horizon_recall_references.map((reference) => (
              <article key={reference.event_id} className="flex flex-col gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.1)] px-2 py-0.5 text-[9px] font-mono font-bold uppercase text-[var(--gold)]">{titleCase(reference.event_type)}</span>
                    <time className="font-mono text-[11px] text-[var(--text-muted)]">{new Date(reference.occurred_at).toLocaleDateString()}</time>
                  </div>
                  <h4 className="font-serif text-sm font-bold text-[var(--text-primary)]">{reference.headline}</h4>
                  <p className="font-serif text-xs italic text-[var(--text-secondary)]">{reference.significance}</p>
                </div>
                <Link href={`/story-chains/${reference.event_id}`} className="inline-flex min-h-9 shrink-0 items-center gap-1.5 rounded-lg border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3 py-1.5 text-xs font-semibold text-[var(--jade)] transition-all hover:border-[var(--jade)]">
                  <span>Recall Thread</span>
                  <ChevronRight className="h-3.5 w-3.5" />
                </Link>
              </article>
            ))}
          </div>
        ) : unavailable ? (
          <p className="text-xs text-[var(--text-muted)]">{isError ? "Historical recall references are unavailable." : "Loading historical recall references…"}</p>
        ) : (
          <div className="rounded-xl border border-dashed border-[var(--border-strong)] p-8 text-center text-xs text-[var(--text-muted)]">
            No long-horizon recall references are recorded.
          </div>
        )}
      </section>
    </div>
  );
}

function DossierMetric({
  icon: Icon,
  label,
  value,
  tone,
  className = "",
}: {
  icon: typeof Handshake;
  label: string;
  value: number | string;
  tone: "jade" | "gold" | "cinnabar" | "mist";
  className?: string;
}) {
  const toneClass = tone === "jade" ? "text-[var(--jade)]" : tone === "gold" ? "text-[var(--gold)]" : tone === "cinnabar" ? "text-[var(--cinnabar)]" : "text-[var(--mist)]";
  return (
    <div className={`rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 ${className}`}>
      <Icon className={`mx-auto mb-1 h-5 w-5 ${toneClass}`} />
      <span className="font-mono text-xl font-bold text-[var(--text-primary)]">{value}</span>
      <p className="mt-0.5 text-[10px] font-mono uppercase text-[var(--text-muted)]">{label}</p>
    </div>
  );
}
"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  BookOpen,
  Check,
  ChevronRight,
  Compass,
  Crown,
  Edit2,
  Flame,
  Handshake,
  History,
  Landmark,
  Mountain,
  Scroll,
  Shield,
  Sparkles,
  Swords,
  Trophy,
  Users,
  X,
  Zap,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import {
  mutationMessage,
  useAgents,
  usePlayer,
  usePublicSectDossier,
  useSectEvolution,
  useUpdateSectName,
} from "@/lib/hooks";

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

function getReputationTier(prestige: number, tier: string): { title: string; subtitle: string; stars: number } {
  if (prestige > 500 || tier === "immortal") {
    return { title: "Legendary Immortal Sanctuary", subtitle: "Revered throughout the Nine Provinces", stars: 5 };
  }
  if (prestige > 250 || tier === "golden_core") {
    return { title: "Renowned Regional Sect", subtitle: "Respected by all provincial lords", stars: 4 };
  }
  if (prestige > 100 || tier === "foundation") {
    return { title: "Established Provincial Power", subtitle: "Feared and sought across the mountain passes", stars: 3 };
  }
  if (prestige > 30) {
    return { title: "Emerging Local Sect", subtitle: "Known in nearby villages and valleys", stars: 2 };
  }
  return { title: "Unknown Grotto", subtitle: "A cloistered mountain hermitage", stars: 1 };
}

export function SectOverviewScreen() {
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const evolution = useSectEvolution(sect?.id);
  const agents = useAgents(sect?.id);
  const dossier = usePublicSectDossier(sect?.id);
  const updateNameMutation = useUpdateSectName();

  const [isEditingName, setIsEditingName] = useState(false);
  const [newSectName, setNewSectName] = useState("");
  const [nameError, setNameError] = useState("");

  const rawPrestige = (sect as any)?.momentum_lifetime_total || (sect as any)?.prestige || 45;
  const reputation = getReputationTier(rawPrestige, sect?.tier || "mortal");

  const momentumPercentage =
    sect && sect.momentum_cap > 0
      ? Math.round((sect.momentum_current / sect.momentum_cap) * 100)
      : 0;

  const identity = evolution.data?.identity_summary;
  const identityName =
    identity?.identity_name ||
    identity?.composite_identity ||
    sect?.identity_summary?.identity_name ||
    "Emergent Daoist Heritage";

  const specializationName = (sect as { specialization?: string })?.specialization || "Balanced";

  const openEditModal = () => {
    setNewSectName(sect?.name || "");
    setNameError("");
    setIsEditingName(true);
  };

  const closeEditModal = () => {
    if (!updateNameMutation.isPending) {
      setIsEditingName(false);
      setNameError("");
    }
  };

  const handleSaveName = (e: React.FormEvent) => {
    e.preventDefault();
    const clean = newSectName.trim();
    if (!clean || clean.length < 2 || clean.length > 120) {
      setNameError("Sect name must be between 2 and 120 characters.");
      return;
    }
    if (!sect?.id) return;

    setNameError("");
    updateNameMutation.mutate(
      { sectId: sect.id, name: clean },
      {
        onSuccess: () => {
          setIsEditingName(false);
        },
        onError: (err) => {
          setNameError(mutationMessage(err));
        },
      }
    );
  };

  return (
    <AppShell headerTitle={sect?.name || "Your Sect"} headerSubtitle="Traditions & Legacy">
      {/* Sect Banner */}
      <section className="mb-8 overflow-hidden rounded-xl border border-[rgba(210,170,98,0.35)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(26,34,36,0.9))] p-6 shadow-md">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-4">
            <div className="grid h-14 w-14 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
              <Mountain className="h-7 w-7" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded-full border border-[rgba(210,170,98,0.4)] px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-widest text-[var(--gold)]">
                  {titleCase(sect?.tier || "Mortal")} Tier
                </span>
                <span className="rounded-full border border-[var(--border-strong)] bg-[var(--surface-selected)] px-2.5 py-0.5 text-[10px] uppercase tracking-wider text-[var(--text-secondary)]">
                  {titleCase(specializationName)}
                </span>
              </div>
              <div className="mt-2 flex items-center gap-3">
                <h1 className="font-serif text-3xl font-bold text-[var(--text-primary)] sm:text-4xl">
                  {sect?.name || "The Living Sect"}
                </h1>
                <button
                  type="button"
                  onClick={openEditModal}
                  className="grid h-8 w-8 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:border-[var(--jade)] hover:text-[var(--jade)] transition-colors active:scale-95"
                  title="Rename Sect"
                  aria-label="Rename Sect"
                >
                  <Edit2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <p className="mt-1 text-xs text-[var(--text-secondary)] sm:text-sm">
                Founded in consequence. Evolving through disciples, memory, and daily choices.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 sm:flex-col sm:items-end">
            <Link
              href={"/sect/evolution" as never}
              className="inline-flex min-h-10 items-center gap-1.5 rounded-md bg-[var(--jade-deep)] px-4 py-2 text-xs font-medium text-[var(--text-primary)] transition-colors hover:bg-[var(--jade)] active:scale-95"
            >
              <Sparkles className="h-3.5 w-3.5" />
              <span>Mastery Ladder</span>
            </Link>
            <Link
              href={"/decisions" as never}
              className="inline-flex min-h-10 items-center gap-1.5 rounded-md border border-[var(--border-strong)] bg-[var(--surface)] px-4 py-2 text-xs font-medium text-[var(--text-secondary)] transition-colors hover:border-[var(--jade)] hover:text-[var(--text-primary)] active:scale-95"
            >
              <Swords className="h-3.5 w-3.5" />
              <span>Direct Attention</span>
            </Link>
          </div>
        </div>
      </section>

      {/* Grid: 4 Core Pillars */}
      <div className="grid gap-6 md:grid-cols-2">
        {/* Pillar 1: Current Attention & Historical Burden */}
        <div className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm sm:p-6">
          <div>
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
              <span className="text-[11px] uppercase tracking-widest text-[var(--text-muted)]">
                Current Burden
              </span>
              <span className="font-mono text-xs font-semibold text-[var(--jade)]">
                {momentumPercentage}% Focused
              </span>
            </div>
            <h2 className="mt-4 font-serif text-xl font-bold text-[var(--text-primary)]">
              The Sect&apos;s Present Attention
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
              The sect never moves as a ledger alone. It leans toward the work its people keep returning to, the vows they repeat, and the events that continue to reshape the hall.
            </p>
            <div className="mt-4 meter-track h-2 w-full">
              <div className="meter-fill" style={{ width: `${momentumPercentage}%` }} />
            </div>
          </div>
          <Link
            href={"/decisions" as never}
            className="mt-6 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--jade)] hover:underline"
          >
            Review current priorities <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {/* Pillar 2: Recognized Evolution & Identity */}
        <div className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm sm:p-6">
          <div>
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
              <span className="text-[11px] uppercase tracking-widest text-[var(--gold)]">
                Emergent Identity
              </span>
              <span className="text-xs text-[var(--text-muted)]">
                {titleCase(identity?.stage || "Latent")} Stage
              </span>
            </div>
            <h2 className="mt-4 font-serif text-xl font-bold text-[var(--text-primary)]">
              {identityName}
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
              {evolution.data?.identity_trend?.headline ||
                "Your sect forms its identity organically through disciples' habits and major discoveries."}
            </p>
          </div>
          <Link
            href={"/sect/evolution" as never}
            className="mt-6 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--gold)] hover:underline"
          >
            Inspect Mastery Evolution <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {/* Pillar 3: Active Traditions & Masteries */}
        <div className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm sm:p-6">
          <div>
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
              <span className="text-[11px] uppercase tracking-widest text-[var(--text-muted)]">
                Traditions
              </span>
              <span className="text-xs text-[var(--text-muted)]">
                {evolution.data?.mastery_states?.length || 0} tracks
              </span>
            </div>
            <h2 className="mt-4 font-serif text-xl font-bold text-[var(--text-primary)]">
              Schools of Mastery
            </h2>
            <div className="mt-3 space-y-2.5">
              {(evolution.data?.mastery_states || []).slice(0, 3).map((state) => (
                <div key={state.kind} className="flex items-center justify-between text-xs">
                  <span className="font-medium text-[var(--text-secondary)]">
                    {titleCase(state.kind)} ({titleCase(state.evolution_tier)})
                  </span>
                  <span className="font-mono text-[var(--jade)]">{Math.round(state.score)} pts</span>
                </div>
              ))}
            </div>
          </div>
          <Link
            href={"/sect/evolution" as never}
            className="mt-6 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--jade)] hover:underline"
          >
            View full mastery ladder <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {/* Pillar 4: Disciples & Community */}
        <div className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 shadow-sm sm:p-6">
          <div>
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
              <span className="text-[11px] uppercase tracking-widest text-[var(--text-muted)]">
                Lineage
              </span>
              <span className="font-mono text-xs text-[var(--text-muted)]">
                {agents.data?.length || 0} Disciples
              </span>
            </div>
            <h2 className="mt-4 font-serif text-xl font-bold text-[var(--text-primary)]">
              The Keepers & Disciples
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">
              Each member carries unique traits, personal loyalty, memory grudges, and aspirations.
            </p>
          </div>
          <Link
            href={"/agents" as never}
            className="mt-6 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--jade)] hover:underline"
          >
            Browse disciples & elders <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      {dossier.data && (
        <section className="mt-8 space-y-5 rounded-2xl border border-[rgba(217,160,91,0.3)] bg-[linear-gradient(135deg,rgba(28,24,18,0.95),rgba(20,24,26,0.95))] p-6 shadow-md sm:p-8">
          <div className="flex flex-col gap-3 border-b border-[var(--border-subtle)] pb-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--gold)]">Public Legacy Record</p>
              <h2 className="mt-1 font-serif text-2xl font-bold text-[var(--text-primary)]">What this sect is becoming</h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">{dossier.data.alliance_rivalry_summary}</p>
            </div>
            <Link href="/archive" className="inline-flex min-h-10 items-center gap-1.5 text-xs font-semibold text-[var(--gold)] hover:underline">
              Open full legacy dossier <ChevronRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
              <p className="text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)]">Historical title</p>
              <p className="mt-2 font-serif text-base font-semibold text-[var(--gold)]">{dossier.data.historical_title}</p>
            </div>
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
              <p className="text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)]">Remembered traditions</p>
              <p className="mt-2 text-sm leading-5 text-[var(--text-primary)]">{dossier.data.active_traditions.join(", ") || "Founding customs are still forming."}</p>
            </div>
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
              <p className="text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)]">World reputation</p>
              <p className="mt-2 text-sm leading-5 text-[var(--text-primary)]">{dossier.data.world_reputation_summary}</p>
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
              <h3 className="font-serif text-base font-bold text-[var(--text-primary)]">Legacy milestones</h3>
              <span className="text-[10px] font-mono uppercase tracking-wider text-[var(--text-muted)]">{dossier.data.legacy_milestones.length} recorded</span>
            </div>
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {dossier.data.legacy_milestones.slice(0, 4).map((milestone) => (
                <div key={milestone} className="flex items-start gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface)] p-3 text-xs leading-5 text-[var(--text-secondary)]">
                  <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--gold)]" />
                  <span>{milestone}</span>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Rename Sect Dialog Modal */}
      {isEditingName && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="rename-sect-title"
            className="w-full max-w-md rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-6 shadow-2xl"
          >
            <div className="flex items-start justify-between border-b border-[var(--border-subtle)] pb-3">
              <div>
                <p className="text-[10px] uppercase tracking-widest text-[var(--gold)]">Keeper&apos;s Decree</p>
                <h2 id="rename-sect-title" className="mt-1 font-serif text-xl font-bold">
                  Name Your Sect
                </h2>
              </div>
              <button
                type="button"
                onClick={closeEditModal}
                className="grid h-8 w-8 place-items-center rounded-full text-[var(--text-secondary)] hover:bg-[var(--surface-selected)]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleSaveName} className="mt-5 space-y-4">
              <div>
                <label className="block text-xs font-medium text-[var(--text-secondary)]">
                  Sect Name
                </label>
                <input
                  type="text"
                  value={newSectName}
                  onChange={(e) => setNewSectName(e.target.value)}
                  placeholder="e.g. Azure Cloud Mist Sect"
                  maxLength={120}
                  className="mt-1.5 w-full rounded-md border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3.5 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--jade)] focus:outline-none"
                  autoFocus
                />
                <p className="mt-1 text-[11px] text-[var(--text-muted)]">
                  Must be between 2 and 120 characters and unique in the world.
                </p>
              </div>

              {nameError && (
                <p
                  role="alert"
                  className="rounded-lg border border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.12)] p-2.5 text-xs leading-relaxed text-[var(--cinnabar)]"
                >
                  {nameError}
                </p>
              )}

              <div className="mt-6 flex gap-2.5 pt-2">
                <button
                  type="button"
                  onClick={closeEditModal}
                  className="h-10 flex-1 rounded-md border border-[var(--border-strong)] text-xs font-medium text-[var(--text-secondary)] hover:border-[var(--jade)]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updateNameMutation.isPending || !newSectName.trim()}
                  className="h-10 flex-1 rounded-md bg-[var(--jade-deep)] text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--jade)] active:scale-95 disabled:cursor-not-allowed disabled:opacity-50 transition-all"
                >
                  {updateNameMutation.isPending ? "Naming..." : "Save Name"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}

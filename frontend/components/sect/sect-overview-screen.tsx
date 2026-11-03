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
  RefreshCw,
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
import { ChronicleSection } from "@/components/chronicles/chronicle-section";
import { AsyncStateNotice } from "@/components/ui/async-state-notice";
import { deriveAgentRole } from "@/lib/agent-identity";
import {
  mutationMessage,
  useAgents,
  usePlayer,
  usePublicSectDossier,
  useSectEvolution,
  useUpdateSectName,
} from "@/lib/hooks";
import { useOnlineStatus } from "@/lib/use-online-status";

const titleCase = (value: string) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

export function SectOverviewScreen() {
  const isOnline = useOnlineStatus();
  const player = usePlayer();
  const sect = player.data?.sects[0];
  const evolution = useSectEvolution(sect?.id);
  const agents = useAgents(sect?.id);
  const dossier = usePublicSectDossier(sect?.id);
  const updateNameMutation = useUpdateSectName();

  const [isEditingName, setIsEditingName] = useState(false);
  const [newSectName, setNewSectName] = useState("");
  const [nameError, setNameError] = useState("");

  const momentumPercentage =
    sect && sect.momentum_cap > 0
      ? Math.round((sect.momentum_current / sect.momentum_cap) * 100)
      : 0;

  const identity = evolution.data?.identity_summary;
  const identityName =
    identity?.identity_name ||
    identity?.composite_identity ||
    sect?.identity_summary?.identity_name ||
    (evolution.isError || dossier.isError
      ? "Identity record unavailable"
      : evolution.isPending || dossier.isPending
        ? "Loading identity record…"
        : "Identity not yet recorded");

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
    if (!isOnline) {
      setNameError("Sect names cannot be changed offline. Reconnect before saving.");
      return;
    }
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

  const foundingElders = (agents.data || []).filter((agent) => {
    const role = deriveAgentRole(agent);
    return role.isElder || role.isMaster;
  });

  const identityHighlights = [
    evolution.data?.identity_summary?.identity_name,
    identityName,
    dossier.data?.identity_name,
    sect?.identity_summary?.identity_name,
  ].filter((value): value is string => Boolean(value && value.trim()));

  const traditions = (
    evolution.data?.identity_summary?.dominant_masteries?.length
      ? evolution.data.identity_summary.dominant_masteries
      : dossier.data?.active_traditions?.length
        ? dossier.data.active_traditions
        : [
            evolution.isError || dossier.isError
              ? "Traditions could not be loaded."
              : evolution.isPending || dossier.isPending
                ? "Loading traditions…"
                : "No tradition has entered the record yet.",
          ]
  ) as string[];

  const institutions = dossier.data?.active_traditions?.length
    ? ["No institution has been separately recorded yet."]
    : [
        dossier.isError
          ? "Institution records could not be loaded."
          : dossier.isPending
            ? "Loading institution records…"
            : "No institutions have entered the record yet.",
      ];

  return (
    <AppShell headerTitle={sect?.name || "Your Sect"} headerSubtitle="Traditions & Legacy">
      {(evolution.isError || dossier.isError || agents.isError) && (
        <div className="mb-6 space-y-2">
          {evolution.isError && <AsyncStateNotice kind={evolution.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={evolution.data !== undefined ? "Sect evolution refresh failed; cached results are unchanged." : isOnline ? "Sect evolution could not be loaded." : "Sect evolution is not available offline."} onRetry={isOnline ? () => void evolution.refetch() : undefined} retryLabel="Retry evolution" />}
          {dossier.isError && <AsyncStateNotice kind={dossier.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={dossier.data !== undefined ? "Sect-dossier refresh failed; cached results are unchanged." : isOnline ? "Sect dossier could not be loaded." : "Sect dossier is not available offline."} onRetry={isOnline ? () => void dossier.refetch() : undefined} retryLabel="Retry dossier" />}
          {agents.isError && <AsyncStateNotice kind={agents.data !== undefined ? "stale" : isOnline ? "error" : "offline"} message={agents.data !== undefined ? "People-record refresh failed; cached results are unchanged." : isOnline ? "People records could not be loaded." : "People records are not available offline."} onRetry={isOnline ? () => void agents.refetch() : undefined} retryLabel="Retry people" />}
        </div>
      )}
      {(evolution.isPending && !evolution.data || dossier.isPending && !dossier.data || agents.isPending && !agents.data) && (
        <AsyncStateNotice kind={isOnline ? "loading" : "offline"} message={isOnline ? "Loading sect records…" : "Sect records may be unavailable offline unless already cached."} />
      )}
      <section className="ink-surface mb-8 overflow-hidden rounded-xl border border-[rgba(210,170,98,0.35)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(26,34,36,0.9))] p-6 shadow-md">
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
                  className="grid h-11 w-11 place-items-center rounded-full border border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--text-secondary)] hover:border-[var(--jade)] hover:text-[var(--jade)] transition-colors active:scale-95"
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

      <div className="space-y-8">
        <ChronicleSection eyebrow="Character" title="The Character of the Sect">
          <div className="grid gap-4 md:grid-cols-[minmax(0,1.4fr)_minmax(0,0.9fr)]">
            <div className="space-y-3 text-sm leading-6 text-[var(--text-secondary)]">
              <p>
                {dossier.data?.alliance_rivalry_summary ||
                  (dossier.isError
                    ? "Public character summary is unavailable."
                    : dossier.isPending
                      ? "Loading public character summary…"
                      : "No public character summary has entered the record yet.")}
              </p>
              <p>
                {identityName} is the current recorded identity. Further interpretation will follow canonical events and evolution state.
              </p>
            </div>
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
              <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)]">Current identity</p>
              <h3 className="mt-2 font-serif text-xl font-bold text-[var(--text-primary)]">{identityName}</h3>
              <ul className="mt-3 space-y-2 text-xs text-[var(--text-secondary)]">
                {identityHighlights.slice(0, 3).map((value) => (
                  <li key={value} className="flex items-start gap-2">
                    <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--gold)]" />
                    <span>{value}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </ChronicleSection>

        <ChronicleSection eyebrow="Who holds the line" title="Founders & Elders">
          <div className="grid gap-4 sm:grid-cols-2">
            {foundingElders.length > 0 ? (
              foundingElders.map((agent) => (
                <div key={agent.id} className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
                  <div className="flex items-center justify-between gap-3">
                    <Link href={`/agents/${agent.id}`} className="font-serif text-lg font-bold text-[var(--text-primary)] hover:text-[var(--jade)]">
                      {agent.name}
                    </Link>
                    <span className="rounded-full border border-[var(--gold)] bg-[rgba(217,160,91,0.15)] px-2 py-0.5 text-[9px] font-mono uppercase tracking-[0.16em] text-[var(--gold)]">
                      {titleCase((agent.traits?.[0] as any)?.role || "elder")}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-[var(--text-secondary)]">
                    {agent.cultivation_stage || "Stage not recorded"} · {agent.goals?.[0] ? String(agent.goals[0].description || "Goal not recorded.") : "No current goal is recorded."}
                  </p>
                </div>
              ))
            ) : agents.isError ? (
              <div className="rounded-xl border border-dashed border-[var(--border-strong)] bg-[var(--surface)] p-6 text-sm text-[var(--text-muted)] sm:col-span-2">
                Elder records are unavailable until the roster can be read.
              </div>
            ) : agents.isPending ? (
              <div role="status" className="rounded-xl border border-dashed border-[var(--border-strong)] bg-[var(--surface)] p-6 text-sm text-[var(--text-muted)] sm:col-span-2">
                Loading founding elders…
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-[var(--border-strong)] bg-[var(--surface)] p-6 text-sm text-[var(--text-muted)] sm:col-span-2">
                No founding elders are yet recorded. The sect is still gathering the names it will remember.
              </div>
            )}
          </div>
        </ChronicleSection>

        <ChronicleSection eyebrow="What it teaches" title="Traditions">
          <div className="grid gap-3 sm:grid-cols-3">
            {traditions.map((tradition) => (
              <div key={tradition} className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
                <div className="flex items-center gap-2 text-[var(--gold)]">
                  <BookOpen className="h-4 w-4" />
                  <span className="text-[10px] font-mono uppercase tracking-[0.18em]">Tradition</span>
                </div>
                <p className="mt-3 font-serif text-lg font-bold text-[var(--text-primary)]">{titleCase(String(tradition))}</p>
              </div>
            ))}
          </div>
        </ChronicleSection>

        <ChronicleSection eyebrow="How it functions" title="Institutions">
          <div className="space-y-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 text-sm leading-6 text-[var(--text-secondary)]">
            {institutions.map((institution) => (
              <p key={institution}>{institution}</p>
            ))}
          </div>
        </ChronicleSection>

        <ChronicleSection eyebrow="How the world names it" title="Reputation">
          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
              <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)]">Historical title</p>
              <p className="mt-2 font-serif text-lg font-bold text-[var(--text-primary)]">{dossier.data?.historical_title || (dossier.isError ? "Historical title unavailable" : dossier.isPending ? "Loading historical title…" : "No historical title recorded")}</p>
            </div>
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
              <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)]">World reputation</p>
              <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                {dossier.data?.world_reputation_summary || (dossier.isError ? "World reputation is unavailable." : dossier.isPending ? "Loading world reputation…" : "The world is still learning how to name this sect.")}
              </p>
            </div>
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4">
              <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)]">Alliance & rivalry</p>
              <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                {dossier.data?.alliance_rivalry_summary || (dossier.isError ? "Alliance and rivalry records are unavailable." : dossier.isPending ? "Loading alliance and rivalry records…" : "No broad conflict has yet settled over the sect's name.")}
              </p>
            </div>
          </div>
        </ChronicleSection>

        <ChronicleSection eyebrow="The record" title="Historical Milestones">
          <div className="space-y-3">
            {(dossier.data?.legacy_milestones?.length ? dossier.data.legacy_milestones : [dossier.isError ? "Historical milestones could not be loaded." : dossier.isPending ? "Loading historical milestones…" : "The sect has not yet recorded a milestone worth naming."]).map((milestone) => (
              <div key={milestone} className="flex items-start gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-4 text-sm leading-6 text-[var(--text-secondary)]">
                <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-[var(--gold)]" />
                <span>{milestone}</span>
              </div>
            ))}
          </div>
        </ChronicleSection>

        <ChronicleSection eyebrow="The next turn" title="What We Are Becoming">
          <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5">
            <p className="text-sm leading-7 text-[var(--text-secondary)]">
              {evolution.data?.identity_trend?.headline ||
                dossier.data?.alliance_rivalry_summary ||
                "The sect is still becoming itself. The next chapter will be written by the choices made in the hall and the lessons no one forgets."}
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              <Link
                href={"/sect/evolution" as never}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-md bg-[var(--jade-deep)] px-4 py-2 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--jade)]"
              >
                Mastery Ladder
              </Link>
              <Link
                href={"/archive" as never}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-md border border-[var(--border-strong)] px-4 py-2 text-xs font-medium text-[var(--text-secondary)] hover:border-[var(--jade)] hover:text-[var(--text-primary)]"
              >
                Archive of memory
              </Link>
            </div>
          </div>
        </ChronicleSection>
      </div>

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
                className="grid h-11 w-11 place-items-center rounded-full text-[var(--text-secondary)] hover:bg-[var(--surface-selected)]"
                aria-label="Close rename dialog"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleSaveName} className="mt-5 space-y-4">
              {!isOnline && <AsyncStateNotice kind="offline" message="Sect names cannot be changed offline. Reconnect before saving." />}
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
                  className="mt-1.5 w-full rounded-md border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3.5 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--jade)]"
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
                  disabled={!isOnline || updateNameMutation.isPending || !newSectName.trim()}
                  className="h-10 flex-1 rounded-md bg-[var(--jade-deep)] text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--jade)] active:scale-95 disabled:cursor-not-allowed disabled:opacity-50 transition-all"
                >
                  {updateNameMutation.isPending ? "Naming..." : !isOnline ? "Unavailable offline" : "Save Name"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}

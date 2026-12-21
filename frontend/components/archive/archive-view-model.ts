import type { Event, SeasonalRealmSnapshot } from "@/lib/types";

export function getArchiveDossierAvailability(
  hasDossier: boolean,
  isPending: boolean,
  isError: boolean,
): "available" | "loading" | "unavailable" | "empty" {
  if (hasDossier) return "available";
  if (isError) return "unavailable";
  if (isPending) return "loading";
  return "empty";
}

export function getArchiveViewModel({
  snapshots,
  selectedSnapshotId,
  seasonFilter,
}: {
  snapshots: SeasonalRealmSnapshot[];
  selectedSnapshotId: string | null;
  seasonFilter: string;
}) {
  const filteredSnapshots = snapshots.filter((snapshot) => seasonFilter === "all" || snapshot.season === seasonFilter);
  const activeSnapshot = filteredSnapshots.find((snapshot) => snapshot.id === selectedSnapshotId) || filteredSnapshots[0] || null;
  return { activeSnapshot, filteredSnapshots };
}

export function getArchiveEventCategory(event: Event): string {
  const category = event.context?.category;
  if (typeof category === "string" && category.trim()) return titleCase(category);
  return titleCase(event.event_type);
}

export function getArchiveEventMeaning(event: Event): string {
  const context = event.context || {};
  for (const key of ["what_changed", "consequence", "summary", "scene", "story_hook"]) {
    const value = context[key];
    if (typeof value === "string" && value.trim()) return value;
  }
  return "This turning point has entered the sect's canonical record.";
}

export function getArchiveSeasonColor(season: string): string {
  switch (season) {
    case "spring":
      return "text-[var(--jade)] border-[var(--jade)] bg-[var(--surface-raised)]";
    case "summer":
      return "text-[var(--cinnabar)] border-[var(--cinnabar)] bg-[var(--surface-raised)]";
    case "autumn":
      return "text-[var(--gold)] border-[var(--gold)] bg-[var(--surface-raised)]";
    case "winter":
      return "text-[var(--text-secondary)] border-[var(--mist)] bg-[var(--surface-raised)]";
    default:
      return "text-[var(--text-muted)] border-[var(--border-subtle)] bg-[var(--surface-raised)]";
  }
}

function titleCase(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}
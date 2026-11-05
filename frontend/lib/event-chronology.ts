export type EventChronologyFields = {
  id: string;
  simulation_date?: string | null;
  stream_version?: number | null;
};

export function formatSimulationDate(value?: string | null): string {
  if (!value) return "Date unknown";
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${value}T00:00:00Z`));
}

export function compareEventChronology(
  left: EventChronologyFields,
  right: EventChronologyFields,
): number {
  const dateOrder = (left.simulation_date || "").localeCompare(right.simulation_date || "");
  if (dateOrder !== 0) return dateOrder;

  const versionOrder = (left.stream_version ?? 0) - (right.stream_version ?? 0);
  if (versionOrder !== 0) return versionOrder;

  return left.id.localeCompare(right.id);
}
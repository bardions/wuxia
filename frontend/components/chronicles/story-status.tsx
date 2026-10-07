import { AlertTriangle, CheckCircle2, CircleDot } from "lucide-react";

type StoryStatusTone = "positive" | "caution" | "neutral";

const toneClasses: Record<StoryStatusTone, string> = {
  positive: "border-[rgba(118,170,152,0.4)] bg-[rgba(118,170,152,0.1)] text-[var(--jade)]",
  caution: "border-[rgba(194,59,34,0.4)] bg-[rgba(194,59,34,0.1)] text-[var(--cinnabar)]",
  neutral: "border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--text-secondary)]",
};

const toneIcons = {
  positive: CheckCircle2,
  caution: AlertTriangle,
  neutral: CircleDot,
} satisfies Record<StoryStatusTone, typeof CircleDot>;

export function StoryStatus({
  label,
  tone = "neutral",
}: {
  label: string;
  tone?: StoryStatusTone;
}) {
  const Icon = toneIcons[tone];

  return (
    <span
      className={`inline-flex min-h-7 items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-mono font-semibold uppercase tracking-wider ${toneClasses[tone]}`}
    >
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
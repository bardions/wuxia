import { AlertTriangle, CheckCircle2, CircleDot } from "lucide-react";
import { Badge } from "@/components/ui/badge";

type StoryStatusTone = "positive" | "caution" | "neutral";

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
    <Badge tone={tone}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      <span>{label}</span>
    </Badge>
  );
}
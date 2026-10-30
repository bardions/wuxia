import { AlertCircle, LoaderCircle, RefreshCw, WifiOff } from "lucide-react";
import { Button } from "@/components/ui/button";

export type AsyncNoticeKind = "loading" | "error" | "stale" | "offline";

export function AsyncStateNotice({
  kind,
  message,
  onRetry,
  retryLabel = "Retry",
}: {
  kind: AsyncNoticeKind;
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
}) {
  const isFailure = kind === "error" || kind === "stale";
  const Icon = kind === "loading" ? LoaderCircle : isFailure ? AlertCircle : WifiOff;
  const tone = isFailure
    ? "border-[var(--cinnabar)] text-[var(--cinnabar)]"
    : kind === "offline"
      ? "border-[var(--gold)] text-[var(--gold)]"
      : "border-[var(--border-subtle)] text-[var(--text-secondary)]";

  return (
    <div
      role={isFailure ? "alert" : "status"}
      aria-live={isFailure ? "assertive" : "polite"}
      className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-[var(--surface)] p-4 text-xs ${tone}`}
    >
      <p className="flex min-w-0 flex-1 items-center gap-2">
        <Icon className={`h-4 w-4 shrink-0 ${kind === "loading" ? "animate-spin" : ""}`} aria-hidden="true" />
        <span>{message}</span>
      </p>
      {onRetry && (
        <Button intent="outline" size="sm" onClick={onRetry}>
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          {retryLabel}
        </Button>
      )}
    </div>
  );
}
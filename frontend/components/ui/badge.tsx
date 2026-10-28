import type { HTMLAttributes } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

export const badgeVariants = cva(
  "inline-flex min-h-7 items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-mono font-semibold uppercase tracking-wider",
  {
    variants: {
      tone: {
        positive: "border-[var(--badge-positive-border)] bg-[var(--badge-positive-surface)] text-[var(--jade)]",
        caution: "border-[var(--badge-caution-border)] bg-[var(--badge-caution-surface)] text-[var(--cinnabar)]",
        neutral: "border-[var(--border-strong)] bg-[var(--surface-raised)] text-[var(--text-secondary)]",
        info: "border-[var(--mist)] bg-[var(--surface-selected)] text-[var(--mist)]",
      },
      size: {
        sm: "text-[10px]",
        md: "px-3 py-1.5 text-xs",
      },
    },
    defaultVariants: {
      tone: "neutral",
      size: "sm",
    },
  },
);

export interface BadgeProps
  extends HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, tone, size, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ tone, size }), className)} {...props} />;
}

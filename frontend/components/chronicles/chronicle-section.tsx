import type { ReactNode } from "react";

type ChronicleSectionProps = {
  id?: string;
  eyebrow: string;
  title: string;
  children: ReactNode;
  action?: ReactNode;
  className?: string;
};

export function ChronicleSection({ id, eyebrow, title, children, action, className = "" }: ChronicleSectionProps) {
  return (
    <section id={id} className={`space-y-4 ${className}`}>
      <div className="flex items-end justify-between gap-4 border-b border-[var(--border-subtle)] pb-3">
        <div>
          <p className="text-[10px] font-mono uppercase tracking-[0.18em] text-[var(--text-muted)]">{eyebrow}</p>
          <h2 className="mt-1 font-serif text-xl font-bold text-[var(--text-primary)]">{title}</h2>
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

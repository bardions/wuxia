"use client";

import React from "react";
import Link from "next/link";
import { BookOpen, ChevronRight, Compass, Mountain, Users } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";

const icons = { chronicles: BookOpen, sect: Mountain, people: Users, stories: Compass };

export function SectionPage({
  kind,
  title,
  eyebrow,
  description,
  items,
}: {
  kind: keyof typeof icons;
  title: string;
  eyebrow: string;
  description: string;
  items: { label: string; value: string; detail: string; href?: string }[];
}) {
  const Icon = icons[kind];

  return (
    <AppShell headerTitle={title} headerSubtitle={eyebrow}>
      <div className="mb-8 flex items-start gap-4">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
          <Icon className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">{eyebrow}</p>
          <h2 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">{title}</h2>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            {description}
          </p>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {items.map((item) => {
          const cardInner = (
            <>
              <p className="text-[11px] uppercase tracking-[0.15em] text-[var(--text-muted)]">
                {item.label}
              </p>
              <p className="mt-2 font-serif text-xl font-semibold text-[var(--text-primary)]">
                {item.value}
              </p>
              <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">
                {item.detail}
              </p>
              {item.href && (
                <span className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-[var(--jade)]">
                  Open record <ChevronRight className="h-3.5 w-3.5" />
                </span>
              )}
            </>
          );

          return item.href ? (
            <Link
              href={item.href as never}
              key={item.label}
              className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 transition-all hover:border-[var(--jade)] hover:bg-[var(--surface-raised)] active:scale-[0.99]"
            >
              {cardInner}
            </Link>
          ) : (
            <article
              key={item.label}
              className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5"
            >
              {cardInner}
            </article>
          );
        })}
      </div>
    </AppShell>
  );
}

"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import type { MilestoneState } from "@/lib/early-game";
import {
  BookOpen,
  ChevronDown,
  ChevronRight,
  Compass,
  HelpCircle,
  Mountain,
  Sparkles,
  Swords,
  Users,
  X,
  Zap,
} from "lucide-react";

interface NewPlayerGuideProps {
  sectName?: string;
  hasChronicle?: boolean;
  momentumPercent?: number;
  milestoneState: MilestoneState;
}

export function NewPlayerGuide({
  sectName,
  hasChronicle = false,
  momentumPercent = 0,
  milestoneState,
}: NewPlayerGuideProps) {
  const [dismissed, setDismissed] = useState(false);
  const [activeStep, setActiveStep] = useState<number>(1);
  const [expanded, setExpanded] = useState(true);

  useEffect(() => {
    const isDismissed = localStorage.getItem("wuxia_guide_dismissed") === "true";
    if (isDismissed) {
      setDismissed(true);
      setExpanded(false);
    }
  }, []);

  const handleDismiss = () => {
    setDismissed(true);
    setExpanded(false);
    localStorage.setItem("wuxia_guide_dismissed", "true");
  };

  const handleReopen = () => {
    setDismissed(false);
    setExpanded(true);
    localStorage.removeItem("wuxia_guide_dismissed");
  };

  if (dismissed && !expanded) {
    return (
      <div className="mb-6 flex items-center justify-between rounded-lg border border-[var(--border-subtle)] bg-[var(--surface)] px-4 py-2 text-xs text-[var(--text-secondary)]">
        <div className="flex items-center gap-2">
          <HelpCircle className="h-4 w-4 text-[var(--gold)]" />
          <span>New to Chronicles of the Unknown? Need guidance?</span>
        </div>
        <button
          onClick={handleReopen}
          className={buttonVariants({ intent: "ghost", size: "sm" })}
        >
          Open Keeper&apos;s Orientation <ChevronRight className="h-3 w-3" />
        </button>
      </div>
    );
  }

  const steps = [
    {
      num: 1,
      title: "Read the Chronicle",
      subtitle: "See what the record confirms",
      desc: "Read the latest completed account. Daily world events are recorded by the server; they are not advanced by a button on this page.",
      href: "/chronicles",
      btnText: "Open Chronicle",
      icon: BookOpen,
      tone: "gold",
    },
    {
      num: 2,
      title: "Meet the People",
      subtitle: "Follow memory and relationships",
      desc: "Open a disciple's record to see the memories, bonds, and canonical events already recorded for them.",
      href: "/agents",
      btnText: "Meet the People",
      icon: Users,
      tone: "jade",
    },
    {
      num: 3,
      title: milestoneState.hasDecisionsUnlocked ? "Review a daily decision" : "Respond and follow the consequence",
      subtitle: "Your response is a server action",
      desc: milestoneState.hasDecisionsUnlocked
        ? "Open Decisions, review the server's costs and requirements, then confirm an action. A scheduled receipt is not a completed consequence."
        : `Continue Founding Chapter ${milestoneState.foundingChapter} on Today. The record changes only after the server confirms your response.`,
      href: milestoneState.hasDecisionsUnlocked ? "/decisions" : "/#today-response",
      btnText: milestoneState.hasDecisionsUnlocked ? "Open Decisions" : "Return to Today",
      icon: milestoneState.hasDecisionsUnlocked ? Swords : Mountain,
      tone: "cinnabar",
    },
  ];

  return (
    <section className="ink-surface mb-8 overflow-hidden rounded-xl border border-[rgba(210,170,98,0.35)] bg-[linear-gradient(135deg,rgba(20,26,28,0.95),rgba(26,34,36,0.9))] p-5 shadow-lg backdrop-blur sm:p-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-full border border-[rgba(210,170,98,0.4)] bg-[rgba(210,170,98,0.1)] px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-widest text-[var(--gold)]">
              <Sparkles className="h-3 w-3" /> Keeper&apos;s Orientation
            </span>
              <span className="text-xs text-[var(--text-muted)]">{milestoneState.isFoundingComplete ? "Returning keeper orientation" : `Founding Chapter ${milestoneState.foundingChapter}`}</span>
          </div>
          <h2 className="mt-2 font-serif text-2xl font-bold text-[var(--text-primary)]">
            Welcome to {sectName || "your Cultivation Sect"}
          </h2>
          <p className="mt-1 text-xs text-[var(--text-secondary)] sm:text-sm">
            World events are processed by the server. Your responses and their confirmed consequences enter the record.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setExpanded(!expanded)}
            className={buttonVariants({ intent: "ghost", size: "icon" })}
            title={expanded ? "Collapse guide" : "Expand guide"}
            aria-label="Toggle guide view"
          >
            <ChevronDown className={`h-5 w-5 transition-transform ${expanded ? "" : "-rotate-90"}`} />
          </button>
          <button
            onClick={handleDismiss}
            className={buttonVariants({ intent: "ghost", size: "icon" })}
            title="Dismiss guide"
            aria-label="Dismiss guide"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
      </div>

      {expanded && (
        <div className="mt-5 space-y-6">
          {/* Step Selector Tabs (Mobile & Desktop) */}
          <div className="grid gap-3 sm:grid-cols-3">
            {steps.map((step) => {
              const active = activeStep === step.num;
              const Icon = step.icon;
              return (
                <button
                  key={step.num}
                  type="button"
                  onClick={() => setActiveStep(step.num)}
                  className={`flex flex-col rounded-lg border p-4 text-left transition-all ${
                    active
                      ? "border-[var(--gold)] bg-[rgba(210,170,98,0.08)] shadow-md"
                      : "border-[var(--border-subtle)] bg-[var(--surface)] hover:border-[var(--border-strong)]"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={`grid h-6 w-6 place-items-center rounded-full font-mono text-xs font-bold ${
                        active
                          ? "bg-[var(--gold)] text-black"
                          : "bg-[var(--surface-selected)] text-[var(--text-muted)]"
                      }`}
                    >
                      {step.num}
                    </span>
                    <Icon
                      className={`h-4 w-4 ${
                        active ? "text-[var(--gold)]" : "text-[var(--text-muted)]"
                      }`}
                    />
                  </div>
                  <p className="mt-2 font-serif text-sm font-semibold text-[var(--text-primary)]">
                    {step.title}
                  </p>
                  <p className="mt-0.5 text-[11px] text-[var(--text-muted)]">{step.subtitle}</p>
                </button>
              );
            })}
          </div>

          {/* Active Step Content Spotlight */}
          {(() => {
            const current = steps[activeStep - 1];
            const Icon = current.icon;
            return (
              <div className="flex flex-col items-start justify-between gap-4 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-5 sm:flex-row sm:items-center">
                <div className="flex items-start gap-4">
                  <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[rgba(118,170,152,0.3)] bg-[rgba(118,170,152,0.1)] text-[var(--jade)]">
                    <Icon className="h-6 w-6" />
                  </div>
                  <div>
                    <h3 className="font-serif text-lg font-semibold text-[var(--text-primary)]">
                      Step {current.num}: {current.title}
                    </h3>
                    <p className="mt-1 max-w-xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
                      {current.desc}
                    </p>
                  </div>
                </div>
                <Link
                  href={current.href as never}
                  className={buttonVariants({ size: "sm" })}
                >
                  <span>{current.btnText}</span>
                  <ChevronRight className="h-4 w-4" />
                </Link>
              </div>
            );
          })()}

          {/* Quick FAQ / Mechanics Cheat Sheet */}
          <div className="grid gap-3 pt-2 sm:grid-cols-2 text-xs text-[var(--text-secondary)]">
            <div className="flex items-start gap-2.5 rounded-md border border-[var(--border-subtle)] bg-[var(--surface)] p-3">
              <Zap className="mt-0.5 h-4 w-4 shrink-0 text-[var(--gold)]" />
              <div>
                <strong className="text-[var(--text-primary)]">What matters most?</strong>
                <p className="mt-0.5 text-[11px] leading-5 text-[var(--text-muted)]">
                  The sect is remembered by what it does, who it keeps close, and what consequence keeps returning in the Chronicle.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-2.5 rounded-md border border-[var(--border-subtle)] bg-[var(--surface)] p-3">
              <Compass className="mt-0.5 h-4 w-4 shrink-0 text-[var(--jade)]" />
              <div>
                  <strong className="text-[var(--text-primary)]">A living world:</strong>
                <p className="mt-0.5 text-[11px] leading-5 text-[var(--text-muted)]">
                  Your choices set events in motion, and the Chronicle records the consequences. The keeper only gives those events their voice.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

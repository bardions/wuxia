"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  ChevronLeft,
  ChevronRight,
  HelpCircle,
  LogOut,
  Moon,
  Palette,
  RotateCcw,
  Settings,
  Shield,
  Smartphone,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { getCsrfToken } from "@/lib/csrf";
import { purgeUserDataCache } from "@/lib/purge-user-cache";

export default function SettingsPage() {
  const [pending, setPending] = useState(false);
  const [guideResetMsg, setGuideResetMsg] = useState("");

  async function logout() {
    setPending(true);
    const csrfToken = getCsrfToken();
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
        headers: csrfToken ? { "x-csrf-token": csrfToken } : undefined,
      });
    } finally {
      await purgeUserDataCache();
      window.location.href = "/login";
    }
  }

  function handleResetGuide() {
    localStorage.removeItem("wuxia_guide_dismissed");
    setGuideResetMsg("New player guide restored on Today's dashboard.");
    setTimeout(() => setGuideResetMsg(""), 4000);
  }

  return (
    <AppShell headerTitle="Settings & Preferences" headerSubtitle="Keeper's Desk">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
      >
        <ChevronLeft className="h-4 w-4" /> Back to Today
      </Link>

      <div className="mb-8 flex items-start gap-4">
        <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-[var(--gold)] bg-[var(--surface)] text-[var(--gold)] shadow-sm">
          <Settings className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[var(--gold)]">Preferences</p>
          <h1 className="mt-1 font-serif text-2xl font-bold sm:text-3xl">Keeper&apos;s Settings</h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[var(--text-secondary)] sm:text-sm">
            Configure reading comfort, mobile controls, guidance, and account boundaries.
          </p>
        </div>
      </div>

      <div className="space-y-6 max-w-3xl">
        {/* Onboarding & Guide Control */}
        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <HelpCircle className="h-5 w-5 text-[var(--gold)]" />
            <div>
              <h2 className="font-serif text-base font-bold text-[var(--text-primary)]">
                New Player Orientation
              </h2>
              <p className="text-xs text-[var(--text-muted)]">
                Manage the interactive walkthrough and tutorial banners.
              </p>
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border-subtle)] pt-4">
            <p className="text-xs text-[var(--text-secondary)]">
              Restore the 3-step daily loop guidance panel on the Today screen.
            </p>
            <button
              onClick={handleResetGuide}
              className="inline-flex min-h-9 items-center gap-1.5 rounded-md border border-[var(--border-strong)] bg-[var(--surface-raised)] px-3.5 py-1.5 text-xs font-medium text-[var(--jade)] hover:border-[var(--jade)] active:scale-95 transition-all"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span>Show New Player Guide</span>
            </button>
          </div>
          {guideResetMsg && (
            <p className="mt-3 text-xs text-[var(--jade)] font-medium">{guideResetMsg}</p>
          )}
        </section>

        {/* Reading & Mobile Theme */}
        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-3">
            <Palette className="h-5 w-5 text-[var(--jade)]" />
            <div>
              <h2 className="font-serif text-base font-bold text-[var(--text-primary)]">
                Appearance & Mobile Reading
              </h2>
              <p className="text-xs text-[var(--text-muted)]">
                Tuned for low-light cultivation and mobile smartphone ergonomics.
              </p>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 pt-2 text-xs text-[var(--text-secondary)]">
            <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
              <span className="font-medium text-[var(--text-primary)]">Palette</span>
              <p className="mt-1 text-[11px] text-[var(--text-muted)]">
                Dark mode first. Deep ink background (#0d1113), jade (#76aa98), and gold (#d2aa62).
              </p>
            </div>

            <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-4">
              <span className="font-medium text-[var(--text-primary)]">Mobile Layout</span>
              <p className="mt-1 text-[11px] text-[var(--text-muted)]">
                Touch-first 44px tap targets, bottom navigation tabs, and safe-area padding enabled.
              </p>
            </div>
          </div>
        </section>

        {/* Account & Session */}
        <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 sm:p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <Shield className="h-5 w-5 text-[var(--gold)]" />
            <div>
              <h2 className="font-serif text-base font-bold text-[var(--text-primary)]">
                Account & Authentication
              </h2>
              <p className="text-xs text-[var(--text-muted)]">
                Protected by JWT session cookies and server-side rate limits.
              </p>
            </div>
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border-t border-[var(--border-subtle)] pt-5">
            <div>
              <p className="text-xs font-medium text-[var(--text-primary)]">Sign Out of Session</p>
              <p className="text-[11px] text-[var(--text-muted)]">
                Clear session tokens from this device. Your sect remains safely stored.
              </p>
            </div>
            <button
              onClick={logout}
              disabled={pending}
              className="inline-flex min-h-10 items-center gap-2 rounded-md border border-[var(--cinnabar)] bg-[rgba(145,69,63,0.12)] px-4 py-2 text-xs font-medium text-[var(--cinnabar)] hover:bg-[rgba(145,69,63,0.22)] active:scale-95 transition-all disabled:opacity-50"
            >
              <LogOut className="h-4 w-4" />
              <span>{pending ? "Signing out..." : "Sign out"}</span>
            </button>
          </div>
        </section>
      </div>
    </AppShell>
  );
}

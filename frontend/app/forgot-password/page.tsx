"use client";

import Link from "next/link";
import {
  AuthCard,
  AuthHeader,
  AuthLinks,
  AuthShell,
} from "@/components/auth/auth-shell";

export default function ForgotPasswordPage() {
  return (
    <AuthShell>
      <AuthCard>
        <AuthHeader
          title="Password recovery unavailable"
          description="The account reset service is not connected yet."
        />
        <p
          role="status"
          className="rounded border border-[rgba(118,170,152,0.35)] bg-[rgba(61,118,104,0.12)] p-4 text-sm leading-6 text-[var(--text-secondary)]"
        >
          No recovery email has been sent. This page cannot reset your password.
        </p>
        <AuthLinks>
          <Link className="text-[var(--jade)] hover:text-[var(--text-primary)]" href="/login">
            Return to sign in
          </Link>
        </AuthLinks>
      </AuthCard>
    </AuthShell>
  );
}

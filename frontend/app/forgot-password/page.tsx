"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import {
  AuthCard,
  AuthHeader,
  AuthLinks,
  AuthShell,
  FieldError,
  fieldClass,
} from "@/components/auth/auth-shell";
import { validateEmail } from "@/lib/auth/auth-schema";

export default function ForgotPasswordPage() {
  const [error, setError] = useState("");
  const [submitted, setSubmitted] = useState(false);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const email = String(new FormData(event.currentTarget).get("email") || "");
    const nextError = validateEmail(email);
    if (nextError) {
      setError(nextError);
      return;
    }
    setError("");
    setSubmitted(true);
  }

  return (
    <AuthShell>
      <AuthCard>
        <AuthHeader
          title="Find your gate"
          description="Recovery will be available when the account reset service is connected."
        />
        {submitted ? (
          <div
            role="status"
            className="rounded border border-[rgba(118,170,152,0.35)] bg-[rgba(61,118,104,0.12)] p-4 text-sm leading-6 text-[var(--text-secondary)]"
          >
            If an account is associated with that email, recovery instructions will be on the way.
          </div>
        ) : (
          <form onSubmit={submit} noValidate>
            <label className="mb-5 block text-sm text-[var(--text-secondary)]">
              Email
              <input
                name="email"
                type="email"
                autoComplete="email"
                autoFocus
                className={fieldClass}
                aria-invalid={Boolean(error)}
              />
              {error && <FieldError id="email-error">{error}</FieldError>}
            </label>
            <button className="h-11 w-full rounded bg-[var(--jade-deep)] text-sm font-medium text-[var(--text-primary)] hover:bg-[var(--jade)]">
              Send recovery link
            </button>
          </form>
        )}
        <AuthLinks>
          <Link className="text-[var(--jade)] hover:text-[var(--text-primary)]" href="/login">
            Return to sign in
          </Link>
        </AuthLinks>
      </AuthCard>
    </AuthShell>
  );
}

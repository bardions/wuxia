"use client";

import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import { FormEvent, useState } from "react";
import { authErrorMessage } from "@/lib/auth/auth-errors";
import { validateEmail, validatePassword, validateUsername } from "@/lib/auth/auth-schema";
import { purgeUserDataCache } from "@/lib/purge-user-cache";
import {
  AuthCard,
  AuthHeader,
  AuthLinks,
  AuthShell,
  FieldError,
  fieldClass,
} from "./auth-shell";

export function RegisterForm() {
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const username = String(form.get("username") || "");
    const email = String(form.get("email") || "");
    const sectName = String(form.get("sect_name") || "").trim();
    const password = String(form.get("password") || "");
    const accepted = form.get("terms") === "on";

    const nextErrors = {
      username: validateUsername(username),
      email: validateEmail(email),
      sect_name: sectName && (sectName.length < 2 || sectName.length > 120) ? "Sect name must be between 2 and 120 characters." : undefined,
      password: validatePassword(password),
      terms: accepted ? undefined : "Accept the terms to continue.",
    };

    const cleanErrors = Object.fromEntries(
      Object.entries(nextErrors).filter(([, value]) => value)
    ) as Record<string, string>;

    setErrors(cleanErrors);
    setServerError("");
    if (Object.keys(cleanErrors).length) {
      return;
    }

    setPending(true);
    try {
      const response = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ username, email, password, sect_name: sectName || undefined }),
      });
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        const customMsg = payload?.message || payload?.error?.message;
        setServerError(customMsg || authErrorMessage(response.status));
        return;
      }
      await purgeUserDataCache();
      window.location.href = new URLSearchParams(window.location.search).get("next") || "/";
    } catch {
      setServerError("The gate cannot be reached right now. Check your connection and try again.");
    } finally {
      setPending(false);
    }
  }

  return (
    <AuthShell>
      <AuthCard>
        <AuthHeader title="Begin your chronicle" description="Give the keeper and your sect a name." />
        <form onSubmit={submit} noValidate>
          <label className="mb-4 block text-sm text-[var(--text-secondary)]">
            Keeper name
            <input
              name="username"
              autoComplete="nickname"
              className={fieldClass}
              aria-invalid={Boolean(errors.username)}
              aria-describedby={errors.username ? "username-error" : undefined}
            />
            {errors.username && <FieldError id="username-error">{errors.username}</FieldError>}
          </label>

          <label className="mb-4 block text-sm text-[var(--text-secondary)]">
            Sect name <span className="text-xs text-[var(--text-muted)]">(optional)</span>
            <input
              name="sect_name"
              placeholder="e.g. Azure Cloud Mist Sect"
              className={fieldClass}
              aria-invalid={Boolean(errors.sect_name)}
              aria-describedby={errors.sect_name ? "sect-name-error" : undefined}
            />
            {errors.sect_name && <FieldError id="sect-name-error">{errors.sect_name}</FieldError>}
          </label>

          <label className="mb-4 block text-sm text-[var(--text-secondary)]">
            Email
            <input
              name="email"
              type="email"
              autoComplete="email"
              className={fieldClass}
              aria-invalid={Boolean(errors.email)}
              aria-describedby={errors.email ? "email-error" : undefined}
            />
            {errors.email && <FieldError id="email-error">{errors.email}</FieldError>}
          </label>

          <label className="mb-4 block text-sm text-[var(--text-secondary)]">
            Password
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              className={fieldClass}
              aria-invalid={Boolean(errors.password)}
              aria-describedby={errors.password ? "password-help password-error" : "password-help"}
            />
            {errors.password && <FieldError id="password-error">{errors.password}</FieldError>}
            <span id="password-help" className="mt-1.5 block text-xs text-[var(--text-muted)]">At least 10 characters.</span>
          </label>

          <label className="mb-5 flex min-h-11 items-start gap-2 text-xs leading-5 text-[var(--text-secondary)]">
            <input
              name="terms"
              type="checkbox"
              className="mt-1 accent-[var(--jade)]"
              aria-invalid={Boolean(errors.terms)}
              aria-describedby={errors.terms ? "terms-error" : undefined}
            />
            <span>I accept the terms of service.</span>
          </label>
          {errors.terms && <FieldError id="terms-error">{errors.terms}</FieldError>}

          {serverError && (
            <p
              role="alert"
              className="mb-4 rounded border border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.14)] p-3 text-sm leading-5 text-[var(--cinnabar)]"
            >
              {serverError}
            </p>
          )}

          <button
            disabled={pending}
            className={buttonVariants({ className: "w-full" })}
          >
            {pending ? "Opening the gate..." : "Create account"}
          </button>
        </form>

        <AuthLinks>
          <span>Already have a sect? </span>
          <Link className="text-[var(--jade)] hover:text-[var(--text-primary)]" href="/login">
            Sign in
          </Link>
        </AuthLinks>
      </AuthCard>
    </AuthShell>
  );
}

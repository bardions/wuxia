"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { AuthCard, AuthHeader, AuthLinks, AuthShell, FieldError, fieldClass } from "./auth-shell";
import { authErrorMessage } from "@/lib/auth/auth-errors";
import { validateEmail, validatePassword } from "@/lib/auth/auth-schema";
import { getCsrfToken } from "@/lib/csrf";
import { purgeUserDataCache } from "@/lib/purge-user-cache";
import { getSafeReturnPath } from "@/lib/auth/return-path";

export function LoginForm() {
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email") || "");
    const password = String(form.get("password") || "");
    const nextErrors = { email: validateEmail(email), password: validatePassword(password) };
    const cleanErrors = Object.fromEntries(Object.entries(nextErrors).filter(([, value]) => value)) as Record<string, string>;
    setErrors(cleanErrors);
    setServerError("");
    if (Object.keys(cleanErrors).length) return;
    setPending(true);
    try {
      const csrfToken = getCsrfToken();
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: {
          "content-type": "application/json",
          ...(csrfToken ? { "x-csrf-token": csrfToken } : {}),
        },
        body: JSON.stringify({ email, password }),
      });
      if (!response.ok) { setServerError(authErrorMessage(response.status)); return; }
      await purgeUserDataCache();
      const next = new URLSearchParams(window.location.search).get("next");
      window.location.href = getSafeReturnPath(next, window.location.origin);
    } catch { setServerError("The gate cannot be reached right now. Check your connection and try again."); }
    finally { setPending(false); }
  }

  return <AuthShell><AuthCard><AuthHeader title="Enter your sect" description="Your chronicle is waiting." /><form onSubmit={submit} noValidate><label className="mb-4 block text-sm text-[var(--text-secondary)]">Email<input name="email" type="email" autoComplete="email" autoFocus aria-invalid={Boolean(errors.email)} aria-describedby={errors.email ? "email-error" : undefined} className={fieldClass} />{errors.email && <FieldError id="email-error">{errors.email}</FieldError>}</label><label className="mb-5 block text-sm text-[var(--text-secondary)]">Password<input name="password" type="password" autoComplete="current-password" aria-invalid={Boolean(errors.password)} aria-describedby={errors.password ? "password-error" : undefined} className={fieldClass} />{errors.password && <FieldError id="password-error">{errors.password}</FieldError>}</label>{serverError && <p role="alert" className="mb-4 rounded border border-[rgba(207,106,93,0.35)] bg-[rgba(145,69,63,0.14)] p-3 text-sm leading-5 text-[var(--cinnabar)]">{serverError}</p>}<button disabled={pending} className="h-11 w-full rounded bg-[var(--jade-deep)] text-sm font-medium text-[var(--text-primary)] transition-colors hover:bg-[var(--jade)] disabled:cursor-wait disabled:opacity-60">{pending ? "Entering..." : "Continue"}</button></form><AuthLinks><Link className="text-[var(--jade)] hover:text-[var(--text-primary)]" href="/forgot-password">Forgot password?</Link><span className="mx-2 text-[var(--text-muted)]">·</span><span>New here? </span><Link className="text-[var(--jade)] hover:text-[var(--text-primary)]" href="/register">Register</Link></AuthLinks></AuthCard></AuthShell>;
}
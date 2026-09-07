import Link from "next/link";
import { AuthCard, AuthHeader, AuthShell } from "./auth-shell";

export function SessionExpiredPanel({ nextPath }: { nextPath?: string }) {
  const loginPath = nextPath ? { pathname: "/login", query: { next: nextPath } } : { pathname: "/login" };

  return (
    <AuthShell>
      <AuthCard>
        <AuthHeader
          title="The gate closed"
          description="Your session expired. Sign in again to return to your sect."
        />
        <Link
          href={loginPath}
          className="flex h-11 w-full items-center justify-center rounded bg-[var(--jade-deep)] text-sm font-medium text-[var(--text-primary)] hover:bg-[var(--jade)]"
        >
          Sign in
        </Link>
        <p className="mt-5 text-center text-xs leading-5 text-[var(--text-muted)]">
          Your chronicle remains safely stored.
        </p>
      </AuthCard>
    </AuthShell>
  );
}

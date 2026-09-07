"use client";

import { useState } from "react";
import { SectionPage } from "@/components/section-page";
import { getCsrfToken } from "@/lib/csrf";

export default function SettingsPage() {
	const [pending, setPending] = useState(false);
	async function logout() {
		setPending(true);
		const csrfToken = getCsrfToken();
		await fetch("/api/auth/logout", {
			method: "POST",
			headers: csrfToken ? { "x-csrf-token": csrfToken } : undefined,
		});
		window.location.href = "/login";
	}
	return <><SectionPage kind="sect" eyebrow="The keeper's desk" title="Settings" description="Keep the archive comfortable to read and the account boundary clear." items={[{ label: "Appearance", value: "Dark mode first", detail: "The Living Sect palette is tuned for low-light reading." }, { label: "Notifications", value: "Canonical discoveries", detail: "Manage acknowledgement from the Notifications inbox.", href: "/notifications" }, { label: "Account", value: "Session protected", detail: "Authentication and sect ownership remain enforced by FastAPI." }]} /><div className="fixed bottom-6 right-6"><button onClick={logout} disabled={pending} className="h-11 rounded border border-[var(--cinnabar)] px-4 text-sm text-[var(--cinnabar)] hover:bg-[rgba(145,69,63,0.12)] disabled:opacity-50">{pending ? "Signing out..." : "Sign out"}</button></div></>;
}

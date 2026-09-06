import { SessionExpiredPanel } from "@/components/auth/session-expired-panel";

export default async function SessionExpiredPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const params = await searchParams;
  return <SessionExpiredPanel nextPath={params.next} />;
}

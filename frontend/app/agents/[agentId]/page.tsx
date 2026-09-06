import { AgentProfileScreen } from "@/components/agents/agent-profile-screen";

export default async function AgentProfilePage({ params }: { params: Promise<{ agentId: string }> }) {
  const { agentId } = await params;
  return <AgentProfileScreen agentId={agentId} />;
}

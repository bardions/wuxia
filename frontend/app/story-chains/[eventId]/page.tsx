import { StoryChainDetailScreen } from "@/components/story-chains/story-chain-screens";

export default async function StoryChainDetailPage({
  params,
}: {
  params: Promise<{ eventId: string }>;
}) {
  const { eventId } = await params;
  return <StoryChainDetailScreen eventId={eventId} />;
}

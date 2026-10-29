import type { RegionalLandmarkInfluence, WorldFeedItem } from "@/lib/types";

export function getDiplomacyViewModel({
  landmarks,
  worldFeed,
  selectedRegion,
  feedFilter,
}: {
  landmarks: RegionalLandmarkInfluence[];
  worldFeed: WorldFeedItem[];
  selectedRegion: string;
  feedFilter: string;
}) {
  const distinctRegions = Array.from(new Set(landmarks.map((landmark) => landmark.region_name).filter(Boolean)));
  const filteredLandmarks = landmarks.filter((landmark) =>
    selectedRegion === "all" || landmark.region_name === selectedRegion,
  );
  const filteredWorldFeed = feedFilter === "all"
    ? worldFeed
    : worldFeed.filter((item) => item.feed_type === feedFilter);

  return { distinctRegions, filteredLandmarks, filteredWorldFeed };
}
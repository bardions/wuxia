import type { ComponentType } from "react";
import {
  Bell,
  BookOpen,
  Compass,
  Handshake,
  History,
  Home,
  MessageSquare,
  Mountain,
  Sparkles,
  Swords,
  Users,
} from "lucide-react";
import type { MilestoneState } from "@/lib/early-game";

export interface NavItemConfig {
  href: string;
  label: string;
  icon: ComponentType<{ className?: string }>;
  badge?: number | string;
  highlight?: boolean;
}

const historyLayerEnabled = process.env.NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED === "true";

export function getCoreNavigationItems(
  milestoneState: MilestoneState,
  unreadCount: number,
): NavItemConfig[] {
  const fullCoreNavItems: NavItemConfig[] = [
    { href: "/", label: "Today", icon: Home },
    { href: "/chronicles", label: "Chronicles", icon: BookOpen },
    { href: "/decisions", label: "Decisions", icon: Swords, highlight: true },
    { href: "/sect", label: "Sect & Traditions", icon: Mountain },
    { href: "/sect/evolution", label: "Mastery Evolution", icon: Sparkles },
    { href: "/agents", label: "Disciples & Elders", icon: Users },
    ...(historyLayerEnabled ? [{ href: "/historical-sites", label: "Historical Sites", icon: Compass }] : []),
    { href: "/story-chains", label: "Story Threads", icon: Compass },
    { href: "/gossip", label: "Social & Gossip", icon: MessageSquare },
    {
      href: "/notifications",
      label: "Notifications",
      icon: Bell,
      badge: unreadCount > 0 ? unreadCount : undefined,
    },
  ];

  if (milestoneState.isFoundingComplete) {
    return fullCoreNavItems;
  }

  return [
    { href: "/", label: "Today", icon: Home },
    { href: "/agents", label: "People", icon: Users },
    ...(milestoneState.hasAnnalsUnlocked ? [{ href: "/archive", label: "Annals", icon: History }] : []),
    ...(milestoneState.hasDecisionsUnlocked ? [{ href: "/decisions", label: "Decisions", icon: Swords, highlight: true }] : []),
  ];
}

export function getRealmNavigationItems(): NavItemConfig[] {
  return [
    { href: "/diplomacy", label: "Diplomacy & Treaties", icon: Handshake },
    { href: "/archive", label: "Realm Archive", icon: History },
  ];
}

export function getMobileNavigationItems(milestoneState: MilestoneState): NavItemConfig[] {
  if (milestoneState.isFoundingComplete) {
    return [
      { href: "/", label: "Today", icon: Home },
      { href: "/chronicles", label: "Chronicle", icon: BookOpen },
      { href: "/sect", label: "Sect", icon: Mountain },
      { href: "/agents", label: "People", icon: Users },
      ...(historyLayerEnabled ? [{ href: "/historical-sites", label: "Sites", icon: Compass }] : []),
      ...(milestoneState.hasAnnalsUnlocked ? [{ href: "/archive", label: "Annals", icon: History }] : []),
    ];
  }

  return [
    { href: "/", label: "Today", icon: Home },
    { href: "/agents", label: "People", icon: Users },
    ...(milestoneState.hasAnnalsUnlocked ? [{ href: "/archive", label: "Annals", icon: History }] : []),
  ];
}
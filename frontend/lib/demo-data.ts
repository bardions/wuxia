import type {
  Agent,
  Chronicle,
  Event,
  Notification,
  Player,
  RegionalLandmarkInfluence,
  RelationshipHistoryEntry,
  SectEvolution,
  Treaty,
} from "./types";

export const demoPlayer: Player = {
  id: "demo-player",
  username: "Lantern Keeper",
  email: "keeper@wuxia.local",
  sects: [{
    id: "demo-sect",
    name: "The Quiet Mountain Sect",
    tier: "established",
    momentum_current: 72,
    momentum_cap: 100,
    identity_summary: { identity_name: "The Listening Tradition", stage: "tradition" },
    identity_trend: { direction: "rising", headline: "The sect is becoming known for patient scholarship.", stage: "tradition" },
  }],
};

export const demoChronicles: Chronicle[] = [{
  id: "demo-chronicle",
  event_id: "demo-event",
  sect_id: "demo-sect",
  narrative: "At dawn, Elder Ren found the western archive open to a page no hand had turned in forty years. By noon, three disciples had gathered around the same passage, each remembering a different line of the old teaching. The disagreement did not fracture the hall. It gave the sect a question worth carrying into the evening.",
  generated_at: "2026-09-06T08:00:00Z",
  event: { id: "demo-event", event_type: "discovery", severity: 0.74, occurred_at: "2026-09-06T06:40:00Z" },
}];

export const demoEvents: Event[] = [
  { id: "demo-event", event_type: "discovery", severity: 0.74, occurred_at: "2026-09-06T06:40:00Z", participants: [{ agent_id: "agent-1", role: "witness" }, { agent_id: "agent-2", role: "participant" }] },
  { id: "demo-event-2", event_type: "training", severity: 0.42, occurred_at: "2026-09-05T16:20:00Z", participants: [{ agent_id: "agent-1", role: "teacher" }] },
  { id: "demo-event-3", event_type: "relationship", severity: 0.58, occurred_at: "2026-09-05T10:15:00Z", participants: [{ agent_id: "agent-1", role: "source" }, { agent_id: "agent-2", role: "target" }] },
];

export const demoAgents: Agent[] = [
  { id: "agent-1", sect_id: "demo-sect", name: "Elder Ren", cultivation_stage: "Foundation", loyalty: 0.92, qi_affinity: 0.81, traits: [{ label: "Patient" }, { label: "Watchful" }, { label: "Severe" }], goals: [{ label: "Preserve the western archive", status: "active", summary: "Keep the old teaching available to the next generation." }] },
  { id: "agent-2", sect_id: "demo-sect", name: "Mei of the Reed Hall", cultivation_stage: "Breath Gathering", loyalty: 0.76, qi_affinity: 0.68, traits: [{ label: "Curious" }, { label: "Unyielding" }], goals: [{ label: "Understand the old teaching", status: "active" }] },
  { id: "agent-3", sect_id: "demo-sect", name: "Jun Wei", cultivation_stage: "Breath Gathering", loyalty: 0.64, qi_affinity: 0.59, traits: [{ label: "Quiet" }, { label: "Diligent" }], goals: [{ label: "Earn a place in the archive", status: "dormant" }] },
];

export const demoRelationships: RelationshipHistoryEntry[] = [{
  id: "relationship-event-1",
  sect_id: "demo-sect",
  source_agent_id: "agent-1",
  target_agent_id: "agent-2",
  relationship_event_id: "demo-event-3",
  interaction_kind: "teaching_exchange",
  score_before: 24,
  score_after: 42,
  delta: 18,
  old_type: "distant",
  new_type: "respectful",
  story_hook: "The archive question was discussed without agreement, but neither left the hall.",
  occurred_at: "2026-09-05T10:15:00Z",
}];

export const demoEvolution: SectEvolution = {
  sect_id: "demo-sect",
  mastery_states: [
    { kind: "scholar", score: 61, stage: "tradition", evolution_tier: "tradition", last_reinforced_at: "2026-09-06T06:40:00Z" },
    { kind: "defense", score: 42, stage: "rising", evolution_tier: "school", last_reinforced_at: "2026-09-05T16:20:00Z" },
    { kind: "diplomacy", score: 31, stage: "rising", evolution_tier: "lineage", last_reinforced_at: "2026-09-05T10:15:00Z" },
  ],
  identity_summary: { dominant_masteries: ["scholar"], composite_identity: null, stage: "tradition", identity_name: "The Listening Tradition", tradition_score: 61, support_masteries: ["defense", "diplomacy"], tradition_scores: { scholar: 61, defense: 42, diplomacy: 31 }, mastery_focus_tier: "tradition" },
  identity_trend: { direction: "rising", headline: "Patient scholarship is becoming visible across the sect.", source: "identity_event", stage: "tradition", latest_event_at: "2026-09-06T06:40:00Z" },
  recent_discoveries: [{ event_id: "demo-event", occurred_at: "2026-09-06T06:40:00Z", stage: "tradition", prior_stage: "school", discovery_type: "tradition", is_drift: false, mastery: "scholar", identity_name: "The Listening Tradition", tradition_score: 61, mastery_tier: "tradition", summary: "Repeated archive work and teaching have formed a recognizable tradition." }],
  recent_identity_events: [],
};

export const demoNotifications: Notification[] = [{
  event_id: "demo-event",
  sect_name: "The Quiet Mountain Sect",
  occurred_at: "2026-09-06T06:40:00Z",
  notification_kind: "discovery",
  headline: "A buried teaching has resurfaced",
  summary: "The western archive has drawn three disciples into a shared question.",
  unread: true,
}];

export const demoTreaties: Treaty[] = [
  {
    id: "treaty-1",
    kind: "trade_agreement",
    initiator_sect_id: "demo-sect",
    initiator_sect_name: "The Quiet Mountain Sect",
    target_sect_id: "rival-1",
    target_sect_name: "Azure Crane Pavilion",
    status: "active",
    proposed_at: "2026-09-01T08:00:00Z",
    expires_at: "2026-10-01T08:00:00Z",
    duration_days: 30,
    days_remaining: 17,
    shared_mastery: "scholar",
    trade_yield_bonus: 0.15,
    breach_penalty_score: 50,
    notes: "Mutual exchange of herbs and medicinal scrolls.",
  },
  {
    id: "treaty-2",
    kind: "non_aggression_pact",
    initiator_sect_id: "rival-2",
    initiator_sect_name: "Iron Lotus Sect",
    target_sect_id: "demo-sect",
    target_sect_name: "The Quiet Mountain Sect",
    status: "active",
    proposed_at: "2026-09-05T12:00:00Z",
    expires_at: "2026-10-05T12:00:00Z",
    duration_days: 30,
    days_remaining: 21,
    trade_yield_bonus: 0.0,
    breach_penalty_score: 60,
    notes: "Border truce along the Whispering Gorge.",
  },
  {
    id: "treaty-3",
    kind: "research_union",
    initiator_sect_id: "demo-sect",
    initiator_sect_name: "The Quiet Mountain Sect",
    target_sect_id: "rival-3",
    target_sect_name: "Viper Nest Pavilion",
    status: "fulfilled",
    proposed_at: "2026-08-01T08:00:00Z",
    expires_at: "2026-08-31T08:00:00Z",
    duration_days: 30,
    days_remaining: 0,
    shared_mastery: "alchemy",
    trade_yield_bonus: 0.0,
    breach_penalty_score: 50,
    notes: "Completed 30-day joint refinement of Sunfire Pills.",
  },
];

export const demoRegionalLandmarks: RegionalLandmarkInfluence[] = [
  {
    landmark_id: "landmark-1",
    landmark_name: "Jade Dragon Summit",
    region_name: "Northern Mist Plateau",
    dominant_affinity: "sword",
    status: "dominant",
    dominant_sect_name: "The Quiet Mountain Sect",
    dominant_sect_id: "demo-sect",
    sect_influence_shares: [
      { sect_name: "The Quiet Mountain Sect", sect_id: "demo-sect", share_percentage: 64.5, is_player: true },
      { sect_name: "Azure Crane Pavilion", sect_id: "rival-1", share_percentage: 23.5, is_player: false },
      { sect_name: "Iron Lotus Sect", sect_id: "rival-2", share_percentage: 12.0, is_player: false },
    ],
    prestige_gravity: 250.0,
  },
  {
    landmark_id: "landmark-2",
    landmark_name: "Phoenix Flame Cavern",
    region_name: "Southern Volcanic Range",
    dominant_affinity: "fire",
    status: "contested",
    dominant_sect_name: null,
    dominant_sect_id: null,
    sect_influence_shares: [
      { sect_name: "The Quiet Mountain Sect", sect_id: "demo-sect", share_percentage: 42.0, is_player: true },
      { sect_name: "Nine Suns Citadel", sect_id: "rival-4", share_percentage: 45.0, is_player: false },
      { sect_name: "Iron Lotus Sect", sect_id: "rival-2", share_percentage: 13.0, is_player: false },
    ],
    prestige_gravity: 400.0,
  },
  {
    landmark_id: "landmark-3",
    landmark_name: "Celestial Star Array",
    region_name: "Eastern Cloud Sea",
    dominant_affinity: "formation",
    status: "unclaimed",
    dominant_sect_name: null,
    dominant_sect_id: null,
    sect_influence_shares: [],
    prestige_gravity: 150.0,
  },
];

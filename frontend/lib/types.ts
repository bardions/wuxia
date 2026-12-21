export type Sect = {
  id: string;
  name: string;
  tier: string;
  sect_age?: number | null;
  founding_responses_completed?: number | null;
  prestige?: number | null;
  chronicle_day?: number;
  momentum_current: number;
  momentum_cap: number;
  identity_summary?: { identity_name?: string | null; stage?: string };
  identity_trend?: { direction?: string; headline?: string; stage?: string };
};

export type SectMasteryState = {
  kind: string;
  score: number;
  stage: string;
  evolution_tier: string;
  last_reinforced_at?: string | null;
};

export type SectEvolutionDiscovery = {
  event_id: string;
  occurred_at: string;
  stage: string;
  prior_stage?: string | null;
  discovery_type: string;
  is_drift: boolean;
  mastery?: string | null;
  composite_identity?: string | null;
  identity_name?: string | null;
  tradition_score: number;
  mastery_tier: string;
  prior_mastery_tier?: string | null;
  summary: string;
};

export type MemoryInterpretationCandidate = {
  key: "living_legacy" | "open_knowledge";
  score: number;
  supporting_event_ids: string[];
  contradicting_event_ids: string[];
  supporting_character_ids: string[];
  evidence_kinds: string[];
};

export type MemoryInterpretation = {
  concept_key: string;
  status: "none" | "single" | "contested";
  selected_key?: "living_legacy" | "open_knowledge" | null;
  candidates: MemoryInterpretationCandidate[];
  evaluated_at: string;
  schema_version: number;
};

export type SectEvolution = {
  sect_id: string;
  mastery_states: SectMasteryState[];
  identity_summary: {
    dominant_masteries: string[];
    composite_identity?: string | null;
    stage: string;
    identity_name?: string | null;
    tradition_score: number;
    support_masteries: string[];
    tradition_scores: Record<string, number>;
    mastery_focus_tier: string;
    memory_interpretation?: MemoryInterpretation | null;
  };
  identity_trend: {
    direction: string;
    headline: string;
    source: string;
    stage: string;
    latest_event_at?: string | null;
  };
  recent_discoveries: SectEvolutionDiscovery[];
  recent_identity_events: SectEvolutionDiscovery[];
};

export type Player = { id: string; username: string; email: string; arrival_letter_completed_at?: string | null; sects: Sect[] };

export type Chronicle = {
  id: string;
  event_id: string;
  sect_id: string;
  narrative: string;
  generation_mode?: string | null;
  used_fallback?: boolean | null;
  generated_at: string;
  event?: { id: string; event_type: string; severity: number; occurred_at: string } | null;
};

export type AgentJournalEntry = {
  agent_id: string;
  agent_name: string;
  text: string;
  linked_event_id?: string | null;
};

export type DailyChronicle = {
  id: string;
  sect_id: string;
  simulation_date: string;
  narrative: string;
  generation_mode: string;
  used_fallback: boolean;
  generated_at: string;
  journals: AgentJournalEntry[];
};

export type AgentMemory = {
  id: string;
  agent_id: string;
  summary: string;
  memory_type: string;
  importance: number;
  emotional_weight: number;
  event_id?: string | null;
  source_event_id?: string | null;
  simulation_date?: string | null;
  created_at: string;
};

export type EventConsequences = {
  event: Event;
  linked_events: Event[];
  relationships: RelationshipHistoryEntry[];
  memories: AgentMemory[];
  chronicles: Chronicle[];
  daily_chronicles?: { chronicle: DailyChronicle; source_event_ids: string[] }[];
  journals: AgentJournalEntry[];
  truncated: boolean;
};

export type Event = {
  id: string;
  sect_id?: string;
  event_type: string;
  severity: number;
  context?: Record<string, unknown>;
  occurred_at: string;
  stream_id?: string | null;
  simulation_date?: string | null;
  stream_version?: number | null;
  participants?: { agent_id: string; role: string }[];
};

export type StoryIssueThread = {
  thread_id: string;
  status: string;
  root_event_id: string;
  source_event_ids: string[];
  participant_ids: string[];
  unresolved_question?: string | null;
  unresolved_consequence_event_id?: string | null;
  latest_event_id: string;
  latest_event_type: string;
  occurred_at: string;
};

export type StoryIssueCharacterUpdate = {
  agent_id: string;
  source_event_id: string;
  occurred_at: string;
};

export type StoryIssue = {
  snapshot_id: string;
  policy_version: string;
  as_of_simulation_date?: string | null;
  main_story?: StoryIssueThread | null;
  secondary_stories: StoryIssueThread[];
  character_updates: StoryIssueCharacterUpdate[];
};

export type Agent = {
  id: string;
  sect_id?: string;
  name: string;
  cultivation_stage: string;
  loyalty: number;
  qi_affinity: number;
  traits?: Record<string, unknown>[];
  goals?: Record<string, unknown>[];
  created_at?: string;
};

export type AgentAttributeGrowth = {
  previous_value: number;
  gained_value: number;
  new_value: number;
  source_event_id: string;
  source_occurred_at: string;
  ruleset_version: string;
  research_focus?: ResearchFocus | null;
};

export const RESEARCH_FOCUS_OPTIONS = [
  { value: "archive_records", label: "Texts and records" },
  { value: "natural_observation", label: "Natural observation" },
  { value: "methods_and_practice", label: "Methods and practice" },
] as const;

export type ResearchFocus = (typeof RESEARCH_FOCUS_OPTIONS)[number]["value"];

export type AgentWisdom = {
  max_value: number;
  recent_changes: AgentAttributeGrowth[];
  history_truncated: boolean;
} & (
  | { status: "not_started"; value: null }
  | { status: "available"; value: number }
);

export type AgentDevelopment = {
  wisdom: AgentWisdom;
  discovery?: AgentWisdom;
  exploration?: AgentWisdom;
  survival?: AgentWisdom;
  perception?: AgentWisdom;
  strength?: AgentWisdom;
};

export type RelationshipHistoryEntry = {
  id: string;
  sect_id: string;
  source_agent_id: string;
  target_agent_id: string;
  relationship_event_id: string;
  interaction_kind: string;
  score_before: number;
  score_after: number;
  delta: number;
  old_type: string;
  new_type: string;
  story_hook: string;
  occurred_at: string;
  simulation_date?: string | null;
};

export type Notification = {
  notification_id?: string;
  event_id: string;
  sect_name: string;
  occurred_at: string;
  notification_kind: string;
  headline: string;
  summary: string;
  acknowledged_at?: string | null;
  dismissed_at?: string | null;
  unread: boolean;
};

export type NotificationsQuery = {
  page?: number;
  pageSize?: number;
  includeDismissed?: boolean;
};

export type NotificationSummary = {
  unread_count: number;
};

export type OperationalAlert = {
  code: string;
  severity: string;
  triggered: boolean;
  value: number;
  threshold: number;
  message: string;
};

export type OperationalDashboard = {
  metric_date: string;
  queue_pending: number;
  queue_oldest_pending_age_seconds: number;
  chronicle_success_rate: number;
  simulation_failures: number;
  p95_chronicle_latency_seconds: number;
  chronicle_open_rate: number;
  notification_interaction_rate: number;
  decision_completed_players?: number;
  return_after_consequence_players?: number;
  registration_players?: number;
  onboarding_completed_players?: number;
  daily_runs_enqueued_players?: number;
  action_submitted_players?: number;
  historical_sites_viewed_players?: number;
  expeditions_submitted_players?: number;
  expedition_results_viewed_players?: number;
  storyteller_fallbacks?: number;
  storyteller_failures?: number;
  chronicle_open_players?: number;
  worker_failure_ticks?: number;
  worker_failures?: number;
  registration_to_onboarding_rate?: number;
  onboarding_to_daily_run_rate?: number;
  action_to_chronicle_open_rate?: number;
  site_to_expedition_rate?: number;
  expedition_to_result_rate?: number;
  avg_time_to_first_chronicle_seconds?: number;
  daily_return_rate: number;
  d1_return_rate: number;
  d7_return_rate: number;
  alerts: OperationalAlert[];
};

export type ResearchTimingEffect = {
  ruleset_version: "wisdom_research_duration_v1";
  effect_enabled: boolean;
  effect_applied: boolean;
  researcher_id: string | null;
  wisdom_snapshot: number | null;
  wisdom_state: "recorded" | "missing" | "unassigned";
  base_duration_seconds: number;
  effective_duration_seconds: number;
  saved_duration_seconds: number;
  reduction_basis_points: number;
};

export type SectActionResult = {
  action_id?: string | null;
  research_timing_effect?: ResearchTimingEffect | null;
  sect_id: string;
  player_id: string;
  action: string;
  cost: number;
  momentum_before: number;
  momentum_after: number;
  qi_current: number;
  momentum_current: number;
  occurred_at: string;
  event_id?: string | null;
  target_agent_id?: string | null;
  acting_agent_id?: string | null;
  research_focus?: ResearchFocus | null;
  response_kind?: string | null;
  consequence?: string | null;
  what_changed?: string | null;
  who_changed?: string | null;
  why_it_matters?: string | null;
  what_happens_next?: string | null;
  actor_reaction?: string | null;
  witness_reaction?: string | null;
  social_pressure?: string | null;
  future_hook?: string | null;
  status?: string;
  timing_era?: string;
  expected_return_at?: string | null;
  completed_at?: string | null;
  relationship_event_id?: string | null;
  relationship_consequence?: string | null;
};

export type SectActionLifecycle = {
  research_timing_effect?: ResearchTimingEffect | null;
  id: string;
  sect_id: string;
  action: string;
  status: string;
  timing_era: string;
  submitted_at: string;
  expected_return_at: string;
  completed_at?: string | null;
  target_agent_id?: string | null;
  event_id?: string | null;
  consequence?: string | null;
};

export type HistoricalSite = {
  id: string;
  source_event_id: string;
  site_kind: string;
  source_subject_id: string;
  origin_family: string;
  region_id: string;
  origin_sect_id: string | null;
  visibility_scope: string;
  lifecycle_state: string;
  version: number;
  last_transition_event_id: string | null;
  has_resolution_profile: boolean;
  created_at: string;
};

export type HistoricalRoute = {
  id: string;
  site_id: string;
  route_version: number;
  base_duration_seconds: number;
  traversable: boolean;
  has_detection_fact?: boolean;
  created_at: string;
};

export type HistoricalRouteParticipantSnapshot = {
  agent_id: string;
  exploration_state: "missing" | "recorded";
  exploration_snapshot: number | null;
  effective_duration_seconds: number;
  familiar_before: boolean;
};

export type HistoricalRouteSnapshot = {
  ruleset_version: string;
  route_id: string;
  route_version: number;
  base_duration_seconds: number;
  group_policy: "slowest_traverser";
  scheduled_duration_seconds: number;
  saved_duration_seconds: number;
  scheduled_at: string;
  participants: HistoricalRouteParticipantSnapshot[];
};

export type HistoricalRouteExplorationGrowth = {
  agent_id: string;
  previous_value: number;
  gained_value: number;
  new_value: number;
};

export type HistoricalRoutePerceptionGrowth = {
  agent_id: string;
  previous_value: number;
  gained_value: number;
  new_value: number;
};

export type HistoricalRouteDetectionFact = {
  schema_version: 1;
  fact_type: "site_origin_record";
  source_event_id: string;
  subject_id: string;
  origin_family: "disaster" | "discovery" | "collapse" | "war" | "migration";
  source_facts: Record<string, string | boolean>;
} | {
  schema_version: 1;
  fact_type: "active_site_hazard";
  source_event_id: string;
  subject_id: string;
  site_id: string;
  source_facts: {
    hazard_type: "unstable_passage";
    active: true;
    perception_difficulty: number;
  };
};

type HistoricalRouteDetectionAttempt = {
  detector_agent_id: string;
  perception_state: "missing" | "recorded";
  perception_snapshot: number;
};

export type HistoricalRouteDetectionResult =
  | (HistoricalRouteDetectionAttempt & {
      status: "detected";
      detection_fact_id: string;
      detection_kind: "clue" | "hazard";
      detection_threshold: number;
      detection_fact?: HistoricalRouteDetectionFact;
      perception_growth?: HistoricalRoutePerceptionGrowth | null;
    })
  | (HistoricalRouteDetectionAttempt & {
      status: "missed";
    })
  | (HistoricalRouteDetectionAttempt & {
      status: "known";
      detection_fact_id: string;
      detection_kind: "clue" | "hazard";
      detection_fact?: HistoricalRouteDetectionFact;
    });

export type HistoricalRouteTraversalResult = {
  status: "completed" | "blocked" | "awaiting_response" | "withdrawn";
  route_id: string;
  route_version: number;
  site_id: string;
  site_source_event_id: string;
  actual_traverser_ids: string[];
  novel_traverser_ids: string[];
  known_traverser_ids: string[];
  exploration_growth: HistoricalRouteExplorationGrowth[];
  scheduled_duration_seconds: number;
  saved_duration_seconds: number;
  blockers: string[];
  detection?: HistoricalRouteDetectionResult | null;
  survival_exposure?: SurvivalExposure | null;
};

export type SafeRetreatResult = {
  exposure_id: string;
  submission_id: string;
  response: "safe_retreat";
  outcome: "success" | "failure";
  exposure_state: "active" | "withdrawn";
  passage_status: "awaiting_response" | "withdrawn";
  responder_agent_id: string;
  survival_snapshot: number;
  survival_state: "missing" | "recorded";
  preparation: 0;
  preparation_provenance: "missing_producer";
  retreat_difficulty: number;
  hazard_source_event_id: string;
  event_id: string;
  survival_growth: HistoricalRouteExplorationGrowth | null;
  ruleset_version: string;
  responded_at: string;
};

export type SurvivalExposure = {
  id: string;
  state: "active" | "withdrawn";
  hazard_source_event_id: string;
  retreat_difficulty: number;
  roster: string[];
  preparation: 0;
  preparation_provenance: "missing_producer";
  response: SafeRetreatResult | null;
};

export type HistoricalExpedition = {
  id: string;
  site_id: string;
  sect_id: string;
  leader_agent_id: string;
  member_agent_ids: string[];
  recovery_agent_id?: string | null;
  strategy: "split" | "grouped";
  status: string;
  resolution_status: string;
  submitted_at: string;
  outcome: Record<string, unknown> | null;
  resolution_event_id: string | null;
  discovery_event_ids: string[];
  resolution_blockers: string[];
  resolved_at: string | null;
  route_id?: string | null;
  route_version?: number | null;
  detector_agent_id?: string | null;
  route_snapshot?: HistoricalRouteSnapshot | null;
  traversal_status?: "pending" | "completed" | "failed" | "blocked" | "awaiting_response" | "withdrawn" | null;
  traversal_expected_return_at?: string | null;
  traversal_resolved_at?: string | null;
  traversal_result?: HistoricalRouteTraversalResult | null;
  traversal_blockers?: string[];
  traversal_event_id?: string | null;
  traversal_completed_at?: string | null;
};

export type SectActionPreview = {
  sect_id: string;
  action: string;
  cost: number | null;
  momentum_before: number;
  momentum_after: number | null;
  can_execute: boolean;
  blocking_reason?: string | null;
  timing_era: string;
  estimated_return_at?: string | null;
  expected_outcomes: string[];
  risks: string[];
  impacted_factions: string[];
};

export type SectCulture = {
  sect_id: string;
  culture_slug: string;
  locale: string;
  display_name: string;
  theme: string;
};

export type Treaty = {
  id: string;
  kind: "non_aggression_pact" | "trade_agreement" | "research_union" | "defensive_alliance";
  initiator_sect_id: string;
  initiator_sect_name: string;
  target_sect_id: string;
  target_sect_name: string;
  status: "proposed" | "active" | "fulfilled" | "breached" | "expired";
  proposed_at: string;
  expires_at: string;
  duration_days: number;
  days_remaining: number;
  shared_mastery?: string | null;
  trade_yield_bonus: number;
  breach_penalty_score: number;
  notes: string;
};

export type RegionalLandmarkInfluence = {
  landmark_id: string;
  landmark_name: string;
  region_name: string;
  dominant_affinity: string;
  status: "dominant" | "contested" | "unclaimed";
  dominant_sect_name?: string | null;
  dominant_sect_id?: string | null;
  sect_influence_shares: {
    sect_name: string;
    sect_id: string;
    share_percentage: number;
    is_player: boolean;
  }[];
  prestige_gravity: number;
};

export type SectHistoricalRecord = {
  sect_id: string;
  sect_name: string;
  tier: string;
  accumulated_prestige: number;
  dominant_masteries: string[];
  active_traditions: string[];
  landmarks_controlled: number;
  tournaments_won: number;
  ruins_conquered: number;
  treaties_fulfilled: number;
  feuds_won: number;
  historical_title: string;
  seasonal_legacy_summary: string;
};

export type SeasonalRealmSnapshot = {
  id: string;
  year: number;
  season: "spring" | "summer" | "autumn" | "winter";
  sect_records: SectHistoricalRecord[];
  landmark_influence_maps: RegionalLandmarkInfluence[];
  major_milestone_headlines: string[];
  realm_chronicle: string;
  created_at: string;
};

export type HistoricalEpochSummary = {
  start_year: number;
  end_year: number;
  total_snapshots: number;
  dominant_realm_sects: string[];
  total_tournaments_held: number;
  total_ruins_conquered: number;
  epoch_narrative: string;
};

export type RivalSectRelation = {
  rival_id: string;
  rival_name: string;
  tier: string;
  doctrine: string;
  disposition: "allied" | "neutral" | "competitive" | "hostile";
  relation_score: number;
  trust_score: number;
  trade_openness: number;
  espionage_pressure: number;
  competition_focus: number;
  martial_pressure: number;
  last_contact_at?: string | null;
  latest_event_headline?: string | null;
  latest_event_summary?: string | null;
};

export type WorldFeedItem = {
  id: string;
  feed_type: "discovery" | "rival_move" | "landmark_contest" | "treaty_update" | "rumor";
  title: string;
  summary: string;
  provenance_event_id?: string | null;
  provenance_system: string;
  occurred_at: string;
  suggested_action?: string | null;
  suggested_action_target?: string | null;
};

export type RecallReference = {
  event_id: string;
  event_type: string;
  headline: string;
  occurred_at: string;
  significance: string;
};

export type PublicSectDossier = {
  sect_id: string;
  sect_name: string;
  tier: string;
  specialization: string;
  historical_title: string | null;
  identity_name: string | null;
  tradition_stage: string | null;
  accumulated_prestige: number | null;
  dominant_masteries: string[];
  active_traditions: string[];
  active_treaties_count: number;
  landmarks_controlled_count: number;
  ruins_conquered_count: number;
  tournaments_won_count: number;
  feuds_won_count: number;
  legacy_milestones: string[];
  alliance_rivalry_summary: string;
  world_reputation_summary: string;
  long_horizon_recall_references: RecallReference[];
};

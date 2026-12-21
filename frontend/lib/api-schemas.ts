import { z } from "zod";

const PhysicalChallengeResultFields = z.object({
  id: z.string(), challenge_id: z.string(), challenge_name: z.string(),
  performer_agent_id: z.string(),
  strength_snapshot: z.number().int().min(0).max(100),
  strength_state: z.enum(["missing", "recorded"]),
  base_force: z.number().int(), required_force: z.number().int(),
  achieved_force: z.number().int().min(50).max(100), strength_effect: z.number().int().min(0).max(50),
  outcome: z.enum(["success", "failure"]), event_id: z.string(), completed_at: z.string(),
  momentum_cost: z.number(), momentum_before: z.number(), momentum_after: z.number().min(0),
  growth: z.object({
    agent_id: z.string(), previous_value: z.number().int(), gained_value: z.number().int(),
    new_value: z.number().int().max(100),
  }).nullable(),
  growth_status: z.enum(["earned", "challenge_failed", "daily_limit_reached", "attribute_cap"]).optional(),
  simulation_date: z.string().optional(),
});
export const PhysicalChallengeResultSchema = z.discriminatedUnion("ruleset_version", [
  PhysicalChallengeResultFields.extend({
    ruleset_version: z.literal("physical_weighted_form_v1"),
  }),
  PhysicalChallengeResultFields.extend({
    ruleset_version: z.literal("physical_weighted_form_v2"),
    simulation_date: z.string(),
    growth_qualified: z.boolean(),
    prior_growth_event_id: z.string().nullable(),
    growth_status: z.enum(["earned", "challenge_failed", "daily_limit_reached", "attribute_cap"]),
  }),
  PhysicalChallengeResultFields.extend({
    ruleset_version: z.literal("physical_weighted_form_v3"),
    simulation_date: z.string(),
    growth_qualified: z.literal(true),
    prior_growth_event_id: z.null(),
    growth_status: z.enum(["earned", "challenge_failed", "attribute_cap"]),
  }),
]);
export const PhysicalChallengesSchema = z.object({
  enabled: z.boolean(), history_truncated: z.boolean(),
  challenges: z.array(z.object({
    id: z.string(), name: z.string(), base_force: z.number().int(),
    required_force: z.number().int(), momentum_cost: z.number(), ruleset_version: z.string(),
  })),
  recent_results: z.array(PhysicalChallengeResultSchema),
});
import type {
  AgentJournalEntry,
  AgentMemory,
  AgentDevelopment,
  Chronicle,
  DailyChronicle,
  Event,
  EventConsequences,
  HistoricalExpedition,
  HistoricalRouteDetectionResult,
  HistoricalRouteExplorationGrowth,
  HistoricalRouteParticipantSnapshot,
  HistoricalRoutePerceptionGrowth,
  HistoricalRouteSnapshot,
  HistoricalRouteTraversalResult,
  HistoricalRoute,
  HistoricalSite,
  Player,
  RelationshipHistoryEntry,
  Sect,
  SectActionLifecycle,
  SectActionPreview,
  SectActionResult,
  StoryIssue,
} from "./types";

const identifier = z.string().min(1);
const timestamp = z.string().datetime({ offset: true });
const finiteNumber = z.number().finite();

export const SectSchema: z.ZodType<Sect> = z.object({
  id: identifier,
  name: z.string(),
  tier: z.string(),
  sect_age: finiteNumber.nullable().optional(),
  founding_responses_completed: z.number().int().nonnegative().nullable().optional(),
  prestige: finiteNumber.nullable().optional(),
  chronicle_day: finiteNumber.optional(),
  momentum_current: finiteNumber,
  momentum_cap: finiteNumber,
  identity_summary: z.object({
    identity_name: z.string().nullable().optional(),
    stage: z.string().optional(),
  }).passthrough().optional(),
  identity_trend: z.object({
    direction: z.string().optional(),
    headline: z.string().optional(),
    stage: z.string().optional(),
  }).passthrough().optional(),
}).passthrough();

export const PlayerSchema: z.ZodType<Player> = z.object({
  id: identifier,
  username: z.string(),
  email: z.string(),
  arrival_letter_completed_at: timestamp.nullable().optional(),
  sects: z.array(SectSchema),
}).passthrough();

const EventParticipantSchema = z.object({
  agent_id: identifier,
  role: z.string(),
}).passthrough();

export const EventSchema: z.ZodType<Event> = z.object({
  id: identifier,
  sect_id: identifier.optional(),
  event_type: z.string(),
  severity: finiteNumber,
  context: z.record(z.unknown()).optional(),
  occurred_at: timestamp,
  stream_id: identifier.nullable().optional(),
  simulation_date: z.string().nullable().optional(),
  stream_version: z.number().int().nullable().optional(),
  participants: z.array(EventParticipantSchema).optional(),
}).passthrough();

const AgentJournalEntrySchema: z.ZodType<AgentJournalEntry> = z.object({
  agent_id: identifier,
  agent_name: z.string(),
  text: z.string(),
  linked_event_id: identifier.nullable().optional(),
}).passthrough();

const RelationshipHistoryEntrySchema: z.ZodType<RelationshipHistoryEntry> = z.object({
  id: identifier,
  sect_id: identifier,
  source_agent_id: identifier,
  target_agent_id: identifier,
  relationship_event_id: identifier,
  interaction_kind: z.string(),
  score_before: finiteNumber,
  score_after: finiteNumber,
  delta: finiteNumber,
  old_type: z.string(),
  new_type: z.string(),
  story_hook: z.string(),
  occurred_at: timestamp,
  simulation_date: z.string().nullable().optional(),
}).passthrough();

const ChronicleEventSchema = z.object({
  id: identifier,
  event_type: z.string(),
  severity: finiteNumber,
  occurred_at: timestamp,
}).passthrough();

const ChronicleSchema: z.ZodType<Chronicle> = z.object({
  id: identifier,
  event_id: identifier,
  sect_id: identifier,
  narrative: z.string(),
  generation_mode: z.string().nullable().optional(),
  used_fallback: z.boolean().nullable().optional(),
  generated_at: timestamp,
  event: ChronicleEventSchema.nullable().optional(),
}).passthrough();

const DailyChronicleSchema: z.ZodType<DailyChronicle> = z.object({
  id: identifier,
  sect_id: identifier,
  simulation_date: z.string(),
  narrative: z.string(),
  generation_mode: z.string(),
  used_fallback: z.boolean(),
  generated_at: timestamp,
  journals: z.array(AgentJournalEntrySchema),
}).passthrough();

const AgentMemorySchema: z.ZodType<AgentMemory> = z.object({
  id: identifier,
  agent_id: identifier,
  summary: z.string(),
  memory_type: z.string(),
  importance: finiteNumber,
  emotional_weight: finiteNumber,
  event_id: identifier.nullable().optional(),
  source_event_id: identifier.nullable().optional(),
  simulation_date: z.string().nullable().optional(),
  created_at: timestamp,
}).passthrough();

const AgentAttributeGrowthSchema = z.object({
  previous_value: z.number().int().min(0).max(99),
  gained_value: z.number().int().positive(),
  new_value: z.number().int().min(1).max(100),
  source_event_id: identifier,
  source_occurred_at: timestamp,
  ruleset_version: z.string().min(1),
  research_focus: z.enum([
    "archive_records",
    "natural_observation",
    "methods_and_practice",
  ]).nullable().optional(),
}).strict().refine(
  (growth) => growth.new_value === growth.previous_value + growth.gained_value,
  { message: "Growth new_value must equal previous_value plus gained_value.", path: ["new_value"] },
);

const AgentWisdomBaseSchema = z.object({
  max_value: z.literal(100),
  recent_changes: z.array(AgentAttributeGrowthSchema),
  history_truncated: z.boolean(),
}).strict();

const AgentAttributeStatusSchema = z.discriminatedUnion("status", [
    AgentWisdomBaseSchema.extend({
      status: z.literal("not_started"),
      value: z.null(),
    }),
    AgentWisdomBaseSchema.extend({
      status: z.literal("available"),
      value: z.number().int().min(0).max(100),
    }),
  ]);

export const AgentDevelopmentSchema: z.ZodType<AgentDevelopment> = z.object({
  wisdom: AgentAttributeStatusSchema,
  discovery: AgentAttributeStatusSchema.optional(),
  exploration: AgentAttributeStatusSchema.optional(),
  survival: AgentAttributeStatusSchema.optional(),
  perception: AgentAttributeStatusSchema.optional(),
  strength: AgentAttributeStatusSchema.optional(),
}).strict();

export const EventConsequencesSchema: z.ZodType<EventConsequences> = z.object({
  event: EventSchema,
  linked_events: z.array(EventSchema),
  relationships: z.array(RelationshipHistoryEntrySchema),
  memories: z.array(AgentMemorySchema),
  chronicles: z.array(ChronicleSchema),
  daily_chronicles: z.array(z.object({
    chronicle: DailyChronicleSchema,
    source_event_ids: z.array(identifier),
  }).passthrough()).optional(),
  journals: z.array(AgentJournalEntrySchema),
  truncated: z.boolean(),
}).passthrough();

const StoryIssueThreadSchema = z.object({
  thread_id: identifier,
  status: z.string(),
  root_event_id: identifier,
  source_event_ids: z.array(identifier),
  participant_ids: z.array(identifier),
  unresolved_question: z.string().nullable().optional(),
  unresolved_consequence_event_id: identifier.nullable().optional(),
  latest_event_id: identifier,
  latest_event_type: z.string(),
  occurred_at: timestamp,
}).passthrough();

export const StoryIssueSchema: z.ZodType<StoryIssue> = z.object({
  snapshot_id: identifier,
  policy_version: z.string(),
  as_of_simulation_date: z.string().nullable().optional(),
  main_story: StoryIssueThreadSchema.nullable().optional(),
  secondary_stories: z.array(StoryIssueThreadSchema),
  character_updates: z.array(z.object({
    agent_id: identifier,
    source_event_id: identifier,
    occurred_at: timestamp,
  }).passthrough()),
}).passthrough();

export const SectActionPreviewSchema: z.ZodType<SectActionPreview> = z.object({
  sect_id: identifier,
  action: z.string(),
  cost: finiteNumber.nullable(),
  momentum_before: finiteNumber,
  momentum_after: finiteNumber.nullable(),
  can_execute: z.boolean(),
  blocking_reason: z.string().nullable().optional(),
  timing_era: z.string(),
  estimated_return_at: timestamp.nullable().optional(),
  expected_outcomes: z.array(z.string()),
  risks: z.array(z.string()),
  impacted_factions: z.array(z.string()),
}).passthrough();

export const ResearchTimingEffectSchema = z.object({
  ruleset_version: z.literal("wisdom_research_duration_v1"),
  effect_enabled: z.boolean(),
  effect_applied: z.boolean(),
  researcher_id: z.string().uuid().nullable(),
  wisdom_snapshot: z.number().int().min(0).max(100).nullable(),
  wisdom_state: z.enum(["recorded", "missing", "unassigned"]),
  base_duration_seconds: z.number().int().min(900).max(43200),
  effective_duration_seconds: z.number().int().positive(),
  saved_duration_seconds: z.number().int().nonnegative(),
  reduction_basis_points: z.number().int().min(0).max(500),
}).strict().superRefine((effect, ctx) => {
  const recorded = effect.wisdom_state === "recorded";
  const unassigned = effect.wisdom_state === "unassigned";
  const reduction = effect.effect_enabled ? (effect.wisdom_snapshot ?? 0) * 5 : 0;
  const wisdomForDuration = effect.effect_enabled ? effect.wisdom_snapshot ?? 0 : 0;
  const duration = Math.floor(
    (effect.base_duration_seconds * (2000 - wisdomForDuration) + 1999) / 2000,
  );
  if (
    recorded !== (effect.wisdom_snapshot !== null) ||
    unassigned !== (effect.researcher_id === null) ||
    effect.reduction_basis_points !== reduction ||
    effect.effective_duration_seconds !== duration ||
    effect.saved_duration_seconds !== effect.base_duration_seconds - duration ||
    effect.effect_applied !== (duration < effect.base_duration_seconds)
  ) {
    ctx.addIssue({ code: z.ZodIssueCode.custom, message: "Inconsistent research timing evidence" });
  }
});

export const SectActionResultSchema: z.ZodType<SectActionResult> = z.object({
  action_id: identifier.nullable().optional(),
  research_timing_effect: ResearchTimingEffectSchema.nullable().optional(),
  sect_id: identifier,
  player_id: identifier,
  action: z.string(),
  cost: finiteNumber,
  momentum_before: finiteNumber,
  momentum_after: finiteNumber,
  qi_current: finiteNumber,
  momentum_current: finiteNumber,
  occurred_at: timestamp,
  event_id: identifier.nullable().optional(),
  target_agent_id: identifier.nullable().optional(),
  acting_agent_id: identifier.nullable().optional(),
  research_focus: z.enum([
    "archive_records",
    "natural_observation",
    "methods_and_practice",
  ]).nullable().optional(),
  response_kind: z.string().nullable().optional(),
  consequence: z.string().nullable().optional(),
  what_changed: z.string().nullable().optional(),
  who_changed: z.string().nullable().optional(),
  why_it_matters: z.string().nullable().optional(),
  what_happens_next: z.string().nullable().optional(),
  actor_reaction: z.string().nullable().optional(),
  witness_reaction: z.string().nullable().optional(),
  social_pressure: z.string().nullable().optional(),
  future_hook: z.string().nullable().optional(),
  status: z.string().optional(),
  timing_era: z.string().optional(),
  expected_return_at: timestamp.nullable().optional(),
  completed_at: timestamp.nullable().optional(),
  relationship_event_id: identifier.nullable().optional(),
  relationship_consequence: z.string().nullable().optional(),
}).passthrough().superRefine((result, ctx) => {
  if (result.research_timing_effect && (
    result.action !== "research" ||
    result.research_timing_effect.researcher_id !== (result.acting_agent_id ?? null)
  )) {
    ctx.addIssue({ code: z.ZodIssueCode.custom, message: "Research timing actor does not match the action" });
  }
});

export const SectActionLifecycleSchema: z.ZodType<SectActionLifecycle> = z.object({
  research_timing_effect: ResearchTimingEffectSchema.nullable().optional(),
  id: identifier,
  sect_id: identifier,
  action: z.string(),
  status: z.string(),
  timing_era: z.string(),
  submitted_at: timestamp,
  expected_return_at: timestamp,
  completed_at: timestamp.nullable().optional(),
  target_agent_id: identifier.nullable().optional(),
  event_id: identifier.nullable().optional(),
  consequence: z.string().nullable().optional(),
}).passthrough().superRefine((action, ctx) => {
  const effect = action.research_timing_effect;
  if (!effect) return;
  if (action.action !== "research" || effect.researcher_id !== (action.acting_agent_id ?? null)) {
    ctx.addIssue({ code: z.ZodIssueCode.custom, message: "Research timing actor does not match the lifecycle action" });
  }
  const expected = new Date(action.submitted_at).getTime() + effect.effective_duration_seconds * 1000;
  if (!Number.isFinite(expected) || new Date(action.expected_return_at).getTime() !== expected) {
    ctx.addIssue({ code: z.ZodIssueCode.custom, message: "Research timing does not match the lifecycle deadline" });
  }
});

export const HistoricalSiteSchema: z.ZodType<HistoricalSite> = z.object({
  id: identifier,
  source_event_id: identifier,
  site_kind: z.string(),
  source_subject_id: identifier,
  origin_family: z.string(),
  region_id: identifier,
  origin_sect_id: identifier.nullable(),
  visibility_scope: z.string(),
  lifecycle_state: z.string(),
  version: z.number().int(),
  last_transition_event_id: identifier.nullable(),
  has_resolution_profile: z.boolean(),
  created_at: timestamp,
}).passthrough();

export const HistoricalRouteSchema: z.ZodType<HistoricalRoute> = z.object({
  id: identifier,
  site_id: identifier,
  route_version: z.number().int().positive(),
  base_duration_seconds: z.number().int().positive(),
  traversable: z.boolean(),
  has_detection_fact: z.boolean().optional(),
  created_at: timestamp,
}).strict();

const HistoricalRouteParticipantSnapshotSchema: z.ZodType<HistoricalRouteParticipantSnapshot> = z.object({
  agent_id: identifier,
  exploration_state: z.enum(["missing", "recorded"]),
  exploration_snapshot: z.number().int().min(0).max(100).nullable(),
  effective_duration_seconds: z.number().int().nonnegative(),
  familiar_before: z.boolean(),
}).strict();

const HistoricalRouteSnapshotSchema: z.ZodType<HistoricalRouteSnapshot> = z.object({
  ruleset_version: z.string().min(1),
  route_id: identifier,
  route_version: z.number().int().positive(),
  base_duration_seconds: z.number().int().positive(),
  group_policy: z.literal("slowest_traverser"),
  scheduled_duration_seconds: z.number().int().positive(),
  saved_duration_seconds: z.number().int().nonnegative(),
  scheduled_at: timestamp,
  participants: z.array(HistoricalRouteParticipantSnapshotSchema),
}).passthrough();

const HistoricalRouteExplorationGrowthSchema: z.ZodType<HistoricalRouteExplorationGrowth> = z.object({
  agent_id: identifier,
  previous_value: z.number().int().min(0).max(100),
  gained_value: z.number().int().positive(),
  new_value: z.number().int().min(0).max(100),
}).strict();

const HistoricalRoutePerceptionGrowthSchema: z.ZodType<HistoricalRoutePerceptionGrowth> = z.object({
  agent_id: identifier,
  previous_value: z.number().int().min(0).max(100),
  gained_value: z.number().int().positive(),
  new_value: z.number().int().min(0).max(100),
}).strict();

const HistoricalRouteDetectionFactSchema = z.discriminatedUnion("fact_type", [z.object({
  schema_version: z.literal(1),
  fact_type: z.literal("site_origin_record"),
  source_event_id: identifier,
  subject_id: identifier,
  origin_family: z.enum(["disaster", "discovery", "collapse", "war", "migration"]),
  source_facts: z.record(z.union([z.string(), z.boolean()])),
}).strict(), z.object({
  schema_version: z.literal(1),
  fact_type: z.literal("active_site_hazard"),
  source_event_id: identifier,
  subject_id: identifier,
  site_id: identifier,
  source_facts: z.object({
    hazard_type: z.literal("unstable_passage"),
    active: z.literal(true),
    perception_difficulty: z.number().int().min(0).max(100),
  }).strict(),
}).strict()]);

const HistoricalRouteDetectionResultSchema: z.ZodType<HistoricalRouteDetectionResult> =
  z.discriminatedUnion("status", [
    z.object({
      status: z.literal("detected"),
      detector_agent_id: identifier,
      perception_state: z.enum(["missing", "recorded"]),
      perception_snapshot: z.number().int().min(0).max(100),
      detection_fact_id: identifier,
      detection_kind: z.enum(["clue", "hazard"]),
      detection_threshold: z.number().int().min(0).max(100),
      detection_fact: HistoricalRouteDetectionFactSchema.optional(),
      perception_growth: HistoricalRoutePerceptionGrowthSchema.nullable().optional(),
    }).strict(),
    z.object({
      status: z.literal("missed"),
      detector_agent_id: identifier,
      perception_state: z.enum(["missing", "recorded"]),
      perception_snapshot: z.number().int().min(0).max(100),
    }).strict(),
    z.object({
      status: z.literal("known"),
      detector_agent_id: identifier,
      perception_state: z.enum(["missing", "recorded"]),
      perception_snapshot: z.number().int().min(0).max(100),
      detection_fact_id: identifier,
      detection_kind: z.enum(["clue", "hazard"]),
      detection_fact: HistoricalRouteDetectionFactSchema.optional(),
    }).strict(),
  ]);

export const SafeRetreatResultSchema = z.object({
  exposure_id: identifier,
  submission_id: identifier,
  response: z.literal("safe_retreat"),
  outcome: z.enum(["success", "failure"]),
  exposure_state: z.enum(["active", "withdrawn"]),
  passage_status: z.enum(["awaiting_response", "withdrawn"]),
  responder_agent_id: identifier,
  survival_snapshot: z.number().int().min(0).max(100),
  survival_state: z.enum(["missing", "recorded"]),
  preparation: z.literal(0),
  preparation_provenance: z.literal("missing_producer"),
  retreat_difficulty: z.number().int().min(0).max(100),
  hazard_source_event_id: identifier,
  event_id: identifier,
  survival_growth: HistoricalRouteExplorationGrowthSchema.nullable(),
  ruleset_version: z.string(),
  responded_at: timestamp,
}).strict();

const SurvivalExposureSchema = z.object({
  id: identifier,
  state: z.enum(["active", "withdrawn"]),
  hazard_source_event_id: identifier,
  retreat_difficulty: z.number().int().min(0).max(100),
  roster: z.array(identifier),
  preparation: z.literal(0),
  preparation_provenance: z.literal("missing_producer"),
  response: SafeRetreatResultSchema.nullable(),
}).strict();

const HistoricalRouteTraversalResultSchema: z.ZodType<HistoricalRouteTraversalResult> = z.object({
  status: z.enum(["completed", "blocked", "awaiting_response", "withdrawn"]),
  route_id: identifier,
  route_version: z.number().int().positive(),
  site_id: identifier,
  site_source_event_id: identifier,
  actual_traverser_ids: z.array(identifier),
  novel_traverser_ids: z.array(identifier),
  known_traverser_ids: z.array(identifier),
  exploration_growth: z.array(HistoricalRouteExplorationGrowthSchema),
  scheduled_duration_seconds: z.number().int().positive(),
  saved_duration_seconds: z.number().int().nonnegative(),
  blockers: z.array(z.string()),
  detection: HistoricalRouteDetectionResultSchema.nullable().optional(),
  survival_exposure: SurvivalExposureSchema.nullable().optional(),
}).passthrough();

export const HistoricalExpeditionSchema: z.ZodType<HistoricalExpedition> = z.object({
  id: identifier,
  site_id: identifier,
  sect_id: identifier,
  leader_agent_id: identifier,
  member_agent_ids: z.array(identifier),
  recovery_agent_id: identifier.nullable().optional(),
  strategy: z.enum(["split", "grouped"]),
  status: z.string(),
  resolution_status: z.string(),
  submitted_at: timestamp,
  outcome: z.record(z.unknown()).nullable(),
  resolution_event_id: identifier.nullable(),
  discovery_event_ids: z.array(identifier),
  resolution_blockers: z.array(z.string()),
  resolved_at: timestamp.nullable(),
  route_id: identifier.nullable().optional(),
  route_version: z.number().int().positive().nullable().optional(),
  detector_agent_id: identifier.nullable().optional(),
  route_snapshot: HistoricalRouteSnapshotSchema.nullable().optional(),
  traversal_status: z.enum(["pending", "completed", "failed", "blocked", "awaiting_response", "withdrawn"]).nullable().optional(),
  traversal_expected_return_at: timestamp.nullable().optional(),
  traversal_resolved_at: timestamp.nullable().optional(),
  traversal_result: HistoricalRouteTraversalResultSchema.nullable().optional(),
  traversal_blockers: z.array(z.string()).optional(),
  traversal_event_id: identifier.nullable().optional(),
  traversal_completed_at: timestamp.nullable().optional(),
}).passthrough();

export class ApiContractError extends Error {
  constructor(resource: string, issues: string[]) {
    super(`Invalid ${resource} response: ${issues.slice(0, 5).join("; ")}`);
    this.name = "ApiContractError";
  }
}

export function parseApiPayload<T>(schema: z.ZodType<T>, payload: unknown, resource: string): T {
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    const issues = parsed.error.issues.map((issue) => {
      const path = issue.path.length > 0 ? issue.path.join(".") : "response";
      return `${path}: ${issue.message}`;
    });
    throw new ApiContractError(resource, issues);
  }
  return parsed.data;
}
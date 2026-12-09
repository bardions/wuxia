import { z } from "zod";
import type {
  AgentJournalEntry,
  AgentMemory,
  AgentDevelopment,
  Chronicle,
  DailyChronicle,
  Event,
  EventConsequences,
  HistoricalExpedition,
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
  sect_age: finiteNumber.optional(),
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
  previous_value: z.number().int().min(0).max(100),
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
}).passthrough();

export const AgentDevelopmentSchema: z.ZodType<AgentDevelopment> = z.object({
  wisdom: z.object({
    status: z.enum(["not_started", "available"]),
    value: z.number().int().min(0).max(100).nullable(),
    max_value: z.literal(100),
    recent_changes: z.array(AgentAttributeGrowthSchema),
    history_truncated: z.boolean(),
  }).passthrough(),
}).passthrough();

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

export const SectActionResultSchema: z.ZodType<SectActionResult> = z.object({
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
}).passthrough();

export const SectActionLifecycleSchema: z.ZodType<SectActionLifecycle> = z.object({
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
}).passthrough();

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

export const HistoricalExpeditionSchema: z.ZodType<HistoricalExpedition> = z.object({
  id: identifier,
  site_id: identifier,
  sect_id: identifier,
  leader_agent_id: identifier,
  member_agent_ids: z.array(identifier),
  strategy: z.enum(["split", "grouped"]),
  status: z.string(),
  resolution_status: z.string(),
  submitted_at: timestamp,
  outcome: z.record(z.unknown()).nullable(),
  resolution_event_id: identifier.nullable(),
  discovery_event_ids: z.array(identifier),
  resolution_blockers: z.array(z.string()),
  resolved_at: timestamp.nullable(),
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
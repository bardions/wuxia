import { expect, test } from "@playwright/test";
import { z } from "zod";
import { demoChronicles, demoEvents, demoPlayer, demoRelationships } from "../../lib/demo-data";
import {
  ApiContractError,
  EventConsequencesSchema,
  EventSchema,
  HistoricalExpeditionSchema,
  HistoricalRouteSchema,
  HistoricalSiteSchema,
  PhysicalChallengeResultSchema,
  PlayerSchema,
  SectActionLifecycleSchema,
  SectActionPreviewSchema,
  SectActionResultSchema,
  parseApiPayload,
} from "../../lib/api-schemas";

test("F11 demo fixtures satisfy the Player, Event, and consequence contracts", () => {
  expect(parseApiPayload(PlayerSchema, demoPlayer, "Player demo fixture")).toEqual(demoPlayer);
  expect(parseApiPayload(z.array(EventSchema), demoEvents, "Event demo fixtures")).toEqual(demoEvents);

  const firstEvent = demoEvents[0];
  const consequences = {
    event: firstEvent,
    linked_events: [],
    relationships: demoRelationships.filter((item) => item.relationship_event_id === firstEvent.id),
    memories: [],
    chronicles: demoChronicles.filter((item) => item.event_id === firstEvent.id),
    daily_chronicles: [],
    journals: [],
    truncated: false,
  };
  expect(parseApiPayload(EventConsequencesSchema, consequences, "Event consequences demo fixture")).toEqual(consequences);
  expect(parseApiPayload(z.array(EventSchema), demoEvents, "Event demo fixtures")[0].context?.response_options).toBeDefined();
});

test("F11 action and historical resource schemas accept their nullable wire fields", () => {
  const preview = {
    sect_id: "sect-1",
    action: "train_disciple",
    cost: 10,
    momentum_before: 72,
    momentum_after: 62,
    can_execute: true,
    blocking_reason: null,
    timing_era: "early_sect",
    estimated_return_at: null,
    expected_outcomes: [],
    risks: [],
    impacted_factions: [],
  };
  expect(parseApiPayload(SectActionPreviewSchema, preview, "Sect action preview")).toEqual(preview);

  const result = {
    sect_id: "sect-1",
    player_id: "player-1",
    action: "train_disciple",
    cost: 10,
    momentum_before: 72,
    momentum_after: 62,
    qi_current: 0,
    momentum_current: 62,
    occurred_at: "2026-10-29T08:00:00Z",
    event_id: null,
    target_agent_id: null,
    acting_agent_id: null,
    response_kind: null,
    status: "committed",
    timing_era: "early_sect",
    expected_return_at: null,
    completed_at: null,
    relationship_event_id: null,
    relationship_consequence: null,
  };
  expect(parseApiPayload(SectActionResultSchema, result, "Sect action result")).toEqual(result);

  const lifecycle = {
    id: "action-1",
    sect_id: "sect-1",
    action: "expedition",
    status: "committed",
    timing_era: "early_sect",
    submitted_at: "2026-10-29T08:00:00Z",
    expected_return_at: "2026-10-29T08:30:00Z",
    completed_at: null,
    target_agent_id: null,
    event_id: null,
    consequence: null,
  };
  expect(parseApiPayload(SectActionLifecycleSchema, lifecycle, "Action lifecycle")).toEqual(lifecycle);

  const site = {
    id: "site-1",
    source_event_id: "event-1",
    site_kind: "archive_ruin",
    source_subject_id: "subject-1",
    origin_family: "discovery",
    region_id: "region-1",
    origin_sect_id: null,
    visibility_scope: "private",
    lifecycle_state: "ruined",
    version: 1,
    last_transition_event_id: null,
    has_resolution_profile: true,
    created_at: "2026-10-29T08:00:00Z",
  };
  expect(parseApiPayload(HistoricalSiteSchema, site, "Historical site")).toEqual(site);

  const route = {
    id: "route-1",
    site_id: "site-1",
    route_version: 1,
    base_duration_seconds: 900,
    traversable: true,
    created_at: "2026-10-29T08:00:00Z",
  };
  expect(parseApiPayload(HistoricalRouteSchema, route, "Exploration route")).toEqual(route);

  const expedition = {
    id: "expedition-1",
    site_id: "site-1",
    sect_id: "sect-1",
    leader_agent_id: "agent-1",
    member_agent_ids: ["agent-1"],
    strategy: "grouped",
    status: "submitted",
    resolution_status: "pending",
    submitted_at: "2026-10-29T08:00:00Z",
    outcome: null,
    resolution_event_id: null,
    discovery_event_ids: [],
    resolution_blockers: [],
    resolved_at: null,
  };
  expect(parseApiPayload(HistoricalExpeditionSchema, expedition, "Historical expedition")).toEqual(expedition);

  const traversal = {
    ...expedition,
    route_id: route.id,
    route_version: route.route_version,
    route_snapshot: {
      ruleset_version: "exploration_route_traversal_v1",
      route_id: route.id,
      route_version: route.route_version,
      base_duration_seconds: 900,
      group_policy: "slowest_traverser",
      scheduled_duration_seconds: 900,
      saved_duration_seconds: 0,
      scheduled_at: "2026-10-29T08:00:00Z",
      participants: [{
        agent_id: "agent-1",
        exploration_state: "missing",
        exploration_snapshot: null,
        effective_duration_seconds: 900,
        familiar_before: false,
      }],
    },
    traversal_status: "pending",
    traversal_expected_return_at: "2026-10-29T08:15:00Z",
    traversal_resolved_at: null,
    traversal_result: null,
    traversal_blockers: [],
    traversal_event_id: null,
    traversal_completed_at: null,
  };
  expect(parseApiPayload(HistoricalExpeditionSchema, traversal, "Historical expedition")).toEqual(traversal);
  expect(() => parseApiPayload(
    HistoricalExpeditionSchema,
    { ...traversal, route_snapshot: { scheduled_duration_seconds: 900 } },
    "Historical expedition",
  )).toThrow(ApiContractError);

  const completedTraversal = {
    ...traversal,
    traversal_status: "completed",
    traversal_result: {
      status: "completed",
      route_id: route.id,
      route_version: route.route_version,
      site_id: "site-1",
      site_source_event_id: "source-event-1",
      actual_traverser_ids: ["agent-1"],
      novel_traverser_ids: ["agent-1"],
      known_traverser_ids: [],
      exploration_growth: [{
        agent_id: "agent-1",
        previous_value: 0,
        gained_value: 1,
        new_value: 1,
      }],
      detection: {
        status: "detected",
        detector_agent_id: "agent-1",
        perception_state: "recorded",
        perception_snapshot: 50,
        detection_fact_id: "fact-1",
        detection_kind: "clue",
        detection_threshold: 50,
        detection_fact: {
          schema_version: 1,
          fact_type: "site_origin_record",
          source_event_id: "source-event-1",
          subject_id: "subject-1",
          origin_family: "collapse",
          source_facts: { collapse_state: "committed", terminal: true },
        },
        perception_growth: {
          agent_id: "agent-1",
          previous_value: 50,
          gained_value: 1,
          new_value: 51,
        },
      },
      scheduled_duration_seconds: 900,
      saved_duration_seconds: 0,
      blockers: [],
    },
  };
  expect(parseApiPayload(HistoricalExpeditionSchema, completedTraversal, "Historical expedition"))
    .toEqual(completedTraversal);
  const hazardTraversal = {
    ...completedTraversal,
    traversal_result: {
      ...completedTraversal.traversal_result,
      detection: {
        ...completedTraversal.traversal_result.detection,
        detection_kind: "hazard",
        detection_fact: {
          schema_version: 1,
          fact_type: "active_site_hazard",
          source_event_id: "hazard-source-1",
          subject_id: "subject-1",
          site_id: "site-1",
          source_facts: {
            hazard_type: "unstable_passage",
            active: true,
            perception_difficulty: 50,
          },
        },
      },
    },
  };
  expect(parseApiPayload(HistoricalExpeditionSchema, hazardTraversal, "Historical hazard expedition"))
    .toEqual(hazardTraversal);
  expect(() => parseApiPayload(HistoricalExpeditionSchema, {
    ...hazardTraversal,
    traversal_result: {
      ...hazardTraversal.traversal_result,
      detection: {
        ...hazardTraversal.traversal_result.detection,
        detection_fact: {
          ...hazardTraversal.traversal_result.detection.detection_fact,
          source_facts: { hazard_type: "unstable_passage", active: false, perception_difficulty: 50 },
        },
      },
    },
  }, "Historical hazard expedition")).toThrow(ApiContractError);
  expect(() => parseApiPayload(
    HistoricalExpeditionSchema,
    {
      ...completedTraversal,
      traversal_result: {
        ...completedTraversal.traversal_result,
        detection: {
          status: "missed",
          detector_agent_id: "agent-1",
          perception_state: "recorded",
          perception_snapshot: 49,
          detection_fact: completedTraversal.traversal_result.detection.detection_fact,
        },
      },
    },
    "Historical expedition",
  )).toThrow(ApiContractError);
  expect(() => parseApiPayload(
    HistoricalExpeditionSchema,
    {
      ...completedTraversal,
      traversal_result: {
        ...completedTraversal.traversal_result,
        detection: {
          ...completedTraversal.traversal_result.detection,
          detection_threshold: undefined,
        },
      },
    },
    "Historical expedition",
  )).toThrow(ApiContractError);
});

test("F11 reports malformed successful payloads as sanitized contract errors", () => {
  expect(() => parseApiPayload(PlayerSchema, { id: "player-1", sects: "bad" }, "Player"))
    .toThrow(ApiContractError);
  expect(() => parseApiPayload(EventSchema, { id: "event-1", event_type: 3 }, "Event"))
    .toThrow("Invalid Event response");
});

test("physical challenge v2/v3 preserve their committed qualification contracts", () => {
  const result = {
    id: "run-1", challenge_id: "weighted_form_foundation", challenge_name: "Foundation",
    performer_agent_id: "agent-1", ruleset_version: "physical_weighted_form_v2",
    strength_snapshot: 1, strength_state: "recorded", base_force: 50, required_force: 50,
    achieved_force: 50, strength_effect: 0, outcome: "success", event_id: "event-1",
    completed_at: "2026-12-29T00:00:00Z", simulation_date: "2026-12-29",
    momentum_cost: 30, momentum_before: 70, momentum_after: 40, growth: null,
    growth_status: "daily_limit_reached", growth_qualified: false,
    prior_growth_event_id: "prior-event",
  };
  expect(parseApiPayload(PhysicalChallengeResultSchema, result, "Physical challenge")).toEqual(result);
  for (const field of ["growth_status", "growth_qualified", "prior_growth_event_id", "simulation_date"]) {
    const incomplete = Object.fromEntries(Object.entries(result).filter(([key]) => key !== field));
    expect(() => parseApiPayload(PhysicalChallengeResultSchema, incomplete, "Physical challenge"))
      .toThrow(ApiContractError);
  }
  const v3 = {
    ...result,
    ruleset_version: "physical_weighted_form_v3",
    growth_status: "earned",
    growth_qualified: true,
    prior_growth_event_id: null,
  };
  expect(parseApiPayload(PhysicalChallengeResultSchema, v3, "Physical challenge")).toEqual(v3);
  expect(() => parseApiPayload(
    PhysicalChallengeResultSchema,
    { ...v3, growth_status: "daily_limit_reached" },
    "Physical challenge",
  )).toThrow(ApiContractError);
});

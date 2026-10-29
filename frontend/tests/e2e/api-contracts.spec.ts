import { expect, test } from "@playwright/test";
import { z } from "zod";
import { demoChronicles, demoEvents, demoPlayer, demoRelationships } from "../../lib/demo-data";
import {
  ApiContractError,
  EventConsequencesSchema,
  EventSchema,
  HistoricalExpeditionSchema,
  HistoricalSiteSchema,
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
});

test("F11 reports malformed successful payloads as sanitized contract errors", () => {
  expect(() => parseApiPayload(PlayerSchema, { id: "player-1", sects: "bad" }, "Player"))
    .toThrow(ApiContractError);
  expect(() => parseApiPayload(EventSchema, { id: "event-1", event_type: 3 }, "Event"))
    .toThrow("Invalid Event response");
});

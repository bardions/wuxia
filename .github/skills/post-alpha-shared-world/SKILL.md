---
name: post-alpha-shared-world
description: "Use for post-alpha Wuxia product and systems design involving player-to-player sect interaction, PvP-flavored conflict, sect recognition, shared-world retention, diplomacy, espionage, prestige contests, and culture-safe presentation rules."
---

# Post-Alpha Shared World Skill

Use this skill when the task is to design, review, or sequence Wuxia's post-alpha shared-world expansion.

## When to use
- define player-to-player sect interaction
- design PvP-flavored conflict without breaking deterministic simulation
- expand diplomacy, trade, espionage, or prestige contests into player-owned counterparties
- connect sect evolution and mastery recognition to outside public pressure
- review culture-pack implications for shared-world systems

## Required behavior
1. Keep all interaction grounded in canonical events, agents, relationships, memories, goals, and chronicles.
2. Treat PvP as a sect-history generator, not a detached combat ladder.
3. Preserve the rule that culture packs and locale only affect presentation.
4. Require shared canonical cultivation-level ids across all cultures.
5. Make retention reasoning explicit: players return because they care what happened between sects, not only inside one sect.
6. Prefer expansions of existing systems over parallel multiplayer subsystems.
7. Use low-token evidence rounds: start from the world-interaction architecture doc plus one owning system file before widening.
8. Define feud outcomes deterministically through a canonical resolution model with `public_win`, `public_loss`, `truce`, and `long_feud` states, including prestige delta, public recognition delta, elder/disciple progression chance, and recruit-tier projection.
9. Keep all win-state rewards tied to mission progression and public influence, not to deleting rival sects or inventing a separate combat ladder.
10. For historical sites and ruins, require an approved canonical history event as the site's cause. Expeditions may discover, visit, investigate, or recover evidence from existing sites, but must never generate sites as a side effect.
11. Treat ruin discovery, site state, artifact recovery, and knowledge interpretation as separate canonical facts/projections. Evidence requires a persisted site, explicit participant roles, deterministic outcome, and replay-safe event materialization; never infer it from chronicle prose.
12. Follow the per-family source predicate matrix and private-by-default evidence visibility in `docs/architecture/historical-sites-discoveries-and-expeditions.md`: only qualifying canonical history events create sites, expeditions never spawn them, and players select eligible rosters while the server validates ownership. Verify actual producer fields before enabling a family; keep unsupported handlers disabled until structured facts and positive/near-miss/replay tests exist. Similar event types and prose do not establish site provenance.
13. Keep mobile PWA offline behavior read-only: never queue expedition/site mutations or cache sect-private evidence, fragments, artifact records, or interpretations.
14. Before adding offline site reads, audit the current service-worker cache: user-scoped player/agent/relationship GETs share an origin-wide cache. Require cache partitioning or logout/account-switch purge and prove private responses cannot cross accounts.
15. The archive-fire projection consumer in `src/wuxia/application/historical_site_projection.py` runs from `WorkerPlane.run_outbox_once`. It validates the structured payload, projects through the predicate, and persists idempotently in the caller-owned transaction. Keep malformed rows retryable/dead-letterable; valid nonqualifying impacts publish without a site.
16. `WorldHistoryService.record_archive_fire` is an explicit, owner-validated command that appends linked `WorldDisasterOccurred` and `ArchiveDestroyed` events with outbox rows through the existing event store. It has no route/scheduler caller. Preserve explicit `public_exposure` evidence for non-private visibility; do not invent an automatic disaster trigger.
17. Authenticated read-only `GET /api/v1/sects/{sect_id}/historical-sites` returns the owner's private sites plus regional/world-visible sites after sect authorization. Keep it online-only and outside service-worker caching; this endpoint does not imply expedition eligibility or mutation support.
18. Expedition submissions now persist explicit leader/roster/strategy inputs for visible `ruin` sites with ownership validation and player-scoped idempotency. A `202` receipt is only `submitted/pending`; never describe it as started/resolved, call the ruin resolver, or apply rewards until canonical resolver inputs and materialization are implemented.
19. An optional explicit site profile is now stored in `historical_sites.resolution_profile` (`2026_10_14_0034`); NULL legacy profiles stay unresolved. The API's `has_resolution_profile` is not full resolver readiness, and the archive-fire command has no caller that supplies profiles automatically. Agent resolver inputs and profile-authoring provenance remain blockers.
20. Clean treaty expiry is materialized by `fulfill_due_treaties` as one deterministic `treaty_fulfilled` event/outbox row per signatory in the worker transaction. Profile counts may consume only these completion events; proposals and treaty status rows alone are not completed diplomacy evidence.
21. Default-off route detection supports qualifying canonical origin clues and explicitly active `unstable_passage` hazards, not inferred hazards. `SiteOriginEventProducer.record_site_hazard` records `historical_site.hazard_recorded` plus outbox for an existing same-sect site with exact subject/site/region/owner/visibility and source-authored `perception_difficulty`; it has no automatic caller. Source-kind choice is not difficulty authority. Missing/inactive/mismatched sources fail closed; valid sources permit rostered attempts. Preserve accepted legacy snapshot replay and keep detection distinct from Survival mitigation. Follow the canonical historical-sites document; PostgreSQL/rollout acceptance remains separate.

## Guardrails

Sprint 24's user-authorized local SafeRetreat contract extends the existing
explicit hazard producer and route traversal owner; it does not add another
hazard system or automatic caller. Independent optional retreat difficulty,
immutable roster/Survival inputs and missing preparation0 provenance drive a
single atomic explicit responder response. Successful retreat permanently
withdraws the passage; failure leaves it unresolved. Only first-success
responder/source growth qualifies. Flags stay default off and local verification
does not approve balance/staging/player/release gates. Follow the canonical
historical-sites contract and preserve Perception/legacy snapshot behavior.
- No separate arcade PvP mode detached from sect simulation.
- No culture-specific mechanics or balance rules.
- No AI-generated gameplay state.
- No direct identity selection replacing emergent sect evolution.

## Validation checklist
- Does the design stay event-first and replay-safe?
- Does PvP create agent, relationship, memory, and chronicle consequences?
- Do culture packs stay presentation-only?
- Are canonical cultivation/progression ids preserved beneath localization?
- Does the design strengthen shared-world retention rather than only competitive optimization?

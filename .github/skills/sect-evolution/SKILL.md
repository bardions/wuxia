---
name: sect-evolution
description: "Use for emergent mastery design, hidden affinity thresholds, and long-term sect identity progression without manual class selection."
---

# Sect Evolution Skill

Use this skill when the task is to define or review emergent sect masteries.

## When to use
- design mastery families derived from repeated behavior
- tune hidden affinity thresholds or decay
- review discovery moments in chronicles or UI
- ensure mastery remains reversible in practice
- design composite identities that emerge from two or more compatible masteries

## Required behavior
1. Treat sect evolution as a behavior-memory system, not a class picker.
2. Derive masteries from repeated decisions and history.
3. Keep the reveal grounded in canonical events and existing state.
4. Preserve deterministic behavior and exact provenance.
5. Keep the system flexible so players can pivot over time.
6. Allow compatible masteries to combine only when sustained evidence supports the blend.
7. Use low-token investigation rounds: read the architecture note plus one owning implementation file before widening.
8. For emergent identity work, prefer `sect_evolution_service.py` and `domain/sect/models.py` before API or UI surfaces.
9. For frontend evolution work, read `docs/architecture/frontend-sect-evolution-ux.md` and use `frontend/components/sect-evolution/` as the owning surface.
10. Treat `SECT_DNA_DIMENSIONS` as the canonical 21-dimension vector: 7 weapons, 8 elements, and 6 disciplines. Preserve legacy compatibility tracks without counting them as DNA dimensions.
11. Feed daily latent-affinity evidence through the existing simulation-to-`SectEvolutionScoringService` path; do not create a parallel persistence or scheduler loop.
12. For hall discovery, require both the configured DNA threshold and a canonical milestone event; persist the hall projection and suppress duplicate discoveries by stable hall key.
13. Form schools only from sustained history of an already discovered hall; require the configured repeated-event threshold and preserve hall provenance.
14. Form traditions only from sustained school history; preserve both school and hall provenance and suppress duplicate tradition keys.
15. For composite refinement, keep the identity anchored to active pair support, reinforce the relevant school history while the pair remains sustained, and materialize `composite_drift` on public fade-out rather than silently mutating the active identity.
16. For public recognition reinforcement, treat recognition-heavy events as a long-horizon pressure layer: they increase school/tradition persistence while a routine simulation pass slowly decays the same signal when visibility fades.
17. For feud resolution, model a `public_win` as a prestige-and-mission-progression event: recognition delta rises, elder/disciple progression chances improve, and recruit prestige tier increases without inventing a manual class path or hidden economy.
18. Treat feud losses as retaliation hooks and historical shame, not a destruction mechanic: the rival persists and the future rivalry chain continues.
19. For history interpretation, use the bounded deterministic ledger in `domain/sect/evidence.py` and the existing `evolution_identity_summary` JSON projection; do not create a parallel scheduler, table, or progression loop for the prototype.
20. Derive evidence only from canonical event identity/type, allowlisted structured event context, participant identity/role, and source-linked materialized memory hooks. Never infer evidence from chronicle prose, summaries, free-form context, or AI output.
20a. Explicit event producers must send `evidence_types` as a JSON array of at most 8 exact `EvidenceKind` values; qualifiers must be lowercase identifier tokens of at most 40 characters, and participant roles, memory types, and finite memory importance must satisfy their domain contracts.
20e. Sect Evolution profile v1 is a partial read projection, not a new subsystem. Research completion counts distinct `KNOWLEDGE/research` evidence with `INITIATOR` provenance. `relationship_profile.mentorship_density` counts only reciprocal, same-event `MENTOR`/`DISCIPLE` rows where both agents and the source event belong to the sect. `discovery_profile.discoveries_made` counts only allowlisted non-drift `system=sect_evolution` transitions at discovered/established stage, bounded to the latest 256, with type/stage breakdown and projection/root event IDs. Generic discovery/arrival events do not count. Archive inspection, exploration, persisted scars, and rediscovery stay unavailable until canonical producers exist. Expose digest/as-of/source scope; list unsupported fields unavailable, never zero-fill. The profile is not gameplay/resolver authority.
20f. Diplomacy metrics require canonical treaty fulfillment/breach events with stable IDs and ownership provenance. The current pure treaty lifecycle result and persisted status/timestamp are not enough; do not count treaties from ORM status or seasonal snapshots.
20b. Check actual production producer usage before claiming a tag is live. Scheduled research emits knowledge evidence only when an explicitly assigned, sect-owned agent is persisted as the event `INITIATOR`; generic `DISCOVERY` alone is not knowledge evidence.
20c. Do not credit a scheduled research/expedition `TARGET` as its actor. Research uses the optional `acting_agent_id`; expedition evidence remains unwired until actor and outcome provenance are explicit.
20d. The ruins evaluator is currently a pure domain prototype with no production persistence, canonical creation source, selection API, or worker caller. Do not invent ruin provenance/visibility or player-versus-server team assignment; settle those contracts first. Then require a canonical `ExpeditionOutcome` with `success=true`, non-empty `artifacts_acquired`, structured artifact UUIDs, and persisted `INITIATOR` before emitting knowledge evidence. Generic scheduled completion and chronicle summaries do not qualify.
21. Preserve stable evidence IDs, sorted idempotent merges, the projection bound, and legacy JSON defaults. Keep canonical event history authoritative.
21a. Persist evidence-only projections atomically with the canonical source event at its owning lifecycle boundary; do not rerun mastery scoring or decay just to record provenance.
22. Preserve independently supported interpretation candidates as contested with their support/contradiction provenance. Do not select a winner using prose or automatically create gameplay effects, schisms, or PvP consequences.
23. Before adding new evidence kinds or interpretation concepts, test counterfactual histories with equal final capability totals and explicit replay/serialization behavior.
24. Render Memory candidates only from `identity_summary.memory_interpretation`; link the returned canonical event/character UUIDs, distinguish missing legacy data from `none`, and preserve `contested` without choosing a winner.
25. Follow `docs/architecture/historical-sites-discoveries-and-expeditions.md` for site/discovery work: canonical historical events create persistent sites; expeditions only act on existing sites and never create them.
26. Do not wire ruin knowledge evidence until the site source/visibility and roster assignment contracts are defined and persisted. Require canonical leader attribution plus successful outcome and recovered artifact UUIDs.

## Guardrails
- No explicit class selection.
- No irreversible mastery locks.
- No new economy or hidden progression loop.
- No unsupported narrative causality.
- No evidence extracted from prose or model output.
- No interpretation winner chosen when multiple candidates remain independently supported.
- No manual combo selection for composite identities.
- No UI inference of schools, lineages, elder contributions, or discovery causes absent from the canonical read model.
- For Memory interpretation UI, consume `identity_summary.memory_interpretation` from the owner-scoped evolution endpoint; use its source UUIDs and preserve contested/absent states without inferring causes from prose or mastery totals.

## Validation checklist
- Does the mastery emerge from repeated behavior?
- Can the sect pivot through later choices?
- Is the effect expressed through existing events, memories, relationships, or chronicles?
- Does the system stay deterministic and auditable?
- Does the UI link visible identity claims to canonical discovery events or clearly show the projection as unavailable?
- Does the daily simulation consume deterministic agent affinity evidence and persist it through `evolution_mastery_states`?
- Does each hall unlock have canonical milestone provenance and remain unavailable to manual selection?
- Does each school emerge from repeated hall history rather than a player-selected school option?
- Does each tradition emerge from repeated school history with canonical provenance?
- Can every interpretation be traced to canonical event and participant/memory provenance, with replay-stable projection state?
- Do competing supported readings remain contested without silently mutating gameplay state?
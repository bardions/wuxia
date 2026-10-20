# Emergent Sect Identity

This design extends the existing sect evolution system instead of adding a separate identity subsystem. Identity is never selected manually. It emerges from the same deterministic signals already used by sect evolution: disciple behavior, elder ambitions, traditions reinforced by memory and story chains, player-facing decisions expressed through goals and actions, and canonical event history.

## 1. Tradition Scores

- Tradition scores are derived from existing mastery state, not stored in a new progression loop.
- Each mastery receives a visible derived tradition score built from:
  - current mastery score
  - recency of reinforcement
  - stage bonus
  - short-term reinforcement bonus
  - opposition penalty from rival traditions
- Composite identities derive a composite tradition score from:
  - lower of the two supporting tradition scores
  - balance bonus when both are close
  - pair reinforcement bonus
  - pair stage bonus

## 2. Growth Formulas

- Growth continues to come from existing sect evolution signals:
  - disciple and elder goals
  - memory hooks
  - story-chain steps
  - canonical conflict, promotion, friendship, betrayal, and challenge history
- Alpha formulas:
  - mastery tradition score = mastery score + recency bonus + stage bonus + reinforcement bonus - opposition penalty
  - composite tradition score = min(supporting traditions) + balance bonus + pair reinforcement bonus + pair stage bonus
- Existing decay remains the base decay system. Identity changes through mastery decay and counter-pressure, not a second decay loop.

## 3. Discovery Events

- Existing discovery events remain:
  - `mastery`
  - `mastery_drift`
  - `composite`
  - `composite_drift`
- New identity-level events added:
  - `identity`
  - `identity_drift`
- Identity events materialize only on meaningful transitions:
  - discovered threshold reached
  - established threshold reached
  - public identity changed
  - prior discovered identity drifted below public recognition

## 4. Sect Evolution Rules

- Dominant traditions are ranked from derived tradition scores.
- Composite identity can become active only when the top two traditions are both at least strong.
- Composite identity wins only when it meaningfully exceeds the best single-tradition identity.
- While the composite remains active, it reinforces the supporting school signal so the identity feels historically sticky rather than purely cosmetic.
- If the support pattern fades or a newer identity emerges, the system emits canonical `composite_drift` events and the public label recedes without creating a separate progression loop.
- Long-term public recognition now reinforces school and tradition persistence through repeated recognition-oriented events, while routine simulation passes apply a slow historical drift that erodes the same signal when attention fades.
- Mastery identity remains reversible and can be displaced by later history.
- Public naming requires discovered or established stage.

## 5. Identity Naming Rules

- Composite names stay curated and deterministic.
- Single-tradition names use stable generic labels:
  - Sword Tradition
  - Fire Tradition
  - Beast Tradition
  - Shadow Tradition
  - Scholarly Tradition
  - Diplomatic Tradition
  - Alchemical Tradition
  - Defensive Tradition
- Alpha does not synthesize custom proper nouns.

## 6. Chronicle Integration

- Chronicle overlays now prefer the active identity name when the identity is publicly discovered.
- Canonical identity events remain the strongest chronicle anchor.
- Before discovery, chronicles describe identity as an emerging pattern rather than a fixed name.

## 7. Database Changes

Alpha implementation uses the existing `sects.evolution_identity_summary` JSON field.

New JSON fields:

- `identity_key`
- `identity_kind`
- `identity_name`
- `tradition_score`
- `support_masteries`
- `tradition_scores`

No new table or migration is required for alpha because the persistence model already supports additive JSON payload evolution.

## 8. History Evidence Prototype

The first history-sensitive interpretation slice is a deterministic evidence ledger attached to the existing identity summary JSON. It is intentionally limited to the `memory` concept and does not replace mastery scoring, fixed hall/school naming, or tradition progression.

- Evidence is extracted only from canonical event IDs and event types, allowlisted structured `evidence_types` context tags, participant IDs and roles, and materialized memory hooks tied to the same source event.
- Explicit `evidence_types` must be a JSON array of no more than 8 exact evidence-kind values. The optional `evidence_qualifier` is a lower-snake-case identifier of at most 40 characters; discovery modes, event participant roles, and memory types must match their domain enums/contracts. Invalid or prose-like inputs are ignored.
- The extractor enforces this producer contract. Scheduled research completion emits `evidence_types=["knowledge"]` with qualifier `research` only when an explicitly assigned, sect-owned actor is persisted as the event's `initiator`; the action-lifecycle worker updates the identity projection in the same transaction, while legacy unassigned actions remain untagged. Death events are attributed only to recorded witnesses, or kept unattributed when none exist, and source-linked materialized memory hooks remain evidence inputs. Generic `discovery` events do not imply knowledge because that event type also represents arrivals and social rescues. Expeditions remain untagged until actor and outcome provenance are defined.
- Ruin-expedition evidence requires a canonical materialized `ExpeditionOutcome`, not scheduled completion alone. A future producer may emit knowledge only when `success` is true and `artifacts_acquired` is non-empty, with recovered artifact UUIDs in structured event context and an explicitly selected leader persisted as the event `initiator`. Failures and successful outcomes without recovered artifacts remain untagged; never infer findings from `chronicle_summary`.
- Chronicle prose, summaries, and model output are never evidence. A free-form context string cannot create an evidence kind.
- Evidence IDs are stable for an event, evidence kind, actor, and qualifier. The projection is sorted, replay-idempotent, and capped at 256 records; canonical event history remains authoritative.
- The initial `living_legacy` and `open_knowledge` candidates require distinct supporting events and characters. Candidate support and contradiction event IDs remain inspectable in the projection.
- When both candidates are independently supported, status is `contested` and no candidate is selected. The system does not settle ties through narrative text, choose a truth, or trigger schisms or gameplay effects.
- Existing identity JSON without evidence fields deserializes to an empty ledger and no interpretation. No schema migration is required.
- The authenticated `GET /api/v1/sects/{sect_id}/evolution` response includes optional `identity_summary.memory_interpretation`. Candidate event and character references are UUID-validated and bounded; contested status always has `selected_key: null`. Sect ownership is checked before loading the projection.
- This is an API read contract only. The Sect Evolution player UI does not yet render Memory interpretations or link their evidence sources.

This prototype establishes history-sensitive interpretation, not the full discovery catalog. Lost discoveries, rediscovery, rare combinations, regional artifacts, player-facing history UI, and deterministic PvE/PvP consequences remain later work. Fixed hall, school, tradition, and composite mappings also remain active during staged retirement; this slice does not add another mapping table.

## 9. Sect Evolution Profile (bounded evidence projection)

The authenticated evolution read now includes a deterministic `profile` projection built from the existing bounded `evidence_records` ledger. It does not add a profile table, scheduler, or mutation loop.

- Version 1 supports `research_profile.investigations_completed`, derived from distinct `KNOWLEDGE` evidence records with qualifier `research` and role `initiator`; `relationship_profile.mentorship_density`, derived from reciprocal event-backed `MENTOR`/`DISCIPLE` rows; `discovery_profile.discoveries_made`, derived from `system=sect_evolution` discovery events at discovered/established stage with an allowlisted discovery type; and `diplomacy_profile.treaties_fulfilled`, derived from canonical treaty fulfillment transition events. The discovery breakdown is by `discovery_type.stage`; diplomacy breakdown is by treaty kind. Target actors, generic/arrival discoveries, drift transitions, latent candidates, and eventless mentor labels do not count.
- Research contributions name the committed source event and initiating actor. Mentorship contributions name the mentor relationship row, shared source event, mentor, and disciple. Discovery contributions name the projection event ID and its root `source_event_id`. Treaty contributions name the treaty ID, per-sect fulfillment event ID, and counterpart sect ID. `source_digest` is computed after stable evidence dedupe/order and canonical sorted relationship/discovery/treaty provenance. Replaying or reordering identical inputs produces the same profile.
- `as_of` is the latest included source-event timestamp, not wall-clock generation time. `source_scope=bounded_evidence_ledger` is explicit because the ledger is capped at 256 records; this metric is not a lifetime total.
- `discoveries_made` counts eligible transition events, not distinct concepts, and uses only the most recent 256 canonical sect-evolution transitions. It is not a lifetime total and does not count archive inspections, verified discoveries, or rediscoveries. Producer audit found no production exploration event writer and no historical-scar materializer; archive-fire scar candidates remain pure facts, not persisted scars. Archive service materializes seasonal snapshots but no committed archive-inspection events. Those fields remain unavailable. Every other capability, behavior, relationship (internal conflict, loyalty, cohesion, social stability, succession strength), research, exploration, combat, leadership, and historical field is explicitly listed in `unavailable_fields`, not defaulted to zero or guessed from identity scores, prose, NPC traits, or culture.
- Treaty fulfillment now runs in `WorkerPlane.run_treaty_lifecycle_once`: clean expiry updates the treaty and emits one deterministic `treaty_fulfilled` diplomacy event/outbox row per signatory in the same transaction. The profile counts only these completion events, never proposals, breaches, status rows, or seasonal snapshot aggregates. Treaty breach counts remain unavailable until a breach event producer is wired.
- PostgreSQL transaction/replay verification for treaty fulfillment is still pending because Docker is unavailable in the current WSL terminal; unit tests cover stable per-signatory IDs, replay suppression, and worker transaction wiring.
- This profile is for explanation/readback only. Do not use it as an expedition resolver input until field definitions, source producers, complete-history semantics, and resolver policy have their own approved deterministic contracts.

## 10. Alpha Version

- Implemented on top of current sect evolution scoring and discovery event flow.
- Uses existing deterministic inputs only.
- Persists one active identity plus supporting tradition scores.
- Surfaces identity fields through existing API and chronicle layers.
- Keeps specialization, evolution, and narrative boundaries intact.

## 11. Beta Version

- Add richer public-recognition pressure from rival sects and region reputation.
- Persist ranked identity candidates for deeper analytics and UI.
- Add culture-pack presentation variants for identity naming without affecting simulation rules.
- Consider dedicated identity history projections only if JSON summary and canonical event timeline become insufficient.

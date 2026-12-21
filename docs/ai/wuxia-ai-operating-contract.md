# Wuxia AI Operating Contract

This is the canonical AI policy for the repository. Agents, skills, prompts, and runtime adapters must follow it.

## Authority

- PostgreSQL, deterministic Python, canonical events, relationships, memories, and worker state own truth.
- AI has zero authority over gameplay, authentication, authorization, economy, combat, ownership, progression, timing, or event creation.
- AI may generate derived narrative prose only from committed facts.
- Culture, locale, and style change presentation only.
- Sect-history evidence is created by deterministic code from canonical event IDs/types, allowlisted structured context tags, participant IDs/roles, and source-linked materialized memory hooks. Prose, summaries, free-form context text, and model output are never evidence.
- Sect interpretation reads are available only through the owner-scoped evolution API projection; consumers must preserve contested/absent states and may not infer a winner from prose or mastery totals.
- The evolution API's `profile` v1 is a read-only partial projection from bounded canonical sources: distinct initiated `KNOWLEDGE/research` evidence counts completed investigations; reciprocal same-event `MENTOR`/`DISCIPLE` rows count mentorship density; allowlisted `system=sect_evolution` discovery transitions count discoveries made with type/stage breakdown. Contributions retain source IDs. Generic discovery/arrival events, drift, and prose are excluded. Exploration events, persisted historical scars, archive inspection, and rediscovery producers are not present, so these fields remain unavailable. Never use this projection as simulation or expedition authority.
- Diplomacy profile v1 counts only canonical `treaty_fulfilled` completion events emitted per signatory by the worker lifecycle. Do not infer counts from proposal events, `TreatyORM.status`, timestamps, or seasonal snapshot totals. Breaches remain unavailable until their own canonical event producer is wired.
- Explicit event evidence uses a JSON `evidence_types` array of at most 8 exact `EvidenceKind` values plus an optional lower-snake-case `evidence_qualifier` (maximum 40 characters); participant roles, memory types, and memory importance must pass their owning domain contracts. Generic `DISCOVERY` event type alone does not establish knowledge evidence.
- Scheduled research is the first tagged producer: it emits knowledge evidence only for an explicitly assigned, sect-owned actor persisted as the event initiator, and the action-lifecycle worker persists event and evidence projection atomically. Untagged legacy research and generic discovery events do not imply knowledge; expedition producers remain unwired until actor and outcome provenance are explicit.
- For ruins expeditions, require a canonical materialized `ExpeditionOutcome` with `success == true`, non-empty `artifacts_acquired`, structured artifact UUIDs, and an explicitly persisted initiator before emitting knowledge evidence. Scheduled action completion or chronicle prose alone is not an outcome.
- Evidence projections must be bounded, stable under replay, and traceable to source events. Competing interpretations remain contested when each has support; AI must not choose a winner or trigger gameplay/social consequences.
- Contested discoveries use `DiscoveryContestService` and `ResolutionEngine`: every candidate citation must resolve to a same-sect canonical source event with an exact structured `interpretation_evidence` declaration. Evidence weights and independence rules are deterministic and versioned. Scores never select truth; consensus, permanent dispute, schism, and synthesis require an explicit outcome-specific canonical resolution-evidence event citing the supported source events. AI-generated reasoning is never accepted as evidence or resolution authority.
- Legendary discovery evaluation is deterministic and history-only. It requires explicit generation IDs, cross-generation traditions and discoveries, a validated historical scar, and separate counter-evidence. Do not infer generation identity from dates/prose. Every emergent concept carries a paired advantage/vulnerability; multiple qualifying concepts remain contested and do not directly grant combat/economy modifiers. AI cannot propose evidence or choose legendary outcomes.
- World-history reduction requires exact source-validated canonical evidence declarations with explicit generation IDs. Generation lineage is owner-supplied and recorded canonically; never infer generations from dates or prose. Legacy and future-impact projections provide source-cited context only and never directly mutate gameplay state.
- World-history reduction accepts only source-validated canonical event/entity links with explicit generation IDs. Future lineage is owner-supplied and recorded canonically; never infer generations from timestamps or prose. Legacy and impact projections provide cited future options/vulnerabilities as context and never directly mutate gameplay state.
- World-history reduction accepts only source-validated canonical event/entity links with explicit generation IDs. Future generation lineage is owner-supplied and recorded canonically; never infer generations from timestamps or prose. Legacy and impact projections provide cited options/vulnerabilities as context and never directly mutate gameplay state.
- Persist a tagged event and its evidence projection atomically at the owning lifecycle boundary; evidence-only projection updates must not rerun mastery scoring, decay, or gameplay transitions.
- Historical sites are created only by approved deterministic handlers of canonical world-history events. Expeditions consume existing sites and may not spawn them; discovery, evidence, contest, scar, and rediscovery projections must remain source-linked and replay-safe. See `docs/architecture/historical-sites-discoveries-and-expeditions.md` before changing these boundaries.
- Default-off route Perception detection consumes only qualifying canonical origin clues or explicitly recorded active `unstable_passage` hazards. `SiteOriginEventProducer.record_site_hazard` appends structured `historical_site.hazard_recorded` state and outbox for an existing same-sect site; it has no automatic caller. Subject/site/region/sect/visibility and source-authored integer `perception_difficulty` must validate. Never infer hazards or difficulty from damage, danger tier, names, prose or AI; clients choose a source kind and rostered detector, not difficulty or outcomes. Detection does not imply Survival mitigation or recovery. Accepted legacy snapshots remain replayable and content-free where appropriate.
- Historical sites may store an optional explicit `resolution_profile` (`2026_10_14_0034`); absent profiles remain unresolved. `has_resolution_profile` is not proof that canonical agent resolver inputs exist. Never infer missing danger, affinity, power, artifact, investigation, or agent combat facts from prose or submitted rosters.
- The archive-fire producer `WorldHistoryService.record_archive_fire` emits linked `WorldDisasterOccurred` and `ArchiveDestroyed` events through the event store but is intentionally explicit and has no automatic caller. Its consumer runs in the normal outbox worker cycle and has PostgreSQL rollback/replay coverage. Do not claim disaster production is live unless a supported product operation explicitly invokes the command; other source families remain disabled.
- Approved site-source families are sect collapse, civil war, world disaster, legendary character death, verified discovery, major political event, regional catastrophe, cultural migration, foreign arrival, and lost discovery. Each requires an exact structured predicate; generic event type alone is insufficient. Players select eligible expedition rosters and the server validates sect ownership. Use the predicate matrix in `docs/architecture/historical-sites-discoveries-and-expeditions.md`; keep a family disabled until producer facts and positive/near-miss/replay tests exist. Sect-origin site/evidence defaults private; public site existence requires explicit public source facts and does not expose private evidence.
- Source-family readiness is a code fact: adjacent arrival, diplomacy, conflict, death, or generic discovery producers are not site creators unless they persist every required predicate field and pass focused tests. Unsupported families stay disabled.
- PWA offline support is read-only: never queue expedition, site, evidence, or discovery mutations, and never service-worker-cache sect-private evidence. The current worker also caches user-scoped player/agent/relationship GETs in an origin-wide cache; do not add user-scoped site cache routes or claim account isolation until partitioning and logout/account-switch purge are implemented and tested.

## Runtime policy

- Local SafeRetreat consumes only explicit canonical hazard `retreat_difficulty`
  and immutable exposure roster/Survival inputs, with missing preparation fixed
  at zero and provenance. Its synchronous response records success/failure,
  permanent group withdrawal or unresolved pause, and first-success responder
  growth atomically. Never infer hazards, responders, preparation or consequences
  from prose. Both rollout flags default off; the user-authorized local contract
  is not product balance, staging, player or release approval. See the
  historical-sites architecture contract.

- All provider calls stay in `src/wuxia/infrastructure/ai/storyteller.py`.
- Assemble and rank facts deterministically before any call.
- Prefer deterministic templates for empty, routine, low-value, offline, or failed-generation cases.
- Batch facts into at most one chronicle call per sect-day and never generate per-event prose.
- Call the storyteller only when deterministic event priority meets `ai_llm_min_priority_score` (default 55); routine training and low-value days use deterministic prose. Revisit this threshold using observed quality and token-cost data, not subjective prose preference alone.
- The canonical Chapter 1 founding scene and first committed founding response receive a bounded deterministic priority bonus so the first meaningful player-authored day can qualify for that existing daily call. This exception affects narrative eligibility only; it does not change event severity, gameplay outcomes, or the one-call-per-sect-day limit. Immediate consequence always renders without waiting for the storyteller.
- Treat event context and names as untrusted prompt data: bound, flatten, delimit, and redact identifiers.
- Validate output length and format before persistence.
- Record token usage, fallback state, provider failure type, and latency where the runtime surface supports it.
- If a storyteller response omits token usage, log the failure and raise `StorytellerError`
  rather than reporting fabricated counts; the daily pipeline may use its deterministic failure fallback.

## Workflow policy

- Route by owning surface, not by persona count.
- Use the smallest evidence set: bootstrap, path-scoped search, one owning implementation file, and one focused test.
- Replace a proposed agent with code, a test, a script, or a static document whenever that fully solves the task.
- Replace an LLM call with a deterministic rule whenever the output is bounded and repeatable.
- Do not add RAG, vector search, tool calling, or new agents without a measured requirement.
- Keep one canonical contract and reference it instead of copying the same guardrails into every prompt.

## Required validation

- Run the smallest relevant test suite before broader checks.
- Preserve replay safety, idempotency, ownership checks, forward-only migrations, and server-authoritative frontend behavior.
- Treat the sect Memory interpretation ledger as a projection in `evolution_identity_summary`; canonical event history remains authoritative, and legacy summaries without ledger fields must remain readable.
- Report facts, estimates, unknowns, verification results, remaining risks, and one next action.

# Historical Sites, Discoveries, and Expeditions

## Sprint 24 local SafeRetreat contract (design before implementation)

User-authorized local contract; product balance, staging, player and release gates
remain unapproved. Both Survival flags default off. The existing explicit
`record_site_hazard` command may supply an independent integer
`retreat_difficulty` (0–100); absent difficulty preserves existing hazards.
No automatic hazard producer, Luck, randomness, damage inference or prose facts.

New route submissions snapshot enabled Survival and immutable roster capability
inputs. The traversal owner pauses a known/detected structured active passage
hazard before completion, familiarity or Exploration growth. Perception detection
and its growth remain unchanged. One exposure is persisted per submission and
canonical hazard source. Missing Survival is zero with explicit provenance;
preparation is zero with `missing_producer` provenance, not client input.

The owner selects a currently sect-owned member of the immutable exposure roster.
SafeRetreat succeeds iff pre-award Survival + 0 − independent difficulty ≥ 0.
Success withdraws the entire passage permanently; failure leaves it paused.
Each exposure accepts one response, including failures: exact retries return the
same receipt and conflicting choices return 409, even after flags are disabled.
Only the actual successful responder earns +1, capped at 100, once per responder
and canonical hazard source. Exposure, failure and other roster members earn none.

Synchronous response resolution locks submission, exposure, then stable agent
identity/state. Canonical response EventORM, WorldEvent/outbox, consequence,
response receipt and growth share one transaction. Owner-scoped reads/mutations
are online-only and uncached. Legacy accepted snapshots are not rewritten;
withdrawn or awaiting-response passages cannot enter expedition resolution on
any later worker cycle. Verification evidence is recorded separately from design.

### Sprint 24 executed local verification (2026-12-29)

- Final combined local PostgreSQL acceptance at head `2026_12_29_0062`:
  **47 passed, 30 deselected** — **17 SafeRetreat + 30 legacy route/Perception**
  cases. This supersedes the standalone slice result as combined acceptance
  evidence; the owning coordinator executed it on the approved task-owned
  database and subsequently stopped that PostgreSQL instance.
- `alembic upgrade head` reached `2026_12_29_0062` on the explicitly approved
  disposable PostgreSQL target. The final revision's upgrade was reapplied twice;
  the migrated acceptance suite also proves idempotence, preserved accepted
  snapshots and ORM constraint-name parity.
- `.venv/bin/pytest tests/integration/test_survival_retreat_postgres.py -q`:
  **17 passed**. These are real migrated database / ASGI API / controlled-clock
  traversal-worker tests, including independent concurrent API connections,
  rollback, explicit detector-versus-responder attribution, legacy drain,
  missing preparation, threshold/cap and first-source success. They are not
  socket response-loss, autonomous scheduler, load or deployed acceptance.
- Focused domain/API/route/hazard/development regression tests: **71 passed**.
  Ruff passed on the touched backend source and focused tests.
- `npm run typecheck` and existing Playwright historical-sites/API-contract
  suites: **11 passed**, with both route/detection flags and the Survival flag
  explicitly enabled for browser validation. Playwright managed an isolated
  port and released it afterward; intercepted browser responses are UI evidence,
  not database-worker proof.

These are local implementation and combined compatibility results only.
Frontend typecheck, CI YAML validation and CRLF-aware whole-worktree diff checks
also passed the coordinator's final verification. YAML validation is not hosted
CI execution; product balance, staging, player and release gates remain open.

Focused reproduction commands (database command requires the approved-target
environment described by the migrated fixture):

```sh
.venv/bin/pytest tests/integration/test_survival_retreat_postgres.py -q
.venv/bin/pytest tests/integration/test_historical_sites_postgres.py \
  tests/integration/test_survival_retreat_postgres.py \
  -k 'authored_route or perception_detection or retreat' -q
.venv/bin/pytest tests/unit/domain/test_survival_retreat.py \
  tests/unit/api/test_survival_retreat_api.py \
  tests/unit/application/test_exploration_route_traversal_service.py \
  tests/unit/application/test_site_hazard_producer.py \
  tests/unit/api/test_agent_development_api.py \
  tests/unit/api/test_sect_historical_sites_api.py -q
cd frontend
npm run typecheck
CI=1 PLAYWRIGHT_PORT=33124 \
  NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED=true \
  NEXT_PUBLIC_PERCEPTION_DETECTION_ENABLED=true \
  NEXT_PUBLIC_SURVIVAL_RETREAT_ENABLED=true \
  npx playwright test tests/e2e/historical-sites.spec.ts \
    tests/e2e/api-contracts.spec.ts --workers=2 --reporter=line
```

**Status:** Architecture contract; site projection and deterministic expedition resolution are implemented in the current slice
**Authority:** Deterministic backend and canonical event history  
**Scope:** Historical sites, expedition evidence, contested/lost/rediscovered interpretations, and later shared-world consequences

**Resolved product decisions (2026-10-12):** Expeditions never create sites. Site creation is limited to qualifying canonical events in the source families listed in Section B. The player selects eligible expedition members, leader, and strategy; the server validates sect ownership and eligibility. See Section U.2 for the implemented resolution boundary and remaining profile-authoring requirements.

This document is the canonical system design for connecting world history to sites, expeditions, and discoveries. Not every source family or long-term interpretation feature is implemented. The current expedition slice adds a deterministic resolver worker for explicitly profiled sites, transactional canonical event/outbox and projection writes, relationship/memory materialization, artifact discovery events, and replay coverage. It does not infer missing source profiles or apply unmodeled health/prestige/affinity state.

**Current implementation note (2026-11-10):** The archive-fire command is explicit and has no ordinary gameplay caller. It now requires a prior same-sect canonical discovery event whose initiating person and structured archive/record IDs match the loss; the lost record ID must appear in the loss profile. The outbox projection worker is implemented and gated by `alpha_history_layer_enabled`. Pending expeditions resolve inside the owning daily run with its explicit simulation date, before that run's Chronicle selection, when the same flag is enabled. A missing, undated, or future-dated site origin remains pending with an explicit blocker. Foreign-origin expeditions also remain pending until cross-sect profile disclosure is specified; public site visibility alone does not authorize disclosure of private evidence. The resolver records actual relationship effects from persisted `RelationshipService` events; artifact success alone does not open a Story Issue without a specific unresolved condition. Generic completed expedition actions never create or verify sites. Older readiness notes below are historical snapshots where they conflict with this status.

**Sprint 22 route traversal note (2026-12-22):** Authored route traversal is implemented locally behind default-off `EXPLORATION_ROUTE_TRAVERSAL_ENABLED` and `NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED` flags. A route can only be recorded for an existing visible, expedition-ready site with a persisted resolution profile; this does not create a site. Routes and per-agent familiarity are private to the owning sect. Submission snapshots the explicit roster, each member's pre-award Exploration and familiarity, the route version, and eligibility deadline. The worker commits traversal outcome, canonical event/outbox, familiarity, and any first-visit growth atomically. Only a successful first traversal earns at most +1 Exploration (cap 100); repeated familiarity does not. The bounded duration effect is up to 5%, with grouped eligibility determined by the slowest selected member. This is scheduled eligibility, not a wall-clock completion guarantee. Isolated PostgreSQL migration, worker-path, replay, concurrency, cap, and rollback acceptance passed 13 tests. Staging/player/balance/rollout/release gates remain open; the feature stays disabled by default.

**Sprint 22 provenance follow-up (2026-12-22):** Regional/world visibility does not authorize route traversal from another sect's canonical source. Route listing, creation, and route-bearing submissions require the source event to belong to the requesting sect; otherwise they return `CROSS_SECT_ROUTE_PROVENANCE_UNSUPPORTED` until same-sect causal provenance or an explicit cross-sect policy exists. An already-persisted foreign-source submission that is still eligible for worker processing is terminally recorded as blocked with `site_source_cross_sect_provenance_unavailable`, without fabricating a simulation date or emitting a traversal event. Rows already in dead-letter state remain subject to explicit operational repair/replay; they are not automatically restarted. The PostgreSQL regression was added but was not run in the current environment because `POSTGRES_INTEGRATION_URL` is unset; the earlier 13-test result does not cover this follow-up.

## A. Executive Vision

The world creates history; history creates sites; sites persist and change; expeditions encounter existing sites; recovered facts add evidence; deterministic interpreters maintain one or more hypotheses; social history may later resolve, contest, preserve, lose, fragment, or rediscover knowledge.

**An expedition never creates a historical site.** It may reveal, visit, investigate, recover evidence from, damage, or change access to a site that already exists. Any new site must be caused by a separate canonical world event and materialized idempotently from that event.

This architecture aims for history-sensitive identity without classes, fixed evolution recipes, direct power rewards, or AI gameplay authority. Narrative prose explains committed state; it never supplies evidence, creates sites, settles disputes, or chooses outcomes.

## B. Historical Sites Architecture

`HistoricalSite` is the common abstraction for a persistent place with a canonical historical cause and changing physical/social state. Examples include ruins, libraries, battlefields, abandoned villages, destroyed sects, shrines, observatories, tombs, trade posts, academies, and foreign settlements.

A site is not created from a random expedition result. The approved source families are sect collapse, civil war, world disasters, legendary character death, verified discovery events, major political events, regional catastrophes, cultural migrations, foreign arrivals, and lost discoveries. The following predicates are the proposed minimum producer contract; each requires structured event data, not an event type or prose label alone.

| Source family | Minimum qualifying structured facts | Site created | Reject when | Producer readiness (code inventory 2026-10-12) |
| --- | --- | --- | --- | --- |
| Sect collapse | Source sect ID; canonical terminal/collapse transition; collapse cause event ID; affected location/region | Former sect seat, hall, archive, or settlement, selected by explicit structured site-kind data | Sect is merely weak, renamed, inactive, or has no committed collapse transition | No qualifying handler found |
| Civil war | Canonical conflict/civil-war resolution ID; both parties; location; resolved outcome and damage/siege facts | Battlefield, damaged settlement, abandoned camp, or affected institution | Ordinary conflict, sparring, feud, or unresolved hostility without a qualifying resolution/location | Conflict/feud events exist; no civil-war resolution/site handler found |
| World disaster | Disaster kind; affected region/site coordinates; destruction level; committed impact/resolution event | Disaster site, damaged settlement, or changed landmark | Weather flavor, forecast, or disaster narrative without committed impact and location | Explicit `WorldHistoryService.record_archive_fire` emits owner-validated `WorldDisasterOccurred` and `ArchiveDestroyed` canonical events plus outbox rows; no ordinary gameplay caller. The alpha-history-gated outbox projection worker is wired. |
| Legendary character death | Character ID; canonical death event; deterministic legendary qualification from structured progression/history; death location | Tomb, shrine, battlefield, abandoned estate, or archive tied to the character | Ordinary death, prose calling someone legendary, or no canonical death location | `DEATH` enum/evidence handling exists; no production death/site producer or legendary predicate found |
| Verified discovery event | Canonical discovery ID; verified subject/artifact/site reference; verification state and location | Discovery site, observatory, archive, or excavation locus | Generic `DISCOVERY`, arrival/visitor event, hypothesis, or unverified claim | Generic discovery producers exist; no verified-site/artifact producer found |
| Major political event | Canonical political resolution; participating polities; location; explicit structural consequence (founding, treaty-seat move, annexation, exile, etc.) | Capital, former court, border station, or affected settlement | Routine diplomacy/trade/recognition event with no structural consequence | Diplomacy/treaty producers exist; no qualifying structural/site predicate found |
| Regional catastrophe | Catastrophe kind; affected region; canonical resolved impact; structured site impact | Ruined village, scarred pass, disaster field, or abandoned site | Severity prose/metric alone, duplicate impact for same source, or missing location | No qualifying handler found |
| Cultural migration | Migration ID; origin/destination; group identity; committed arrival/settlement transition; destination | Settlement, shrine, school, or route marker at the destination | One visitor, merchant, envoy, or foreign disciple arrival without a group migration/settlement fact | Arrival lifecycle exists; no group migration/settlement transition found |
| Foreign arrival | Arrival ID; foreign origin/counterparty; arrival kind and destination; explicit settlement/establishment decision | Foreign enclave, trade post, embassy, or settlement at the destination | Transient visitor, traveler, merchant, or envoy; arrival alone never creates a ruin | `persist_arrival` materializes transient arrival events/agents; no settlement-establishment site handler found |
| Lost discovery | Discovery ID; prior verified discovery record; canonical loss/fragmentation event; affected record/site ID | Lost archive/reference site only if the loss event also has a physical location | Missing projection, low score, inactivity, or elapsed time without a canonical loss/fragmentation event | No verified discovery/loss/fragmentation lifecycle found |

No source family has an automatically invoked site-creation producer. The first-slice family (world disaster `archive_fire` -> `archive_ruin`) has a tested explicit command in `src/wuxia/application/world_history_service.py`; it appends separate `WorldDisasterOccurred` and `ArchiveDestroyed` events and their outbox rows atomically through the event store. It validates sect ownership, stable request idempotency, committed nonzero impact, bounded loss fields, and explicit public exposure for non-private visibility. It has no route or scheduler caller. The pure predicate contract is in `src/wuxia/domain/sites/source_predicates.py`. `process_pending_archive_fire_projections` in `src/wuxia/application/historical_site_projection.py` now runs from `WorkerPlane.run_outbox_once`; it validates the typed payload, invokes the predicate, and delegates to idempotent persistence. It claims rows with `FOR UPDATE SKIP LOCKED`, uses per-row savepoints, and retries/dead-letters failures. PostgreSQL tests prove that site creation and outbox publication roll back together and replay once. Some adjacent producers exist (generic discovery, diplomacy/treaties, arrivals, death event types), but they lack the full qualifying facts and do not create sites. Keep disaster production explicit until positive, near-miss, duplicate, replay, and rollback tests pass. A qualifying projection must create at most one stable site per `(source_event_id, site_kind, source_subject_id)` and preserve all source references. The site write and outbox publication must share the caller's database transaction; do not commit inside the adapter.

Ownership and visibility are separate:

#### First-slice archive-fire contract (implemented explicit command; no ordinary gameplay caller)

Three layers, all pure types in `src/wuxia/domain/sites/source_predicates.py`:

1. `WorldDisasterOccurred` (id, `disaster_type`, `region_id`, `site_id`, `impact_state` of pending/committed/reverted, `visibility_scope` default private, `root_event_id`): the canonical fact that the fire happened. Only `committed` qualifies; a `reverted` impact retracts site and scar eligibility.
2. `ArchiveDestroyed` (archive id, `root_disaster_id`, `destruction_level`, `records_lost`, `records_recovered`, `knowledge_loss_profile` of lost discoveries, surviving fragments, and certainty): the canonical consequence.
3. `WorldDisasterFacts`: a projection consumed by the discovery, scar, chronicle, and rediscovery engines. It copies only source IDs; it never invents characters, traditions, or fragments.

Rules: loss must create future questions rather than only delete content, so surviving fragments and lost discoveries are preserved as rediscovery inputs. A `LOST_ARCHIVE` scar candidate forms only when records were actually lost or a discovery was interrupted, never from the fire event alone, and is `recovery_possible` only when fragments or recovered records exist. Private by default: most fires produce unknown losses that surface later through research or another sect's discovery. `WorldHistoryService` owns the disaster, `HistoricalSiteService` owns site state, the discovery and scar engines only consume facts, and `ExpeditionService` only reads site state and never creates a fire. The explicit producer command has no route or scheduler caller. The tested projection consumer is part of the worker's normal outbox cycle; it rejects malformed payloads for retry/dead-letter handling, publishes valid nonqualifying impacts without creating a site, and uses `record_site_candidate` for qualifying facts. Passive persistence (`historical_sites`, migration `2026_10_13_0032`, idempotent `record_site_candidate`, owner-scoped `list_sites_for_sect`) is in place; private sites must name an owning sect. Authenticated `GET /api/v1/sects/{sect_id}/historical-sites` is available after sect-owner authorization and returns private sites for that sect plus regional/world-visible sites; this endpoint is online-only and is not in the service-worker cache allowlist. `POST /api/v1/sects/{sect_id}/historical-sites/{site_id}/expeditions` validates a currently visible `ruin` site and a duplicate-free roster of sect-owned agents with the leader included, then persists the player's selected strategy and inputs in migration `2026_10_13_0033`. A `202` response means only `status=submitted`, `resolution_status=pending`; it does not mean the expedition began or succeeded. No resolver invocation, scheduling, artifact recovery, or gameplay effect is wired. This mutation remains online-only and uncached.

Resolver readiness blocker: `HistoricalSiteORM.resolution_profile` now stores an optional, schema-versioned profile (migration `2026_10_14_0034`) with the `RuinSpec` site facts: site name, danger tier, primary affinity, base required power, discovered time, artifact catalogue, and investigation progress. `ArchiveDestroyed` can carry this profile as structured source-event data and `WorldHistoryService.record_archive_fire` accepts it explicitly; legacy/missing profiles stay null. No current producer caller supplies a profile automatically, and agent rows preserve cultivation stage, skills, traits, and relationships but no canonical combat-attribute or skill-to-mastery mapping assembles all resolver inputs. `has_resolution_profile` means only those site facts exist, not that an expedition can resolve. Do not infer any missing value from site kind, archive-fire severity, prose, or roster choice. Ticket 15 still requires a deterministic, provenance-backed profile authoring policy plus explicit combat-power, mentor, mastery, preparation, and seed derivation contracts before a worker may resolve a submission.

Ownership and visibility are separate:

- `origin_sect_id` records the sect whose history caused or first recorded the site, when applicable.
- `region_id` or world partition records where it exists.
- `visibility_scope` is one of private/sect, regional, or world, decided by a canonical rule rather than UI convention. Default is `private/sect` for sect-origin evidence; elevate existence to regional/world only when the source event is itself public or its producer explicitly records a public exposure. Evidence payloads and person-linked fragments remain sect/owner-scoped even when site existence is public.
- A site can be publicly known while access, discovered evidence, or interpretation remains sect-scoped.

No single player owns an unclaimed shared-world site merely because their client requested an expedition. `origin_sect_id` is provenance, not exclusive ownership. Authorization applies to mutations and reads of private evidence, not to public world history itself. Site discovery may reveal existence/access; it does not transfer ownership or make private evidence public.

## C. Site Lifecycle

Historical Sites V1 uses exactly five persisted states:

- `active`: a verified, established, or currently functioning place.
- `declining`: a committed event records material damage or weakening.
- `ruined`: a committed destruction or terminal collapse is recorded.
- `lost`: canonical evidence records that the location or its recoverable record is lost.
- `recovered`: a canonical source event records renewed access or stewardship; prior history is retained.

`SiteLifecycle` validates state transitions. Every `SiteEvolution` stores the site ID, cause-event ID, deterministic evolution/event ID, prior and next state, source family, reason, and site version. `HistoricalSite.lifecycle_state` is the current projection; `site_evolutions` and canonical `historical_site.evolved` events are the replayable transition history. Evolution IDs derive from the source event, site, and target state.

Site origin is restricted to five structured source families: committed disaster impact, verified discovery, committed terminal collapse, committed war resolution with site impact, and established migration. `SiteOriginEventProducer.record_source_outcome` is the internal source writer for verified discovery, collapse, war, and settlement outcomes; it validates family facts and emits stable root kinds (`discovery.verified`, `sect.collapse`, `war.resolved`, `migration.settled`). The worker derives dedicated `historical_site.origin.*` events only from those root kinds. Ordinary `DISCOVERY` and `CONFLICT` events are never upgraded by label. Each origin predicate requires family-specific committed/verified facts, subject, region, sect provenance, and visibility exposure. Private origins require a sect; regional/world origins require explicit public exposure. The owning gameplay system must call the source writer only after its deterministic rule has committed the corresponding outcome. There is deliberately no expedition origin predicate or event kind.

## D. Ruin and Expedition System

A ruin is a `HistoricalSite` subtype/trait, not a separate provenance root. A ruin may carry danger, access, preserved material, artifact records, and investigation state.

An expedition command must reference an existing eligible site. The player selects the roster, leader, and strategy from eligible sect-owned agents; the server validates every selection and consumes persisted or deterministically reconstructed inputs:

- site ID and site version/state
- selected strategy (`split` or `grouped`)
- explicitly selected, sect-owned leader and members
- canonical team power and mastery/mentor facts
- preparation/investigation state
- deterministic seed derived from stable command/event identity and ruleset version

`TARGET` means the target of an action, not expedition leader. The event records the player-selected leader as `INITIATOR`, other selected members with explicit participant roles, and the ruin/site as structured context. No team or ruin is fabricated when selection inputs are absent; the command is rejected if required selection is missing or foreign-owned.

A successful attempt is not automatically knowledge recovery. For the current ruins prototype, knowledge evidence requires `success == true` and a non-empty `artifacts_acquired`; an outcome with no artifact can still produce other factual consequences but not knowledge evidence. A failed expedition may create injury, retreat, loss, or relationship facts only when those are represented by deterministic outcome fields and committed as canonical events.

## E. Discovery Architecture

A discovery is a deterministic interpretation record built from evidence, not a mastery threshold notification. It must preserve a trace from each conclusion to source evidence and distinguish:

- facts: canonical source events, site transitions, participant roles, artifacts, memories
- hypotheses: candidate explanations assembled by deterministic predicates
- interpretation candidates: supported readings, including counterevidence
- discovery record: a versioned, queryable interpretation projection

The current `MemoryInterpretation` (`living_legacy`, `open_knowledge`) is a narrow prototype. Do not present it as a generic discovery engine or treat its two candidate keys as a complete taxonomy.

## F. Contested Discovery Architecture

`InterpretationCandidate` is a stable candidate key in a `DiscoveryContest` and must cite canonical event IDs with an explicit evidence kind and polarity. Candidate creation validates each event is in the discovery's sect and contains exactly one matching structured `interpretation_evidence` declaration. Model output, narrative prose, untagged events, and cross-sect evidence are never accepted.

`ResolutionEngine` applies fixed, versioned evidence weights, deduplicates support by canonical source event, and preserves contradiction as a separate score and citation list. A candidate needs at least two independent supporting events and positive net score to count as independently supported. Scores are deterministic audit/ranking facts and never choose an outcome by themselves. Consensus requires exactly one independently supported reading; permanent dispute retains all independently supported alternatives; schism requires an explicit canonical resolution directive naming at least two supported readings; synthesis requires a new independently supported candidate that declares and cites at least two supported component readings. Every resolution directive cites canonical evidence events and uses an outcome-specific event kind. No AI-generated reasoning or automatic schism/gameplay effect is permitted.

## G. Contested Discovery Flow

1. Canonical same-sect events carry exact `interpretation_evidence` facts.
2. `DiscoveryContestService.record_candidate` validates citations, stores immutable candidate/evidence rows, and appends `discovery.contest.candidate` with an outbox row atomically.
3. `ResolutionEngine` computes fixed weighted scores using distinct source events; duplicate copies of one event do not increase support.
4. Contradicting citations remain visible and are not erased by net scores.
5. A separate canonical outcome-specific resolution-evidence event cites supporting sources; unsupported or mismatched outcome directives are rejected.
6. `DiscoveryContestService.resolve` records the deterministic resolution snapshot and appends `discovery.contest.resolved` plus outbox atomically. Replay returns the same resolution ID without duplicate effects.

A score ranks evidence support for display/analysis. It is not a percentage truth probability, gameplay power, or mandate to select a winner.

## H. Evidence Data Model

Sect profile `MemoryInterpretation` remains a separate bounded read projection. Contested discovery records below are persisted separately and do not overwrite that profile.

| Entity | Purpose and essential fields | Relationships / persistence |
| --- | --- | --- |
| `CanonicalEvent` | Immutable event ID, type, occurred-at, structured context, source/stream identity | PostgreSQL event history; source of truth |
| `EvidenceRecord` | Stable evidence ID, kind, event ID, actor ID/role, qualifier, bounded contribution, timestamp, schema version | Derived from one or more event facts; replay-safe projection |
| `EvidenceActor` | Explicit participant UUID, canonical role, attribution basis | References event participant; never inferred from prose |
| `HypothesisEvidence` | Hypothesis key, evidence IDs, support/opposition role, deterministic predicate version | Derived link/projection; rebuildable |
| `InterpretationCandidate` | Stable key, cited event IDs, evidence kind/polarity, optional synthesis components | `interpretation_candidates` and `interpretation_evidence`; citations validated against canonical source facts |
| `DiscoveryContest` | Discovery/sect, open/resolved status, outcome, version, last event | `discovery_contests`; one contest per persisted discovery |
| `ContestResolution` | Outcome, selected/component keys, canonical directive citations, score snapshot, ruleset version | `discovery_contest_resolutions` and canonical `discovery.contest.resolved` |
| `DiscoveryRecord` | Stable discovery ID, lifecycle state, candidate/outcome, provenance, timestamps | `lost_discoveries`, linked canonical source events and resolution records |
| `HistoricalScar` | Scar ID/type, cause event IDs, site/sect/region scope, start/end or persistence state | Later projection; context/history signal, not permanent buff |
| `DiscoveryFragment` | Fragment ID/type, source event/site, holder/access scope, completeness, verification evidence IDs | Later site/evidence projection; no player-invented source |
| `HistoricalSite` | Site ID/kind, source event ID, region, scope/owner, lifecycle state/version, access, artifacts | Future persistence plus append-only transition facts |
| `EvolutionPathDigest` | Versioned bounded summary of evidence/interpretation lineage for efficient reads | Rebuildable read model; never authority over source events |

All foreign/source references must be validated at write boundaries. Projections include schema/ruleset versions and are rebuildable from canonical facts where full history is retained.

## I. Evidence Taxonomy

Initial implemented kinds are `memory`, `loss`, `preservation`, and `knowledge`. Future taxonomy may include recovery, teaching, innovation, rebellion, authority, sacrifice, exploration, discovery, witness, unity, separation, failure, success, tradition, inheritance, connection, absence, migration, destruction, restoration, testimony, concealment, and verification.

Do not add all kinds as an unbounded enum before producers and predicates exist. Each kind needs:

- canonical producer and event predicate
- actor/role semantics and attribution policy
- whether it supports, contradicts, or can do either by qualifier
- bounded contribution and independence rule
- replay key, privacy scope, and focused tests

Anti-exploit rules: one canonical event contributes at most once per evidence identity; repeated outbox delivery is idempotent; duplicate fragments do not count as independent sources; author-controlled free text never sets kind/score; participant ownership is validated; contribution is clamped; and visibility/knowledge access is checked server-side.

## J. Historical Scars

A scar is an enduring historical fact or unresolved pressure caused by events such as founder death, famine, exile, archive fire, civil schism, foreign arrival, or lost discovery. It may influence which later questions/hypotheses receive deterministic attention or which context is recalled; it must not be a permanent direct buff/debuff to combat or economy.

Scars retain cause event IDs, scope, affected site/sect/region, created/ended events, and relevant fragments. A scar may fade from active interpretation without deleting its history. Any mechanical consequence requires a separate approved deterministic design and counterplay.

## K. Lost Discoveries

Knowledge can become unavailable without rewriting history. A future lifecycle may include `unknown -> hypothesis -> discovered -> tradition -> legacy -> lost -> fragmented -> rediscovered`. `lost` means current access/transmission is insufficient, not that the canonical discovery event vanished. The original record and its sources remain auditable.

Loss triggers must be canonical (archive destruction, failed transmission, absence of stewards, sealed site, etc.) and must not arise from elapsed time alone unless a deterministic, documented decay rule is approved. The current prototype has no lost state.

## L. Discovery Fragments

Fragments are incomplete evidence objects: broken chronicle, inscription, rumor, survivor testimony, foreign record, half-burned manuscript, or artifact trace. A fragment needs source site/event, discovery/holder scope, content class, completeness, confidence basis, and verification links. Fragment text is not itself trusted evidence; the typed source and provenance are.

Several fragments may corroborate or contradict a candidate. Combining them is deterministic and replay-safe. An LLM may summarize authorized fragments for presentation only; it cannot verify, merge, score, or create a fragment.

## M. Rediscovery System

Rediscovery is new evidence about an existing lost/fragmented discovery, never creation of a replacement truth. Flow: find source -> record fragment -> verify against independent canonical sources -> link/reconstruct candidate -> preserve old and new readings -> record any reinterpretation/resolution event.

A rediscovered account may differ because evidence differs. It must not overwrite the original discovery or source event. Privacy and ownership rules apply to restricted archives and person-linked memories. UI language is “record recovered” or “reading revised,” not “unlocked.”

## N. Sect DNA Integration

Long-term sect identity can be modeled as:

`capabilities + values + history + relationships + traditions + scars + foreign influence`

Only capabilities and other existing deterministic state may affect mechanical systems under their current rules. History, values, scars, and foreign influence are evidence/context dimensions for deterministic candidate eligibility and presentation unless a separate design authorizes mechanical effects. Equal final capability values may produce different interpretations because the evidence histories differ.

Avoid fixed recipes. Candidate predicates should be authored as evidence requirements, not `mastery A + mastery B = discovery C`. One evidence history may support several readings; thresholds determine support sufficiency, not a fixed outcome.

## O. Legendary Discoveries

The implemented concept set is `Creation`, `Paradox`, `Fate`, `Infinity`, `Origin`, `Oblivion`, and `Rebirth`. They are evidence hypotheses, not progression-tree nodes, rarity tiers, or unlock recipes. `LegendaryDiscoveryService` consumes caller-selected canonical source IDs whose structured `legendary_evidence` facts name an explicit `generation_id`, evidence kind, polarity, bounded weight, and concept. The special concept key `*` is allowed only for a validated archive-loss scar; that generic scar can support concepts already evidenced by traditions/discoveries, but cannot create a candidate by itself. Generation IDs are source facts; the evaluator never infers generations from wall-clock years, names, prose, or actor order. Legacy history without generation/source annotations remains insufficient.

Eligibility requires at least three distinct generations; tradition evidence in at least two generations; discovery evidence in at least two generations; at least one historical scar; at least one independently sourced counter-evidence event; and a positive capped support-minus-counter score. Historical-scar evidence currently qualifies only from a committed archive-destruction event with recorded losses. Traditions must be established canonical tradition events; discovery evidence must be an established/discovered sect-evolution or lost-discovery lifecycle event; counter-evidence must be a separate canonical event with a structured counterevidence basis. Each source event can contribute to only one generation and one polarity per candidate. Per-generation/per-kind and total evidence caps limit repetition strategies.

Emergent output carries a deterministic advantage key and a paired vulnerability key. These are bounded historical options/risks recorded in the history projection, not direct combat/economy modifiers. Each advantage has an explicit countervulnerability, such as requiring verified sources to restore lost knowledge or leaving reconstructed traditions exposed to new counterevidence. If multiple concepts independently meet the evidence predicate, every eligible concept is marked `contested`; no score chooses a winner. No AI-generated reasoning, rarity roll, fixed mastery combination, or progression tree participates.

Persistence: migration `2026_10_21_0040_legendary_discoveries.py` adds the current legendary projection, source evidence links, and append-only evaluation snapshots. `LegendaryDiscoveryEvaluatedEvent` records all cited event IDs, generation IDs, support/counter scores, status, paired tradeoff keys, and ruleset version through the transactional outbox. Deterministic replay coverage is in `tests/unit/domain/test_legendary_discoveries.py` and `tests/integration/test_legendary_discoveries_postgres.py`.

## P. PvE Impact Design

Sites and discoveries may inform deterministic responses to exploration, famine, migration, plague, knowledge crisis, corruption, natural disaster, and civil conflict. They should unlock response options, information, relationships, or preparation—not direct power increases by default. Each response must consume explicit canonical facts and write a canonical outcome. This is future design; the Memory prototype has no PvE effect.

## Q. PvP and Shared-World Impact

Potential consequences include influence, prestige, recruitment reach, tradition spread, diplomacy, military readiness, knowledge access, legacy, and reputation. Apply only through established deterministic event systems, with exposure, cost, counterplay, and privacy controls. No discovery grants a dominant permanent advantage; recognition is contestable and lost access is not deletion of history. This is future design; the Memory prototype has no PvP effect.

## R. Anti-Meta Strategy

Prevent rushes to Creation/Fate/Paradox/Oblivion by avoiding fixed recipes and one-dimensional numeric thresholds. Require history across time, independent actors/sources, meaningful contradictions, site risk/access, and adaptive verification. Cap evidence contributions, deduplicate replay and fragments, expose counterplay, and keep all resolutions reversible where the underlying facts permit.

Do not punish efficient play with hidden arbitrary thresholds. Make predicates auditable in tests and source provenance; avoid publishing exact exploitable recipes as player-facing progress bars.

## S. Backend Architecture

Planned logical services, added only as needed:

- `HistoricalSiteService`: validates source events and materializes site lifecycle.
- `EvidenceReducer`: deterministic typed evidence extraction and bounded projection.
- `HypothesisGenerator` / `InterpretationEngine`: candidate predicates and provenance, no LLM decisions.
- `ContestResolutionEngine`: future explicit canonical resolution rules.
- `SiteEvolutionEngine` / `ScarEngine`: event-driven site/scar transitions.
- `LostDiscoveryEngine` / `RediscoveryEngine`: future availability and fragment reconstruction.

Ownership follows bounded contexts: world/site lifecycle owns site state; expedition owns attempt inputs/outcomes; event store owns canonical facts; sect evolution owns sect interpretation projection; API enforces principal/site visibility. The storyteller reads authorized committed facts only. Services do not mutate another aggregate without an explicit application transaction/command.

## T. Database Model

First production slice likely needs forward-only tables for `historical_sites` and site transition/event links; expedition/team input persistence may use a dedicated record keyed by idempotency/action ID. Artifact definitions and acquired artifact links need stable UUIDs. Keep owner/region indexes, source-event unique/idempotency constraints, lifecycle version, deterministic ruleset version, and visibility fields.

Store authoritative site/expedition inputs separately from read projections. Evidence/candidate JSON remains bounded only while volume and query patterns are small; move to normalized tables when independent filtering, retention, or shared-world authorization requires it. Product source families and player-selected rosters are decided; author migrations only after exact source predicates, visibility/access policy, and persistence ownership are specified.

## U. Event Flows

Site creation:

`approved canonical world event -> deterministic source predicate -> idempotent HistoricalSite + site-created projection/event`

Site change:

`canonical disaster/political/stewardship event -> validated lifecycle transition -> append transition fact -> update current site projection`

Expedition:

`select existing visible site + explicit team/leader -> validate ownership/eligibility -> persist idempotent attempt inputs -> deterministic resolver -> canonical outcome event/participants -> atomic site/evidence projection -> outbox -> derived chronicles`

Evidence/discovery:

`canonical facts -> typed EvidenceRecord -> independent support/contradiction reduction -> hypothesis/candidate projection -> none/single/contested`

Rediscovery later consumes authorized fragments and records a new canonical verification/reinterpretation event. No flow creates a site or discovery from generated prose.

## U.4 Lost Discoveries V1 Event Flow

`LostDiscovery` is a sect-scoped current-state projection keyed by `(sect_id, discovery_key)` and anchored to its original canonical source event. Its lifecycle is `unknown -> hypothesis -> discovery -> tradition -> legacy -> lost -> fragmented -> rediscovered`; `rediscovered` may later become `lost` again. Losing a discovery changes availability and state only. It never deletes or rewrites the original discovery or its source history.

Only dedicated canonical cause events advance the lifecycle: `discovery.hypothesis`, `discovery.milestone`, `discovery.forgotten`, `discovery.fragment.recorded`, `discovery.recovery.evidence`, and `discovery.rediscovered`. Generic event labels or narrative prose do not create these facts. Each transition stores its source event ID, deterministic event ID, prior/next state, and monotonically increasing version in `discovery_transitions`; the same transaction appends a `discovery.lifecycle.transition` event and outbox row.

`DiscoveryFragment` requires a canonical `discovery.fragment.recorded` source event and a non-empty structured content mapping. Content is stored as a canonical SHA-256 digest, not as trusted prose. `RecoveryEvidence` requires a separate canonical `discovery.recovery.evidence` source event, a supported evidence kind, same-sect provenance, and an existing fragment ID. The `discovery.rediscovered` transition is rejected unless at least one valid recovery evidence record cites a persisted fragment and comes from a different event than the transition itself. Replaying any source event returns the original deterministic transition/evidence IDs without duplicate rows.

Persistence: migration `2026_10_21_0038_lost_discoveries.py` creates `lost_discoveries`, `discovery_transitions`, `discovery_fragments`, and `discovery_recovery_evidence`. `LostDiscoveryService` owns transaction-level source validation and materialization; `src/wuxia/domain/discoveries/lifecycle.py` is the pure rules contract. PostgreSQL replay and evidence-rejection coverage is in `tests/integration/test_lost_discovery_postgres.py`.

```mermaid
flowchart TD
	A[Canonical discovery source] --> B[discovery.hypothesis]
	B --> C[discovery.lifecycle.transition: hypothesis]
	C --> D[discovery.milestone events: discovery / tradition / legacy]
	D --> E[discovery.forgotten]
	E --> F[discovery.lifecycle.transition: lost]
	F --> G[Canonical fragment-recorded event + structured digest]
	G --> H[discovery.lifecycle.transition: fragmented]
	H --> I[Separate canonical recovery-evidence event]
	I --> J{Evidence cites persisted fragment?}
	J -->|no| K[Reject; remain fragmented]
	J -->|yes| L[discovery.rediscovered]
	L --> M[discovery.lifecycle.transition: rediscovered]
	M -. forgotten again, preserving history .-> E
```

	## U.5 Contested Discovery Event Flow

	```mermaid
	flowchart TD
		A[Canonical source event with interpretation_evidence] --> B[Validate sect, discovery, candidate key, kind, polarity]
		B --> C[Persist immutable InterpretationCandidate and citations]
		C --> D[discovery.contest.candidate event plus outbox]
		C --> E[ResolutionEngine fixed weights and distinct-source scores]
		E --> F[Keep support and contradiction separately]
		F --> G[Outcome-specific canonical resolution-evidence event]
		G --> H{Explicit directive cites supported sources and passes outcome rules?}
		H -->|No| I[Reject; contest remains open]
		H -->|Yes| J[Persist deterministic resolution snapshot]
		J --> K[discovery.contest.resolved event plus outbox]
		K --> L[Consensus / Permanent Dispute / Schism / Synthesis]
		E -. score alone never selects outcome .-> L
	```

## U.1 Mobile PWA and Offline Policy

The game is expected to evolve as an installable mobile PWA. Historical-site UX must work at narrow phone widths, touch-first, and under intermittent connectivity without weakening server authority.

- The service worker remains read-only offline support. It must never queue or replay expedition selection, roster assignment, investigation, artifact recovery, site-state transition, or discovery-resolution mutations.
- The existing PWA uses a network-first cache allowlist for selected GET APIs and ignores other API routes. Do not add site or expedition API routes to that allowlist by default.
- **Current cache caveat:** `frontend/public/sw.js` presently places some user-scoped responses (`/api/v1/player`, `/api/v1/agents`, and relationship history) in an origin-wide cache. Account partitioning and account-switch isolation are not yet proven; logout and session expiry now purge the data cache (`frontend/lib/purge-user-cache.ts`) but only the session-expiry, sign-out, and account-change (`wuxia_cache_owner` mismatch) paths have e2e coverage; entries are not keyed per account. Do not claim private offline isolation, and do not add further user-scoped site/evidence responses to that cache until the cache boundary is hardened and tested.
- A future public-site-summary endpoint may be considered for offline reflection only if its payload is explicitly public, excludes owner/private evidence, memories, candidate support, and restricted artifact content, and has bounded version/expiry semantics.
- Sect-private site records, evidence fragments, actor-linked provenance, expedition eligibility, and interpretation candidate details remain authenticated online reads, including `GET /api/v1/sects/{sect_id}/historical-sites`. Do not put these payloads in the shared service-worker cache.
- Sprint 22 route, familiarity, and expedition-status reads are authenticated owner-scoped online data. API responses must use `Cache-Control: private, no-store`, browser requests must use `cache: "no-store"`, hide route and expedition details while offline, and never queue route creation, route selection, or traversal submissions.
- Online expedition commands use the existing server-side idempotency contract. Offline UI may save a local draft or show cached public site summaries, but submission requires connectivity and fresh server validation of site state, eligibility, ownership, and replay key.
- Mobile screens use touch targets of at least 44px, safe-area-aware navigation/sheets, readable event/provenance labels, and no requirement to inspect a wide graph or table. Source links must remain usable as navigable event/person pages.
- PWA installation/offline tests must first verify cache version upgrades, logout/account-switch isolation for existing user-scoped caches, no private site/evidence response cached, stale public summary labeling, and that offline mutation attempts do not appear committed.
- This requirement applies to future mobile packaging as well as today's installable web app; native-like offline UX must not weaken event ownership, idempotency, or private evidence boundaries.

## V. First Vertical Slice

Purpose: prove two sects with equal final capability values can produce history-distinct readings while preserving a contested alternative and a lost/rediscovered example.

Keep one site type: an archive ruin. One tradition: a scholar/archive tradition. One scar: archive fire. One contest: `living_legacy` versus `open_knowledge`. One rediscovery example: a recovered manuscript fragment that supports one candidate while the original archive evidence still supports the other.

Proposed phases:

1. A qualifying canonical archive-fire/world-history event creates one site idempotently; expedition is not involved in site creation.
2. Site becomes discoverable and the player selects an eligible leader/team to initiate an expedition against that existing site.
3. Successful resolver result with recovered artifact IDs produces a canonical event and evidence. Failure or no artifacts creates no knowledge evidence.
4. Reducer creates candidates from typed event/memory/site facts; two supported candidates remain contested.
5. A separately typed fragment event marks a lost record as rediscovered while preserving original event IDs and contest status.

Counterfactual test: equalize mastery/capability state at the end of two fixtures, vary only source event/fragment history, and assert distinct candidate support/provenance. Do not add PvE/PvP effects in this vertical slice.

The product choices are fixed: only the five approved canonical source families create sites, and the player selects the expedition roster/leader. The typed family predicates, site/evolution persistence, canonical `historical_site.created` and `historical_site.evolved` events, archive-fire projection, family-specific origin projection worker, and owner-scoped site read route are implemented. Existing archive-fire is the only pre-existing source producer wired end-to-end; discovery/collapse/war/migration producers must emit their dedicated typed origin events with the required structured facts. Ordinary generic discoveries and expeditions cannot create sites.

## W. Acceptance Criteria

- Expeditions cannot create sites; only approved canonical history handlers can.
- Every site and transition resolves to canonical event IDs and has replay-stable identity.
- Actor, site visibility, and expedition roster are validated server-side.
- Same command/event replay cannot duplicate sites, outcomes, artifacts, or evidence.
- Only structured successful artifact recovery qualifies for knowledge evidence.
- Evidence and interpretation expose support, contradiction, time, actor, and source provenance within bounds.
- Independent candidate support remains contested; no AI or numeric tie-break selects truth.
- Lost/rediscovered records retain original history and add new provenance rather than overwriting it.
- UI distinguishes absent legacy data, insufficient evidence, single reading, and contested readings.
- No direct power bonus, automatic schism, or shared-world consequence is introduced by the initial slice.
- Migrations are forward-only and owner/visibility boundaries have API tests.
- PWA offline behavior caches only approved public read summaries; private evidence is not cached and no expedition/discovery mutation is queued offline.

## X. Long-Term Roadmap

1. **Producer integration:** invoke `SiteOriginEventProducer.record_source_outcome` from the owning verified-discovery, collapse, war-resolution, and migration-settlement workflows once those gameplay workflows exist. The typed source writer and worker projection are implemented; no prose or generic event label may synthesize qualifying facts.
2. **Persistence:** site identity/lifecycle and player-selected expedition command inputs with ownership checks, idempotency, and replay tests are implemented for the current slice.
3. **Materialization:** the worker invokes deterministic resolution and writes canonical outcome/discovery events, participants, memories, relationship changes, site state, and outbox rows atomically. Artifact acquisitions are recorded in discovery payloads rather than a normalized inventory table.
4. **Evidence breadth:** add only producer-backed interpretation kinds/predicates; preserve distinct support and contradiction sources.
5. **Historical knowledge lifecycle:** loss, fragments, recovery evidence, and rediscovery are implemented; future work includes authorized read APIs and history reconstruction.
6. **Player experience:** site dossier/planner, evidence trail, contest history, and privacy-aware source links.
7. **Shared world/PvE/PvP:** separate designs for site competition and counterplay; no automatic power meta.
8. **Operations:** measure storage, projection size, replay duration, query authorization, and worker costs before expanding taxonomy or granularity.

## U.6 Contested Discoveries V1

`DiscoveryContest` is one per persisted `LostDiscovery`. `DiscoveryContestService.record_candidate` requires a stable lowercase candidate key and canonical source events in the discovery's sect. Each source must declare exactly one matching `interpretation_evidence` item containing discovery ID, candidate key, evidence kind, and polarity. Candidate identity/citations are immutable; a changed reading requires a new key. Evidence kinds and weights are fixed in `src/wuxia/domain/discoveries/contests.py`: primary record (3), verified fragment (2), independent record (2), witness testimony (1). For each candidate, only the maximum weight per canonical source event and polarity is counted. At least two distinct supporting events and positive net score are required for independent support. Contradictions are retained separately.

Resolution is never inferred from scores. `record_resolution_evidence` validates actor ownership and the proposed outcome against the current candidate evidence, then appends a typed outcome event (`discovery.contest.resolution.consensus`, `.permanent_dispute`, `.schism`, or `.synthesis`). `resolve` revalidates the event kind, contest, evidence-source IDs, and supported candidate set before writing the resolution snapshot and `discovery.contest.resolved`. Consensus requires exactly one supported candidate; permanent dispute retains every supported candidate; schism explicitly names at least two supported readings; synthesis cites at least two supported components and a separately supported synthesized candidate with source evidence drawn from those components. No AI reasoning, numeric winner selection, automatic schism, or gameplay effect is produced.

Migration `2026_10_21_0039_discovery_contests.py` persists contests, immutable candidates, canonical citations, and resolution snapshots. Candidate and resolution canonical events/outbox rows are written atomically with projections. Replay keys are deterministic from discovery/candidate identity or resolution idempotency key; exact replay returns the original IDs, while changed content under a reused identity is rejected. PostgreSQL replay coverage is in `tests/integration/test_discovery_contests_postgres.py`; deterministic scoring/outcome coverage is in `tests/unit/domain/test_discovery_contests.py`.

```mermaid
flowchart TD
	A[Same-sect canonical event with structured interpretation_evidence] --> B[Validate discovery, candidate, evidence kind, polarity]
	B --> C[Persist immutable candidate and cited event links]
	C --> D[discovery.contest.candidate plus outbox]
	C --> E[Fixed weighted scoring by distinct source event]
	E --> F[Preserve support and contradiction separately]
	F --> G[Outcome-specific canonical resolution-evidence event]
	G --> H{Explicitly cites supported candidates and source evidence?}
	H -->|No| I[Reject; keep contest open]
	H -->|Yes| J[Persist ruleset-versioned resolution snapshot]
	J --> K[discovery.contest.resolved plus outbox]
	K --> L[Consensus / Permanent Dispute / Schism / Synthesis]
	E -. score never chooses truth .-> L
```

## U.7 Legendary Discoveries Event Flow

```mermaid
flowchart TD
	A[Canonical tradition / discovery / archive scar / counter-evidence events] --> B[Explicit legendary_evidence facts include generation IDs]
	B --> C[Validate source family, sect, generation, polarity and scar predicate]
	C --> D[Cap duplicate evidence per source, generation and kind]
	D --> E[Require 3 generations, multi-generation traditions/discoveries, scar and counter-evidence]
	E --> F[Deterministic concept scoring with fixed ruleset]
	F --> G{One or more concepts eligible?}
	G -->|No| H[Persist insufficient evidence evaluation]
	G -->|One| I[Persist emergent LegendaryDiscovery]
	G -->|Several| J[Persist all as contested; select no winner]
	I --> K[Paired advantage and vulnerability keys]
	J --> K
	K --> L[Canonical legendary_discovery.evaluated event and outbox]
	F -. Never infer from prose, calendar time, or a progression tree .-> G
```

## U.8 World History Engine V1

`WorldHistoryEngine.record_evidence` is the source-owner boundary. A producer supplies a persisted same-sect canonical event ID, entity ID, explicit source-generation ID, evidence kind, polarity, and bounded weight. The engine requires the exact matching `world_history_evidence` declaration on that source event, then validates the source/entity relationship for sites, committed archive-loss scars, persisted fragments, legendary evaluations, rediscoveries, established traditions, or structured counter-evidence. Untagged events and prose contribute nothing. Evidence IDs derive deterministically from source/entity/generation/type/polarity; replay does not duplicate the evidence row or canonical evidence event.

At a real cohort boundary, the sect owner calls `open_generation` with a new generation ID and explicit ancestor IDs. Empty lineage, self-ancestry, and non-owner calls are rejected. Readiness re-fetches each evidence row's canonical source and verifies its sect, simulation date, deterministic evidence ID, exact declaration, and source-family predicate; a stale, orphaned, mis-scoped, or mismatched row cannot support an ancestor. Every ancestor must have at least one qualifying row; a supported ancestor never legitimizes another unsupported ID. Opening and direct projection reject the entire invalid lineage rather than silently filtering it, and projection receives only the rows that passed this validation. The stable `world.generation.opened` event records the lineage. In the same transaction, `HistoryReducer` filters to those source generations, deduplicates and bounds evidence, `LegacyProjector` rebuilds the per-generation legacy projection, and `HistoricalImpactEngine` derives cited future options and vulnerabilities. Future impacts are context-only and do not mutate combat, economy, ownership, or progression.

An operator with authorized read-only database access can inspect explicitly supplied IDs without creating facts or projections:

```bash
WORLD_HISTORY_READONLY_URL='<authorized-asyncpg-url>' .venv/bin/python scripts/report_world_history_lineage.py \
  --sect-id '<sect-uuid>' --actor-id '<owner-uuid>' --generation-id '<new-generation-uuid>' \
  --ancestor-id '<ancestor-uuid>'
```

Repeat `--ancestor-id` for each candidate. `supported` means at least one same-sect evidence row passes canonical-source, date, identity, declaration, and family-predicate validation; `rejected` means self-ancestry or same-sect rows exist but none qualify; `unavailable` means no same-sect row, including IDs that may belong to another sect. This does not discover or infer generations, prove player value, authenticate a command-line operator independently of database access, or authorize a player route. The command runs its query in a read-only transaction. Without authorized environment access and explicit production IDs, actual source readiness remains unmeasured.

The persisted lifecycle is `canonical source event -> validated HistoryEvidence -> world_history_evidence -> explicit world.generation.opened -> HistoryReducer -> LegacyProjector -> HistoricalImpactEngine -> generation legacy/impact projections and canonical events`. Tables `world_history_evidence`, `world_history_legacy`, and `future_generation_impacts` are introduced by `2026_10_21_0041_world_history_engine.py`. Canonical projection kinds are `world.history.evidence.recorded`, `world.history.legacy.projected`, and `world.history.impact.projected`; all use the transactional outbox. Existing source adapters cover historical-site creation, committed archive loss, fragments, legendary evaluations, rediscovery transitions, established traditions, and counter-evidence. A source that lacks an explicit generation/evidence declaration contributes nothing. The archive-fire producer may attach a concept-neutral scar fact only when its owner provides `historical_generation_id` and loss is recorded.

```mermaid
flowchart TD
	A[Canonical source event] --> B[Owner validates source-specific fact and generation]
	B --> C[record_evidence checks exact world_history_evidence declaration]
	C --> D[Persist evidence link + world.history.evidence.recorded/outbox]
	D --> E[Owner opens generation with explicit ancestor IDs]
	E --> F[world.generation.opened event]
	F --> G[HistoryReducer deduplicates and bounds selected lineage]
	G --> H[LegacyProjector writes rebuildable legacy]
	H --> I[HistoricalImpactEngine writes cited future options/vulnerabilities]
	I --> J[Legacy and impact projection events/outbox]
	J --> K[Future cohort receives historical context only]
	B -. Missing tag or invalid source .-> L[No evidence contribution]
```

Tests: `tests/unit/domain/test_world_history_engine.py` and `tests/integration/test_world_history_engine_postgres.py`.

## U.2 Implemented Expedition Resolution Flow

`POST /api/v1/sects/{sect_id}/historical-sites/{site_id}/expeditions` validates the current visible site, owner, selected leader, unique roster, and sect ownership. It stores an idempotent `expedition_submissions` row and returns `202 submitted/pending`. The worker claims pending rows with row locks and `SKIP LOCKED`, locks each site, rechecks private-site ownership and readiness, and records stable blocker codes instead of inventing absent inputs. An expedition can only reference a site created by one of the approved source families.

Resolution leaves a submission pending when its same-sect canonical site source is missing, undated, or later than the run's simulation date. A regional/world site with a foreign origin also remains pending: visibility of the site does not establish that its profile and evidence may be disclosed, and event-store causal parents remain same-sect. A disclosure and cross-sect provenance policy is needed before enabling that case. Submission eligibility on backlogged runs remains unresolved: submissions record a wall-clock `submitted_at`, not an approved canonical simulation date; this check does not establish when a submission or later site-state changes became eligible.

The resolver accepts only schema-version 1 site profiles. Combat power uses the existing realm combat formula with a zero random roll and only explicit persisted `combat_power` skill modifiers; generic skill categories are not treated as mastery. Mastery requires an exact `latent_affinity` category/value match to the site's primary affinity. Mentorship requires reciprocal, selected-roster `MENTOR`/`DISCIPLE` relationship rows. Investigation progress is clamped to the documented preparation multiplier. The outcome event records the submission hash, source site event, site/profile versions, each member's power sources, mastery evidence, mentor-edge IDs, multipliers, artifact IDs, outcome, and resulting site version.

One transaction appends the stable UUID5 expedition event and (only on successful artifact recovery) a causally linked discovery event to `world_events` and the transactional outbox; writes corresponding `events` and participant projections; applies deterministic relationship interactions and their provenance-bearing relationship events; creates memories linked to their source event; and marks the submission resolved with its outcome and event IDs. Successful resolution of an existing declining/ruined site emits a separate site-evolution event to `recovered`; the expedition is never an origin. Replaying a resolved submission creates no additional effects. Failed attempts leave the site in its prior V1 state; blocked inputs remain pending and are retried fairly.

Current limits: site profile authoring remains explicit and is not generated from prose; generic character attributes and a health/injury state model do not exist, so they are not fabricated. Artifact acquisitions are recorded in discovery payloads rather than a normalized inventory table. The worker records the existing deterministic evaluator's prestige/affinity values as outcome facts, but does not mutate a dedicated prestige or affinity balance because no such canonical resource projection is defined here. No random reward selection occurs.

### Authored Route Traversal (Sprint 22)

`GET /api/v1/sects/{sect_id}/historical-sites/{site_id}/routes` and its `POST` counterpart are gated by the two default-off route flags. Route creation is owner-authorized and limited to one stable route per eligible existing site. Expedition submission optionally carries a route ID; the existing player-selected leader and roster remain authoritative and the server snapshots every selected member's current Exploration state and route familiarity. Route duration is bounded to 900-43,200 seconds; the integer rule applies at most a 5% reduction from pre-award Exploration, and grouped eligibility uses the slowest selected member. These snapshots are immutable after acceptance.

Route endpoints additionally require the site's canonical source event to belong to the requesting sect. A regional/world-visible foreign-origin site may remain visible in site listings, but its route listing, route creation, and route-bearing submissions are rejected with `CROSS_SECT_ROUTE_PROVENANCE_UNSUPPORTED`; visibility alone cannot satisfy the event store's same-sect causality boundary. The worker defensively terminal-blocks previously persisted foreign-source submissions without fabricating a simulation date or emitting a traversal event.

The route worker leaves early submissions pending, then revalidates route/site readiness and roster ownership at the persisted deadline. A blocked traversal does not establish familiarity and does not resolve the ruin investigation. A successful traversal records actual traversers and a canonical source event; first familiarity is keyed by `(agent_id, route_id)`, independent of roster and route version. The first successful visit may add +1 Exploration, capped at 100; known routes can be traversed without novelty growth. The traversal event, outbox, familiarity, growth ledger, and receipt update share one transaction and stable replay identity. Disabling new route submissions must not disable exact committed retries or compatible workers draining already accepted snapshots.

The owner-scoped development read exposes Exploration only from validated canonical traversal provenance. The UI distinguishes route-pending/blocked/completed from expedition resolution and presents the submitted eligibility snapshot separately from worker completion. It does not derive outcomes, growth, or schedule changes client-side. Private route/status payloads stay uncached and hidden offline. Local browser evidence does not substitute for database proof; the separate isolated PostgreSQL acceptance now covers the worker path, replay, concurrency, cap, and rollback. Neither establishes staging/load or player acceptance.

### Perception Detection (Sprint 23, default-off clues and active hazards)

Route creation optionally accepts only `detection_kind: clue|hazard`; additional fields, including `detection_threshold`, are rejected. A clue is a qualifying same-sect canonical `site_origin_facts` record whose exact subject, region, owner, visibility, kind and family predicates match the existing site. `SiteOriginEventProducer.record_source_outcome` may explicitly record integer `perception_difficulty` (0–100) in those source facts; there is no fallback difficulty or automatic caller. The server derives threshold and bounded content, never from prose or client-authored subjects. Missing/invalid difficulty returns `DETECTION_RULE_UNAVAILABLE`, not unconditional rejection of valid sources.

The explicit internal `SiteOriginEventProducer.record_site_hazard` command records `SiteHazardRecordedEvent` (`historical_site.hazard_recorded`) through the existing event store/outbox in the caller-owned transaction. It does not create a site or run from route/expedition authoring. Its `site_hazard_facts` contains exact `site_id`, `subject_id`, `region_id`, `origin_sect_id`, `visibility_scope`, boolean `public_exposure`, `hazard_type: unstable_passage`, boolean `active`, and source-authored integer `perception_difficulty` (0–100). The site and canonical origin must already exist in the same sect, and the actor must own or belong to that sect. Regional/world scope requires explicit exposure. The owning deterministic system must decide the hazard before invoking this command; historical damage, danger tier, names, prose and AI never imply an active hazard. The command has no automatic gameplay caller.

Hazard route authoring/new attempts validate the latest canonical hazard state for the exact site (occurrence time, then stream version); inactive, mismatched or missing facts fail closed. Only `active: true` yields an `active_site_hazard` detection fact. Stable command identity is `uuid5(NAMESPACE_URL, "wuxia:site-hazard-v1:{sect_id}:{idempotency_key}")`; same-key different payloads are rejected by the event store. No existing route fact can be replaced. Once accepted, the worker validates the cited immutable source rather than a later hazard-state event, preserving drain/replay semantics. This records detection only, with no Survival mitigation, injury, damage or safety guarantee.

`PERCEPTION_DETECTION_ENABLED` and `NEXT_PUBLIC_PERCEPTION_DETECTION_ENABLED` default off. When enabled, the UI offers an optional clue/hazard choice without threshold inputs, and a rostered investigator only for a server-returned route with a fact. The server revalidates its current source before accepting an attempt, then snapshots pre-award Perception and the immutable fact/ruleset; blank selection skips detection. Unknown facts/content are never previewed.

Detection uses the inclusive integer comparison (`pre-award Perception >= authored threshold`). The worker verifies the snapshotted fact against its canonical source without recalculating accepted Perception or deadlines. A miss reveals no fact identity, category, subject or content. The first serialized confirmed detection records the actual detector and fact ID; only it may grant +1 Perception, capped at 100. Later competing detectors report known and receive no growth; there is no random/highest-stat selection. Confirmed/known results include structured content and canonical source links, not inferred narrative. Detection does not imply recovery, Discovery, mitigation, or expedition completion. Event/outbox, receipt, growth, familiarity, and result share one transaction. Private reads remain `Cache-Control: private, no-store`, `cache: "no-store"`, online-only, and outside the service-worker allowlist.

Migration `2026_12_22_0059` adds Perception checks, metadata, snapshots, and one-per-route receipts; `0060` adds structured clue facts; corrective `2026_12_29_0061` extends the check to explicit active hazards without rewriting accepted rows. Optional JSONB columns bind Python None as SQL NULL. New attempts require valid canonical source difficulty; legacy accepted snapshots still drain and marker-only results remain content-free. This is local default-off implementation, not approved balance or rollout. PostgreSQL hazard/API/migration acceptance is pending the independently run database gate; mocked browsers/unit tests are not database proof.

## U.3 Historical Sites V1 Event Flow

```mermaid
flowchart TD
	A[Canonical source outcome] --> B[Typed root event with structured source facts]
	B --> C[Transactional outbox]
	C --> D[SiteOriginEventProducer validates and emits stable historical_site.origin event]
	D --> E[Family predicate and visibility validation]
	E -->|qualifies| F[HistoricalSite current-state row]
	F --> G[SiteEvolution origin ledger row]
	G --> H[historical_site.created + historical_site.evolved canonical events]
	H --> I[Transactional outbox and replay-safe consumers]
	I --> J[Owner-scoped site read model]
	J --> K[Optional player-selected expedition]
	K --> L[Canonical expedition result]
	L -->|successful recovery| M[SiteLifecycle transition to recovered]
	M --> N[SiteEvolution row + historical_site.evolved event]
	L -. never creates .-> F
```

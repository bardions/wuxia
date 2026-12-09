# Chronicles of the Unknown AI Context

This document is the fastest context handoff for AI tools operating on this repository.

Sprint 6 Historical Sites V1 (2026-10-21): `src/wuxia/domain/sites/lifecycle.py` defines the only origin families (disaster, verified discovery, terminal collapse, resolved war impact, established migration), explicit source facts, and the five lifecycle states (`active`, `declining`, `ruined`, `lost`, `recovered`). `SiteOriginEventProducer.record_source_outcome` emits stable typed root events for verified discovery, collapse, war impact, and migration settlement; the worker derives site-origin events only from those root kinds and qualifying structured facts. Existing generic discovery/conflict events are never upgraded by label. Archive-fire uses its existing producer. `HistoricalSiteService` idempotently materializes sites plus append-only `SiteEvolutionORM` provenance and canonical created/evolved events. Expeditions may only transition an existing site to recovered. Migration head: `2026_10_21_0037_historical_site_origin_family_check.py`. Architecture/event-flow diagram: `docs/architecture/historical-sites-discoveries-and-expeditions.md` Section U.3. PostgreSQL replay coverage: `tests/integration/test_historical_sites_postgres.py`.

Sprint 7 Lost Discoveries V1 (2026-10-21): `src/wuxia/domain/discoveries/lifecycle.py` defines the eight-state lifecycle and deterministic fragment digest/recovery contracts. `LostDiscoveryService` persists current state, append-only transitions, structured fragments, and source-linked recovery evidence; rediscovery requires a separate canonical evidence event citing an existing fragment. Generic prose/events cannot satisfy recovery. Original discoveries remain recorded when their lifecycle enters `lost`. Canonical cause events are typed (`discovery.hypothesis`, `discovery.milestone`, `discovery.forgotten`, `discovery.fragment.recorded`, `discovery.recovery.evidence`, `discovery.rediscovered`). Migration `2026_10_21_0038_lost_discoveries.py`; replay tests: `tests/integration/test_lost_discovery_postgres.py`; architecture flow: Section U.4 of `docs/architecture/historical-sites-discoveries-and-expeditions.md`.

Sprint 8 Contested Discoveries (2026-10-21): `src/wuxia/domain/discoveries/contests.py` defines cited `InterpretationCandidate` records, `DiscoveryContest`, fixed evidence weights, distinct-source support, and `ResolutionEngine`. `DiscoveryContestService` validates same-sect canonical `interpretation_evidence` facts; outcome-specific canonical directives are required for consensus, permanent dispute, schism, or synthesis. Score alone never selects truth; each resolution stores citations, scores, and ruleset version, and emits `discovery.contest.resolved`. Migration `2026_10_21_0039_discovery_contests.py`; PostgreSQL replay: `tests/integration/test_discovery_contests_postgres.py`; domain tests: `tests/unit/domain/test_discovery_contests.py`; event flow: architecture Section U.5.

Sprint 9 Legendary Discoveries (2026-10-21): `src/wuxia/domain/discoveries/legendary.py` evaluates seven concepts from explicit canonical `legendary_evidence`, including generation IDs. Requirements: 3 distinct generations, traditions in 2+, discoveries in 2+, committed archive-loss scar, and independent counter-evidence, with caps and deduplication. Archive-fire may attach a concept-neutral scar fact when the owner supplies `historical_generation_id`; generations are never inferred. Emergent and contested outputs carry paired advantage/vulnerability keys and do not directly change combat/economy. `LegendaryDiscoveryService` persists citations/evaluation snapshots and emits `legendary_discovery.evaluated`. Migration `2026_10_21_0040_legendary_discoveries.py`; tests: `tests/unit/domain/test_legendary_discoveries.py`, `tests/integration/test_legendary_discoveries_postgres.py`; architecture: Section U.7.

Sprint 10 World History Engine (2026-10-21): `src/wuxia/domain/history/engine.py` defines `HistoryReducer`, `LegacyProjector`, and context-only `HistoricalImpactEngine`. `WorldHistoryEngine.record_evidence` requires exact same-sect canonical `world_history_evidence` source declarations and explicit generation IDs. `open_generation` records owner-supplied ancestor IDs in a stable `world.generation.opened` event, then transactionally projects bounded legacy and sourced future options/vulnerabilities without gameplay mutation. Migration `2026_10_21_0041_world_history_engine.py`; tests: `tests/unit/domain/test_world_history_engine.py` and `tests/integration/test_world_history_engine_postgres.py`; architecture lifecycle: Section U.8.

Sprint 11 lineage integrity (2026-11-19): generation opening and direct projection revalidate canonical source ownership, date, evidence identity, declaration, and source-family predicate for every explicit ancestor; mixed valid/unsupported lineage fails closed, and projections consume only validated evidence. `scripts/report_world_history_lineage.py` reports only explicitly requested owner-scoped IDs in a read-only transaction. Focused replay, rollback, and no-gameplay-mutation checks pass on a disposable local PostgreSQL database. Actual production lineage remains unmeasured without authorized access and real IDs; no generation UI or rollout is authorized.

## Current Handoff (2026-12-02)

- Latest Sprint 12 execution: full Ruff/MyPy, forward-only migration policy, deployment hardening, staged and complete-candidate whitespace checks passed. Backend unit suite: 1,220 passed. All PostgreSQL integration tests on a private disposable PostgreSQL 16 cluster: 93 passed, 0 skipped. Frontend typecheck, production build and validation build passed; visual tests 54 passed, notifications 2 passed, and the full browser suite 143 passed / 1 skipped. The single browser skip is not PostgreSQL acceptance evidence.
- Schema drift initially reported 237 operations and now reports none on a freshly upgraded PostgreSQL 16 database. Migration-defined JSONB columns use JSONB ORM mappings; domain enums retain Python enum conversion over migrated VARCHAR columns; `UTCNaiveDateTime` stores UTC instants in migrated TIMESTAMPTZ columns while preserving the application’s naive-UTC representation. No migration or physical schema was changed. A populated partial-to-head upgrade from revision `2026_09_02_0005` preserved seeded player, sect, agent, event and memory data, JSON values, enum strings and timestamp instants; `alembic check` passed afterward. Deployed-schema state remains unknown.
- Sprint 12's latest recorded technical gates pass, but it is not signed off. On 2026-12-02, `bash scripts/check_feature_freeze.sh HEAD` passed for current HEAD `a7c1097`; this supersedes the older 33-path result for that HEAD range only. It does not approve a future candidate or establish freeze-owner approval/enforcement. Candidate creation authorization, a reviewed candidate SHA, and rerunning required gates against that exact SHA remain outstanding. The worktree contains pre-existing documentation and subsequent Sprint 13 edits; do not silently include them in a candidate.
- Sprint 13 preflight on 2026-12-02 found the staging resource group but Azure returned `ResourceNotFound` for `wuxia-api-staging`. No resources were provisioned or deployed. Local scheduler-mode/deployment-wiring and backend admin authorization unit gates passed; these do not prove hosted behavior. The rehearsal report now fails a separate activity check for zero Chronicle attempts while reporting the rate as `n/a`; its cohort target is declared, not measured. Sprint 13 remains blocked pending the Sprint 12 candidate, approved infrastructure, and actual hosted rehearsal and recovery evidence.
- Sequencing direction (2026-12-02): prepare Sprint 14 and continue approved implementation work before Azure staging, hosted testing, and participant/release acceptance. Keep focused local engineering verification; do not waive feature-freeze, semantic, ownership, or source prerequisites. Sprint 13 and Sprint 14 acceptance remain open and move to the final release gate after implementation sprints. See the sequencing adjustment in `docs/architecture/living-chronicle-next-evolution-sprint-plan.md`.
- Sprint 14 local implementation: the forgot-password UI now clearly says password recovery is unavailable and that no reset email was sent; the unimplemented submission flow was removed. Focused Playwright and frontend typecheck pass; the page was visually checked at 390x844 and 1440x900. Product approval, paired-flag clean-account review, participant sessions, Azure staging, and release acceptance remain open/deferred.
- Sprint 15 dossier implementation (2026-12-03): the existing agent profile now sorts participant-linked events by canonical chronology and presents the latest returned event as a source-linked recent moment, not a milestone or active thread. It labels the sect feed as bounded recent history, shows participant role/date, and distinguishes profile loading/failure/stale/offline/empty states. Follow-up review added semantic headings to loading/error states and stale wording when cached player data has no sect. No API, schema, migration, attribute, or growth producer changed. `cd frontend && npm run typecheck` passed; focused profile view-model and route Playwright checks passed (5 tests), including roster/player-read failures and 390x844/1440x900 no-overflow checks. Browser review used sanitized fixture data. This is engineering complete only; player research, Azure staging, and Sprint 12-14 release gates remain open.
- Sprint 18 local implementation (2026-12-03): chronicle fact-budget sizing excludes declared `research_focus`, so it cannot change selected event IDs/order; BFF forwards backend `Cache-Control`; research retry identity now persists regardless of focus flag. The mocked close/reload retry case passes with the frontend focus flag both off and on, preserving the same actor/focus/key; no API backend was available, so this is not backend proof. Targeted backend unit tests (115), Ruff, frontend typecheck, and both isolated retry Playwright cases pass. The PostgreSQL migration-required fixture now gates destructive tests on explicit disposable-target approval, matching database URLs, expected database/schema, Alembic head, and required tables; the idempotency test observes an actual lock wait, and the worker test submits via HTTP with a test clock. None of those PostgreSQL tests ran because no approved target was supplied, and the fixture does not establish the full migration chain from empty database. Real BFF/API/worker response-loss proof, migration-chain acceptance, candidate identity, Product/Narrative approval, player acceptance, and deployment remain open. Both focus flags stay off.
- Expedition review found cross-sect causal and site chronology hazards. Foreign-origin submissions now remain pending with an explicit profile-disclosure blocker; missing, undated or future-dated site origins also remain pending, without rolling back daily runs. Same-sect resolution and replay remain supported. Canonical submission-date and later site-state eligibility remain unresolved; no date is inferred from timestamps.
- Sprint 7 is test-only until Product/Narrative approves a known record and canonical loss source. `LostDiscoveryService` now requires a same-sect persisted initiating person and projects that person onto lifecycle transition events; the PostgreSQL fixture covers two contributors, per-transition replay, fragment digest, independent recovery evidence, and unattributed-source rejection. No production loss caller, read route, UI, or rollout was added.
- Sprint 8 has no approved transmission producer, explicit lineage/cohort IDs, or Sprint 7 product acceptance. The public dossier now returns absent identity/title/stage as null, lists only explicitly recorded traditions, and does not infer traditions from mastery, halls, or schools. API tests cover absent lineage; typecheck and empty-dossier Playwright passed. No contributor/generation facts were created.
- Sprint 9 remains offline/test-only. Legendary evaluator tests now cover an independent counter-evidence tie that remains `insufficient`; 11 domain tests passed. No sanitized player history, retention cohort evidence, ship decision, or player-facing legendary label exists.
- Sprint 10 refers to the already implemented World History Engine, not a second engine. A conditional integration/readiness follow-on is proposed in `docs/architecture/living-chronicle-next-evolution-sprint-plan.md`. The PostgreSQL fixture checks generation opening/replay do not mutate Qi, Momentum, mastery, or identity state; the full PostgreSQL integration suite passed on a private disposable PostgreSQL cluster.
- Across Sprints 7-10, canonical events remain authoritative; test UUIDs are fixtures, not product evidence. Do not infer sources, generations, contributors, relationships, memories, rarity, or retention from prose, timestamps, or synthetic data. No production lineage writes or UI claims are approved.
- Earlier Sprint 12 diagnostics and individual fixes are historical. The current gate results and remaining candidate-approval blockers are recorded at the top of this handoff; do not use old test counts or whitespace findings as current status.

## Holistic Audit Delta (2026-12-02)

Validation date for this section: **2026-12-02**. This section supersedes older mixed-status summaries when they conflict.

### Canonical current reality (implemented / partial / unreachable / proposed / deferred)

- **Implemented**
  - Daily deterministic production and replay protections are wired in `DailySimulationProducer` and exercised in PostgreSQL integration tests (`src/wuxia/application/daily_simulation_producer.py`, `tests/integration/test_daily_world_postgres.py`).
  - Story Issue read and interaction routes exist with ownership checks and typed response contracts (`src/wuxia/api/v1/sects.py`).
  - Frontend BFF mutation/auth flow with CSRF validation and refresh retry is implemented (`frontend/app/api/backend/[...path]/route.ts`).
- **Partially implemented**
  - Story Issue lifecycle is implemented in code and tests, but remains rollout-gated by default-off flags and pending moderated acceptance evidence (`src/wuxia/core/config.py`, `tests/unit/api/test_story_issue_api.py`, `docs/architecture/living-chronicle-sprint-0-readiness-record.md`).
  - Living Chronicle Phase 1 implementation exists locally, but product acceptance, enabled-flag live rerun, and staging proof remain open (`docs/architecture/living-chronicle-next-evolution-sprint-plan.md`, `docs/architecture/living-chronicle-sprint-0-readiness-record.md`).
- **Unreachable (for players in default deployment config)**
  - Story Issue endpoints and founding response route are intentionally unavailable when `story_issues_enabled=false` (default) (`src/wuxia/core/config.py`, `tests/unit/api/test_story_issue_api.py`).
  - Story Issue Today UI is intentionally absent when `NEXT_PUBLIC_STORY_ISSUES_ENABLED=false` (`frontend/tests/e2e/routes.spec.ts`).
- **Proposed (not yet acceptance-proven)**
  - Moderated comprehension and next-day recall thresholds for the people-first opening remain proposed research gates (`docs/architecture/people-before-sect-playtest-protocol.md`).
- **Deferred**
  - Shared-world expansion, diplomacy depth, and broader realm systems remain post-alpha direction, not current alpha gate scope (`docs/package/13_MVP_ROADMAP.md`, `docs/package/01_PROJECT_VISION.md`).

### Feedback evidence inventory and limitations

- **Recorded player feedback**
  - 10-player closed-alpha post-mortem findings are documented as historical evidence (`docs/package/26_CLOSED_ALPHA_ROOT_CAUSE_ANALYSIS_2026-09-21.md`).
  - 5-player qualitative signal set is documented and explicitly labeled non-population evidence (`docs/package/19_PRODUCT_EVOLUTION_STATUS.md`, `docs/architecture/people-before-sect-sprint-plan.md`).
- **Not yet recorded**
  - Playtest #3 protocol exists, but recruitment/sessions/results are still outstanding (`docs/architecture/people-before-sect-playtest-protocol.md`).
  - Living Chronicle Phase 1 moderated acceptance and next-day follow-up remain outstanding (`docs/architecture/living-chronicle-sprint-0-readiness-record.md`).
- **Synthetic/test-only evidence**
  - Local fixture accounts and rehearsal artifacts are operational/test setup evidence, not player-behavior outcomes (`artifacts/people-before-sect-playtest-accounts.json`, `artifacts/rehearsal-reports/*`).

### Near-term goals vs long-term vision

- **Near-term (alpha stabilization):** prove story-first daily-loop comprehension, consequence legibility, rollout-gated Story Issue safety, and environment-correct release confidence (especially BFF/backend wiring and staging rehearsal evidence) (`docs/architecture/frontend-backend-integration-handoff.md`, `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`).
- **Long-term (unchanged vision):** emergent sect legacy and shared-world pressure remain the product direction after alpha proof, without replacing deterministic canonical authority (`docs/package/01_PROJECT_VISION.md`, `docs/package/13_MVP_ROADMAP.md`).

### Top immediate recommendations (context-only, no roadmap replacement)

1. Treat feature-flagged Story Issue behavior as **conditional** until enabled-flag live rerun + moderated evidence are attached.
2. Keep operational proof separate from player-value proof: synthetic rehearsal reports cannot close comprehension/retention gates.
3. Keep `FASTAPI_INTERNAL_URL` as a release-time correctness gate for BFF routing; do not rely on local fallback defaults for production claims.
4. Preserve historical sections below for traceability, but use this section and the current handoff as canonical status.
5. Before any alpha expansion claim, attach fresh evidence for: (a) staging rehearsal, (b) default-off vs enabled-flag behavior, and (c) participant comprehension outcomes.
### Previously verified implementation fixes

The following implementation notes retain targeted historical verification results. Current aggregate gate results are listed above.

- Fixed a sect-action lifecycle persistence defect: the production repository now accepts the stable resolution event ID and preserves status/timing/completion instead of silently retrying with defaults. Daily production explicitly rejects an alliance without a target and a missing canonical event. Disposable-PostgreSQL daily, lifecycle, Story Issue, outbox, site, legendary, and relationship tests passed (43), including delayed execution only when due and replay safety. Previously persisted lifecycle rows may be inconsistent; review canonical evidence before repair or rollout, and do not infer missing facts or backfill automatically.
- Sect-action JSON UUIDs now reject malformed stored values rather than silently treating them as absent. The event-store session append accepts a read-only event sequence, with mixed site/expedition event lists explicitly typed. Focused lifecycle/action tests passed (53), site/expedition tests passed (23), and disposable PostgreSQL passed action lifecycle (4) and migrated event-store/site tests (19); changed-file Ruff passed.
- Fresh-account founding choices now use the latest committed simulation date or the unique canonical opening event's stored simulation date, matching the founding-situation policy. They persist that date on the response and next scene and pass it to the relationship event; missing or ambiguous opening provenance fails explicitly before spending Momentum. The formerly failing full founding journey now passes on disposable migrated PostgreSQL; 31 founding, auth, site, and admin-metrics integration tests and 43 focused unit tests passed. A later daily-world/founding PostgreSQL run passed 14 tests. No date is derived from an event timestamp.
- Storyteller responses without token usage now log and raise `StorytellerError`, allowing the existing deterministic daily failure fallback without fabricated token counts. Prompt expressions match the staged AST after inlining the local style variable.
- Frontend Node 22 typecheck/build passed. CI-mode E2E passed (143 passed, 1 skipped), the notification slice passed (2), and visual tests passed (54) using the existing Story Issue-enabled validation build. Browser fixtures now include canonical source links and simulation dates; CI runs the validation build separately after the normal build.
- Sprint 12 is not signed off: historical technical results are green, and the current HEAD freeze check passes, but explicit freeze-owner approval/enforcement, authorization to create a candidate commit, and review plus verification of that exact candidate SHA remain open as recorded above.

## Historical Snapshot (2026-09-11, retained for traceability)

This section is historical context. If any item below conflicts with **Current Handoff (2026-11-23)** or **Holistic Audit Delta (2026-12-02)**, treat the newer sections as authoritative.

Sprint 1 daily-world proof (2026-10-19): `DailySimulationProducer` now runs inside `DailySimulationWorker.commit_and_finalize` before gameplay commit. It seeds missing role-based initial goals, runs all eligible agents through the existing pure decision rules with run-date time/zero noise/seeded target ordering, and persists meditation/rest/alliance facts to canonical world events, event projections, outbox, relationship changes, and source-linked memories. Existing events short-circuit replay before deciding. Production is sect-locked, chronological, and savepoint-protected; Chronicle retries do not rerun committed gameplay. Delayed bond signals use the relationship change ledger, and scoped relationship jobs cannot lease another sect's work. PostgreSQL proof is `tests/integration/test_daily_world_postgres.py`: fresh roster Days 1-3, determinism, replay, partial rollback, narration failure/fresh-session recovery, chronology, date-correct signals, scope and lease recovery. No live AI/provider or deployment claim: proof uses the real deterministic Chronicle pipeline offline. Goal advancement, skills, combat, breakthroughs, and resource settlement are not implemented by this producer. See `docs/architecture/daily-simulation-pipeline.md` for the verified diagram and owner map. Migration head is unchanged at `2026_10_14_0034`.

Sprint 2 consequence visibility (2026-10-19): owner-scoped `GET /api/v1/events/{event_id}/consequences` resolves older events exactly and returns same-sect explicit event links, relationship changes, persisted source-linked memories, event Chronicles, journals, and day-run Chronicles with their exact day-selected canonical event IDs. The Cause and Effect Timeline is the single detail surface; narrative context is labeled separately from canonical causes. Relationship reasons show structured interaction kind, before/after scores, and recorded hook. Memory, relationship, decision, discovery, identity and Chronicle surfaces link to source events where IDs exist; unavailable provenance is not inferred from prose. The service-worker cache remains unchanged/offline-only for no consequence route. Tests: `tests/unit/api/test_event_consequences.py`, `tests/integration/test_event_consequences_postgres.py`, and Playwright consequence-visibility/Story Thread route slices. Automated tests establish linkage/rendering, not comprehension; moderated participant validation is specified in `docs/architecture/consequence-visibility-audit.md` and remains outstanding. No gameplay rules changed.

Sprint 3 attachment audit (2026-10-19): `docs/architecture/character-attachment-audit.md` traces the five founding roles from authored introduction through explicit relationships, source-linked memories, turning points, and conditional outcomes. People/Lineage shows only persisted mentor/disciple bonds and latent-affinity values; dossier role labels use `deriveAgentRole`; Arrival Letter preserves `founding_order`; profile memory reads request the endpoint's existing maximum of 50. Character timelines expose the persisted participant role; relationship empty states distinguish no change row from no bond; Story Threads states that scheduled steps are not exposed and shows only recorded events. These are visibility-only changes. Witness-memory generation, relationship completeness, full lifetime memory history, and moderated evidence that players care remain gaps; do not claim a playtest result from automated coverage.

Sprint 4 Chronicle quality (2026-10-20): `ChroniclePipeline` uses deterministic severity/type/event-linked memory/event-linked relationship/discovery/feud/specialization/participant/founding weights, then greedily fits a bounded event set with type and unseen-cast coverage. Memory candidates are source-event validated (same sect, persisted event, before run end), bounded, input-order stable, capped at 30/day and 3/agent, and used for ranking/journals. Selected recollections enter the daily LLM prompt separately and may only appear as exact `Owner remembers: summary` attribution; grounding rejects paraphrased, unattributed, source-less and unselected memory claims. The owner-scoped agent memory API provides stable offset pages up to 50 and the profile can page through saved rows. Journals omit relationship state whose last event is not selected. Oversized facts no longer stop later fitting candidates; exact duplicate paragraphs are removed after grounding; unsupported default tomorrow pressure, consequence claims and questions are removed. Tests cover pipeline/prompt/grounding/worker and memory pagination, plus PostgreSQL daily-world integration. See `docs/architecture/chronicle-quality-audit.md`. No gameplay or persistence schema change; actual retention remains unmeasured.

Strategic documentation update:
- early-game emergent progression & systems specification (21 affinities, 21 unlockable halls, 5-member founding roster, combat model, split vs grouped expeditions): `docs/package/25_EARLY_GAME_EMERGENT_PROGRESSION_SPECIFICATION.md`
- ALPHA-15 26-Realm Cultivation Ladder and deterministic combat power curve implemented in `src/wuxia/domain/cultivation/__init__.py` (Power = RealmBase * AttrMult * MasteryMult * TraitMult * RelMult * RollMult)
- ALPHA-16 Cultivation prestige multiplier and prestige-driven recruitment tiers implemented in `src/wuxia/domain/cultivation/prestige.py` (PrestigeGain, SectRenownTiers, RecruitQualityDistribution)
- ALPHA-21 Realm Discovery & Sect Recognition State Machine implemented in `src/wuxia/domain/sect/discovery.py` (`unknown` -> `rumor` -> `recognition` -> `discovery` -> `contact` -> `relationship`)
- ALPHA-22 Ancient Ruins & Expedition Exploration State Machine implemented in `src/wuxia/domain/expeditions/` (Ruin lifecycle, Knowledge Artifacts, mentor protection, Split vs. Grouped deterministic outcome evaluation)
- ALPHA-22 expedition resolution is production-wired through `ExpeditionResolutionService` and the worker; it consumes explicit profiles, emits replay-safe canonical outcomes/discoveries, relationship changes and memories, and never creates a site. An expedition may evolve an existing eligible site to `recovered`.
- Canonical Historical Sites V1 is documented in `docs/architecture/historical-sites-discoveries-and-expeditions.md`: only disaster, verified-discovery, terminal-collapse, resolved-war-impact, and established-migration source families qualify; expeditions never originate sites. `SiteLifecycle` supports exactly `active`, `declining`, `ruined`, `lost`, and `recovered`. `HistoricalSiteService` writes deterministic site rows, append-only `SiteEvolutionORM` provenance, and canonical created/evolved events. Private origins require sect ownership; public scope requires explicit exposure.
- Sect Evolution profile v1 is a read-only deterministic projection from bounded canonical sources, documented in `docs/architecture/emergent-sect-identity.md`. It exposes initiated committed `KNOWLEDGE/research` evidence, reciprocal event-backed `MENTOR`/`DISCIPLE` rows, up to 256 allowlisted sect-evolution discovery transitions, and per-sect canonical treaty fulfillment events. All values retain source provenance. Generic discovery, proposals, treaty status rows, and snapshots do not count. Code audit found no production exploration writer, scar materializer, archive-inspection producer, or treaty breach writer; those fields remain unavailable. Treaty worker logic has unit coverage; PostgreSQL atomicity/replay validation is pending Docker availability in WSL. No profile table/scheduler or gameplay authority is added.
- Source producer status: archive-fire is the existing owner-validated disaster producer and projects transactionally. Dedicated typed origin events and worker projectors are implemented for verified discovery, terminal collapse, resolved war, and established migration; their owning source-domain producers still need wiring. Do not qualify generic discovery/conflict/arrival events by label or prose. Migration `2026_10_21_0036_historical_site_lifecycle.py` adds the five-state lifecycle constraint, origin family, and append-only evolution ledger. PostgreSQL replay coverage: `tests/integration/test_historical_sites_postgres.py`.
- Expedition profile limits: explicit schema-versioned site profiles remain required; absent/invalid profiles stay blocked. Combat uses persisted cultivation/skill modifier facts with zero random roll. No generic attributes, health/injury state, normalized artifact inventory, or canonical prestige/affinity balance is invented. See the architecture document's U.2 for the exact resolution contract.
- ALPHA-23 Story-Driven Sect Tournaments & Bracket Resolution implemented in `src/wuxia/domain/tournaments/` (Martial Circuit, Doctrine Debate, elimination bracket progression, upset detection, prestige and relationship consequence generation)
- ALPHA-24 Inter-Sect Diplomacy Treaties & Regional Influence Engine implemented in `src/wuxia/domain/diplomacy/` (Non-Aggression Pacts, Trade Agreements, Research Unions, Defensive Alliances, breach evaluation, regional landmark influence mapping)
- ALPHA-25 Historical Archive, Seasonal Snapshots & Full Realm UI implemented in `src/wuxia/domain/archive/`, `src/wuxia/application/archive_service.py`, `frontend/components/diplomacy/`, and `frontend/components/archive/` (Multi-year seasonal world snapshots, epoch summaries, scheduled worker plane snapshot jobs, chronicle regional authority overlays, interactive frontend diplomacy screen `/diplomacy`, and timeline archive screen `/archive`)
- Current audit correction: ALPHA-25 is domain/UI-complete but not yet release-complete. Diplomacy/archive persistence, FastAPI routes, migration coverage, normal worker scheduling, canonical aggregation, and live-mode Playwright coverage remain required before claiming production readiness.
- P0 implementation progress: diplomacy/archive persistence models, forward-only migrations `2026_09_15_0015_realm_archive_diplomacy.py` through `2026_09_15_0019_npc_decision_persistence.py`, authenticated read routes, idempotent treaty proposals with canonical event/outbox emission, canonical archive aggregation, idempotent seasonal snapshot writes, and a 90-simulated-day worker boundary are implemented and locally verified.
- NPC persistence & scaling: `NpcSectDecisionORM` records deterministic NPC choices; `WorkerPlane.run_npc_decisions_once` updates relation pressure; population scaling benchmarks at 50, 100, and 500 sects pass via `scripts/rehearse_npc_population_cohorts.py` (>145k decisions/sec).
- BFF refresh concurrency: verified in Playwright (`frontend/tests/e2e/admin-authorization.spec.ts`) proving concurrent 401s trigger single-flight token rotation.
- D1/D7 alert thresholds: `D1_RETURN_RATE` and `D7_RETURN_RATE` alert evaluation and `npc_events_generated` KPI rows are live in `MetricsService` and admin operational dashboard.
- Local Alembic migration head is `2026_09_15_0019`; full backend suite is green (320 passed); all 17 frontend Playwright tests pass.
- Alpha release risk register is maintained in `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`; the remaining release proof is external staging active rehearsal and production synthetic workflow execution.
- daily decision layer now includes explicit split and grouped expedition strategy choices in the UI, with canonical Momentum costs of 18% and 12% respectively, matching the current deterministic action model
- next additive decision layer: public prestige contests, with a canonical cost of 22% Momentum and the explicit goal of strengthening recognition pressure and rivalry signaling without introducing a new economy or hidden class system
- prestige contest consequence projection now derives bounded recruitment reach (`local`, `regional`, `renowned`) and a 1.0x-1.5x prestige multiplier from public recognition and rival pressure; it remains deterministic and event-derived
- immediate next escalation layer: retaliation events when negative relations persist under espionage or competition pressure; these events are deterministic and map to counter-intelligence work without creating a second combat ladder
- the next additive escalation after retaliation is a public feud event for sustained hostile rivalry, producing public honor stakes, relationship drift, and future challenge pressure without a detached PvP loop
- feud resolution is now deterministic and canonical: `public_win`, `public_loss`, `truce`, or `long_feud` all produce a shared payload with public-recognition delta, prestige gain, elder/disciple mission progression chance, and recruit prestige tier
- feud resolution event emission path is implemented via `RivalSectService.resolve_and_emit_feud`, materializing canonical `EventORM` (`EventType.CONFLICT`, `system="rival_sect_feud"`), `RivalSectDailyEventORM`, and outbox entries, while `ChroniclePipeline` prioritizes and renders the resolution into daily chronicles and agent bamboo slip journals
- the next escalation after the feud is a sect conflict event when normalized hostility stays extreme, representing the wider institutional rupture that emerges from months of public humiliation, infiltration, and retaliation
- universal AI engineering & cost optimization playbook: `docs/ai/universal-ai-cost-and-architecture-playbook.md`
- principal project review (2026-09-11): `docs/package/24_PRINCIPAL_PROJECT_REVIEW_2026-09-11.md`
- comprehensive post-alpha roadmap and implementation plan: `docs/package/22_LIVING_REALM_ROADMAP.md`
- momentum, session, and retention vision update: `docs/package/23_MOMENTUM_SESSION_RETENTION_VISION.md`
- cost-minimization roadmap for alpha through 1.0: `docs/architecture/cost-minimization-roadmap.md`
- AI storyteller prompt engineering & token efficiency optimization: `docs/architecture/ai-storyteller.md`
- frontend UI & UX mobile-first architecture and new player orientation guide: `.github/agents/frontend-ui-designer.agent.md`, `.github/skills/frontend-ui-designer/SKILL.md`, `frontend/components/layout/app-shell.tsx`, `frontend/components/onboarding/new-player-guide.tsx`
- custom sect naming on registration and in-game renaming endpoint (`PATCH /api/v1/sects/{sect_id}/name`) implemented and verified across backend and UI
- ALPHA-11 founding roster provisioning is implemented in `src/wuxia/application/auth_service.py`: new registration creates exactly 1 Sect Master, 1 Founding Elder, and 3 Qi Condensation Disciples; role and latent-affinity metadata live in `agents.traits`, and provisioning is idempotent
- ALPHA-12 core wiring is implemented: `SECT_DNA_DIMENSIONS` defines exactly 21 canonical weapon, elemental, and discipline dimensions; `SectEvolutionScoringService` accepts deterministic `agent_rows`; daily simulation loads agent traits before applying evolution state. Legacy `diplomacy` and `defense` tracks remain compatible but are outside the canonical 21-vector.
- ALPHA-12 event/action mappings are implemented in `SectEvolutionScoringService`: existing canonical training, breakthrough, discovery, diplomacy, espionage, competition, and agent action values reinforce DNA with bounded deterministic weights through the current simulation event path.
- ALPHA-13 dynamic hall discovery is implemented in the same service: `HALL_RULES` requires a DNA score of 100 plus a matching canonical milestone event, persists hall keys in `SectIdentitySummary.discovered_halls`, and materializes idempotent `discovery` events. There is no manual hall selector or construction action.
- Emergent school formation is implemented in the same projection: each discovered hall counts matching milestone history, and the third matching event emits an idempotent school discovery with `hall_key` provenance. Tradition formation remains the next progression layer.
- Emergent tradition formation is now implemented in the same projection: three matching school-era milestones persist `school_history` and emit an idempotent tradition discovery with hall and school provenance.
- Composite identity reinforcement is now implemented: a live composite identity increments the supporting school history while it remains sustained, and canonical `composite_drift` events fire when the public identity loses support and is displaced.
- Public recognition reinforcement and historical drift are now implemented: repeated public-facing events reinforce the school and tradition history, while routine time passes gradually decay the same historical signal through a cron-style drift model when the sect stops receiving recognition.
- Local Postgres verification remains the next operational proof gate when Docker is available in WSL; use `infra/docker/docker-compose.yml` and port `5433` before rerunning the seeder and Postgres registration integration test.

Completed and verified in the current branch:
- deterministic sect evolution state, scoring, and persistence
- mastery evolution ladder implemented across `individual -> lineage -> school -> tradition -> sect_identity`
- canonical discovery and drift event materialization for mastery and composite identity
- emergent sect identity layer with derived tradition scores, public identity naming, and canonical `identity` / `identity_drift` events
- event-driven chronicle reveal anchoring from canonical discovery events
- sect evolution read endpoints with identity history and trend summaries
- admin sect evolution metrics (daily, trend, by-sect comparison, dashboard)
- admin operational dashboard metrics with threshold-based alert rows for queue lag, chronicle reliability, and retention signals
- chronicle failure-rate alert semantics hardened: no-attempt windows now report `n/a` when `chronicle_attempts == 0` instead of forcing false 100% failure interpretation
- admin-only rehearsal bootstrap endpoint added for synthetic throughput cohorts: `POST /api/v1/admin/events/rehearsal/seed-sects`
- production throughput proof root causes identified and fixed in branch: enqueue overflow from unsigned 64-bit deterministic seeds exceeding Postgres `BIGINT`, plus duplicate chronicle outbox insertion on worker retry causing failed rows to age into readiness lag
- player notification inbox with persisted per-player read-state (`acknowledged_at`, `dismissed_at`)
- notification ergonomics layer with batch acknowledge/dismiss endpoints and page/page_size defaults
- canonical engagement telemetry events for chronicle opens and notification interactions (`player_engagement_events`)
- migration chain advanced to `2026_09_07_0014_metrics_table_backfill.py`
- dedicated worker runtime implementation for closed alpha (`src/wuxia/application/worker_plane.py`, `src/wuxia/worker.py`)
- worker runtime settings and script entrypoint (`wuxia-worker`) for dedicated Container App execution
- staging/production deploy workflows now include dedicated worker app update/deploy steps
- staging worker deploy defaults to shadow mode (`WORKER_SHADOW_MODE=true`) for burn-in safety
- staging burn-in helper script added: `scripts/staging_worker_shadow_burn_in.sh`
- production North Europe repair is now validated live: PostgreSQL password drift and stale `DB-URL` values were corrected, the Key Vault secret was synchronized across API/worker/migration job, the latest revisions were restarted, and `/readyz` is currently returning `status: ready` with all dependency checks green

Closed alpha execution plan (minimum scope):
- `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`
- this document is the source for priority matrix, sprint sequencing, exact launch backlog IDs, DoD, launch checklists, postponed scope, and stop-building point

Closed alpha worker execution architecture:
- `docs/architecture/worker-execution-plane-closed-alpha.md`
- this document is the source for worker topology, leasing, advisory lock usage, lifecycle state machine, failure recovery, idempotency boundaries, telemetry, and rollout strategy

Resolved in this branch:
- SQLAlchemy overlap warning for `SectORM.qi_allocations` and `QiAllocationORM.sect` was closed by explicit bidirectional `back_populates` mapping

## Sprint in Progress: "Make the world feel alive, then prove it"

### Operational proof path
The live rehearsal and throughput proof workflow is executed via operational scripts and `wuxia-ops`:

- runner: `scripts/staging_alpha_rehearsal_report.sh`
- report renderer: `scripts/render_alpha_rehearsal_report.py`

The current production-facing next step is to redeploy the worker timezone normalization fix and rerun the same proof gate. The operational success criteria are: `/readyz` green, outbox lag within threshold, no dead-letter backlog, and `chronicle_attempts > 0` on the metric date.

The auth inputs for the proof run are:

```bash
export ACCESS_TOKEN="<from /api/v1/auth/login or /api/v1/auth/refresh>"
export REFRESH_TOKEN="<from the same auth flow>"
export ADMIN_API_KEY="$(az keyvault secret show --vault-name <staging-kv> --name ADMIN-API-KEY --query value -o tsv)"
```

This keeps the live proof workflow reproducible and ensures the repo keeps a single operational source of truth.

Current staging deployment blocker for continuation:
- `scripts/check_staging_rehearsal_access.sh` fails because `wuxia-api-staging` is not present in the staging resource group
- attempted Container App creation failed with ACR image pull `UNAUTHORIZED`
- remediation is documented in `docs/deployment/azure-container-apps-runbook.md` using `az containerapp registry set --identity system` plus `AcrPull` role assignment for API and worker identities

This sprint stays inside the closed-alpha scope guardrail:
- story-first dashboard and landing-state refresh: daily life should open with the question "What happened today?"
- Living Chronicle frontend implementation plan: `docs/architecture/frontend-living-chronicle-implementation-plan.md`; use it as the canonical UI sequencing and product-fit contract
- first-session onboarding: explain the daily emotional loop in 60 seconds, not as a feature list
- rehearsal report and threshold review: validate lag, chronicle latency, dead-letter pressure, and daily return behavior against alpha gates
- operational health tuning: outbox, worker, and chronicle reliability remain the core proof target
- retention telemetry pass: track chronicle opens, notification interactions, and return behavior with canonical engagement events
- admin/security boundary validation: keep admin and internal routes protected and confirm deployment drift checks remain green

Product balancing direction update:
- Momentum 2.0 design is now documented as optional leverage with baseline daily completion not requiring step input
- target session envelope remains 10 to 30 minutes for meaningful daily play, with 30 to 90 minute engaged sessions focused on understanding and flexibility rather than dominant power gain
- roadmap and backlog now include explicit no-wait and casual-versus-engaged fairness requirements

Scope guardrail:
- no major gameplay systems
- no broad diplomacy or PvP work
- no large world expansion
- no deep economy redesign
- no substantive new content breadth
- add only features that clearly improve story value, retention, or operational trust

## Project Summary

Chronicles of the Unknown is a deterministic cultivation sect simulator.

Core loop:
- activity ingestion generates Momentum
- Momentum is the primary daily percentage-based sect resource
- agents run deterministic decisions
- events are persisted to canonical event history
- AI generates narrative surfaces from committed facts

Activity-ingestion roadmap note:
- the currently implemented path is direct step submission into the backend
- future Android Health Connect and Apple HealthKit sync should use the additive server-authoritative design in `docs/architecture/mobile-health-platform-integration.md`

Hard rule:
- AI is for storytelling only and must never decide gameplay outcomes.

Legacy note:
- Qi is retained only as a deprecated compatibility layer for older state and historical interfaces.
- the active runtime, API contract, and documentation should treat Momentum as the canonical resource
- culture packs remain presentation-only and do not alter rules or resource semantics

## Current Runtime Architecture

- API framework: FastAPI (async)
- Data: PostgreSQL + SQLAlchemy async
- Migrations: Alembic (forward-only policy)
- Event sourcing: append-only `world_events`
- Outbox: retry/dead-letter workflow in `event_outbox`
- Storytelling: Azure OpenAI behind infrastructure boundary
- Specialization layer: sect identity biases event generation, relationship pressure, memory emphasis, story-chain cadence, and chronicle tone without adding new mechanics
- Evolution layer: repeated sect priorities create hidden affinities that surface as masteries or composite identities without manual class selection or irreversible choices
- Mastery evolution layer: each mastery now deepens from individual talent into lineage, school, tradition, and eventual sect-identity status through repeated deterministic reinforcement
- Discovery event layer: mastery and composite threshold crossings now materialize as canonical `discovery` events with replay-safe deterministic ids
- Identity layer: active sect identity now emerges from derived tradition scores built from disciples, elders, traditions, goals, story pressure, and event history without manual selection
- History-interpretation prototype (2026-10-12): `src/wuxia/domain/sect/evidence.py` extracts deterministic, replay-stable evidence from canonical death events, validated explicit context tags, participant roles, and same-event memory hooks. Generic `DISCOVERY` events do not imply knowledge; death loss is attributed only to witnesses or retained as unattributed event evidence. Scheduled research may emit explicit knowledge evidence only when the request assigns a sect-owned `acting_agent_id`, persisted as the canonical event's `INITIATOR`; the action-lifecycle worker updates the bounded identity projection in the same transaction. Older unassigned requests remain untagged. Independently supported `living_legacy` / `open_knowledge` readings remain `contested`, with no automatic gameplay effect. The owner-scoped evolution API and `/sect/evolution` UI expose candidate/source provenance and preserve contested/absent states.
- Evidence producer contract: `evidence_types` is a JSON array of at most 8 exact `EvidenceKind` values; optional `evidence_qualifier` is a lowercase identifier (max 40 characters), participant roles and memory types use domain enums, and memory importance must be finite numeric input. Invalid/prose-like values are ignored.
- Producer wiring status: scheduled research completion now emits `evidence_types=["knowledge"]` with `evidence_qualifier="research"` only when an explicitly assigned, sect-owned actor is recorded as `INITIATOR`; its event and evidence projection commit atomically in the action-lifecycle worker. Death events and same-source memory hooks remain additional evidence sources. Generic `DISCOVERY` alone is not knowledge evidence because it also describes arrivals and social rescues.
- Producer attribution note: Daily Decisions now offers a sect-scoped optional research leader selector and submits `acting_agent_id`; leaving the selector blank preserves legacy unassigned behavior. The actor choice is retained across retries. Expedition actions remain untagged: scheduled completion does not select/persist a ruin, team, or outcome and does not invoke `evaluate_expedition_outcome`.
- Ruins integration status: `src/wuxia/domain/expeditions/ruins.py` contains a deterministic pure resolver, but no production ruin persistence, canonical ruin creation source, authenticated selection contract, or runtime caller exists. Treat ALPHA-22 as a domain prototype, not live outcome production. Before adding tables/endpoints, decide how ruins enter the canonical world and whether the player chooses eligible team members or server rules assign them. Then persist ruin/team/leader inputs and materialize outcomes canonically. Only success with recovered artifact UUIDs may emit knowledge evidence.
- Drift layer: later counter-signals and missing reinforcement now decay prior identities and can emit canonical drift-oriented `discovery` events
- Chronicle reveal layer: the chronicle pipeline appends deterministic mastery and composite-identity reveal text from persisted sect evolution state
- Event-driven reveal timing: when a sect evolution discovery event is present in the selected event stream, chronicles and sect evolution reads now use that canonical event as the reveal anchor
- Identity-event history: sect evolution reads now expose stage regression context such as `prior_stage` and `is_drift` so UI surfaces can distinguish discovery from receding identity
- Trend summary layer: sect summaries and sect evolution reads now expose a compact `identity_trend` projection derived from the current summary and latest canonical identity event
- Metrics layer: admin daily metrics now include sect evolution discovery, drift, and composite-reveal counts derived from canonical identity events
- Trend layer: admin trend reads now expose time-bucketed sect evolution discovery, drift, and composite-reveal points across date ranges
- Comparison layer: admin metrics now expose per-sect sect evolution discovery and drift summaries for cross-sect comparison
- Dashboard layer: admin metrics now expose ranked rising sects and drifting sect alerts for compact review
- Operational alerts layer: admin metrics now expose threshold-aware alerts for outbox lag, failed/dead-letter pressure, chronicle latency/failure rate, and retention-signal drop detection
- Notification layer: player-facing notifications now project canonical sect evolution discovery and drift events into an inbox read surface
- Notification state layer: player notifications now persist per-player `acknowledged_at` and `dismissed_at` read state without mutating the underlying canonical sect evolution events
- Engagement telemetry layer: chronicle reads and notification acknowledge/dismiss actions now emit canonical engagement events consumed by retention metrics
- Mobile health roadmap layer: future Health Connect and HealthKit ingestion remains input-only, with raw sample import, canonical normalization, duplicate protection, and server-side Momentum calculation documented in `docs/architecture/mobile-health-platform-integration.md`
- Boundary decision: sect evolution, specialization, and skill progression remain adjacent deterministic systems; they share signals but do not directly overwrite one another's canonical state
- History evidence is an interpretation projection, not a replacement for the fixed hall/school/tradition/composite path. Canonical events remain authoritative; the Memory evidence trail is implemented in `/sect/evolution`. Historical backfill, lost-discovery/rediscovery, generic site evidence/fragments, and PvE/PvP effects are not implemented.
- Hosting target: Azure Container Apps only
- Alpha frontend scaffold: `frontend/` (Next.js 15, TypeScript, Tailwind, shadcn-compatible tokens, TanStack Query)
- Frontend architecture and design system: `docs/architecture/frontend-alpha.md`
- Frontend authentication UX: `docs/architecture/frontend-auth-ux.md`
- Dashboard and Chronicle UX: `docs/architecture/frontend-dashboard-chronicle-ux.md`
- Agent Profile UX: `docs/architecture/frontend-agent-profile-ux.md`
- Relationships and Gossip UX: `docs/architecture/frontend-social-ux.md`
- Sect Evolution UX: `docs/architecture/frontend-sect-evolution-ux.md`
- Daily Decisions UX: `docs/architecture/frontend-daily-decisions-ux.md`
- Frontend-backend integration handoff: `docs/architecture/frontend-backend-integration-handoff.md`
- Auth reliability and Notifications implementation: `frontend/app/api/backend/[...path]/route.ts`, `frontend/app/notifications/`, `frontend/components/notifications/`
- Frontend data access conventions: `frontend/lib/query-keys.ts`, `frontend/lib/hooks.ts`; Daily Decisions preview: `POST /api/v1/sects/{sect_id}/actions/preview`

## Security Model

- Access token + refresh token family model
- Refresh rotation with reuse detection
- Principal ownership checks for sect and agent mutations
- Server-side access-token validation checks:
  - active user status
  - non-revoked token family/session
  - player-account linkage consistency
- Public read endpoints are tenant-scoped to authenticated principal ownership

## Key API Surfaces

Public and v1 routers both exist, with `/api/v1` as canonical.

Implemented high-value routes:
- auth: `/api/v1/auth/register|login|refresh|logout`
- player notifications: `/api/v1/notifications`
- notification summary: `/api/v1/notifications/summary`
- acknowledge notification: `POST /api/v1/notifications/{event_id}/acknowledge`
- dismiss notification: `POST /api/v1/notifications/{event_id}/dismiss`
- batch acknowledge notifications: `POST /api/v1/notifications/acknowledge/batch`
- batch dismiss notifications: `POST /api/v1/notifications/dismiss/batch`
- sect evolution read: `/api/v1/sects/{sect_id}/evolution`
- sect identity timeline: `/api/v1/sects/{sect_id}/identity-history`
- public sect dossier and long-horizon recall: `/api/v1/sects/{sect_id}/public-dossier`
- recognized rival sects: `/api/v1/diplomacy/rivals`
- canonical realm discovery feed: `/api/v1/realm/world-feed`
- simulation: `/api/v1/simulation/daily/enqueue`
- simulation finalization: `/api/v1/simulation/daily/runs/{run_id}/finalize`
- completion processor: `/api/v1/simulation/daily/completions/process`
- relationship interactions: `/api/v1/relationships/interactions`
- activity ingestion: `POST /api/v1/steps` (current simple path; legacy-compatible payload naming still present)

Planned additive activity-ingestion direction:
- future sync-session endpoints for Health Connect and HealthKit should remain separate from the legacy `POST /steps` contract until mobile sync behavior, duplicate handling, and fraud review are validated
- admin replay/outbox/metrics:
  - `/api/v1/admin/events/replay`
  - `/api/v1/admin/events/outbox/health`
  - `/api/v1/admin/events/outbox/dead-letter/{outbox_id}/requeue`
  - `/api/v1/admin/events/rehearsal/seed-sects`
  - `/api/v1/admin/events/metrics/daily`
  - `/api/v1/admin/events/metrics/operational-dashboard`
  - `/api/v1/admin/events/metrics/sect-evolution-trend`
  - `/api/v1/admin/events/metrics/sect-evolution-by-sect`
  - `/api/v1/admin/events/metrics/sect-evolution-dashboard`

## Critical Files by Concern

API and DI:
- `src/wuxia/main.py`
- `src/wuxia/api/public.py`
- `src/wuxia/api/v1/router.py`
- `src/wuxia/api/dependencies.py`

Auth:
- `src/wuxia/api/v1/auth.py`
- `src/wuxia/application/auth_service.py`
- `src/wuxia/core/security.py`

Simulation and narrative:
- `src/wuxia/application/simulation_service.py`
- `src/wuxia/application/sect_evolution_service.py`
- `src/wuxia/domain/sect/evidence.py` (bounded evidence extraction and Memory interpretation)
- `src/wuxia/domain/sect/models.py`
- `docs/architecture/mastery-evolution.md`
- `src/wuxia/application/chronicle_pipeline.py`
- `src/wuxia/application/chronicle_service.py`
- `src/wuxia/application/relationship_service.py`
- `src/wuxia/domain/agents/memory_rules.py`
- `src/wuxia/domain/agents/memory_hooks.py`
- `src/wuxia/domain/events/story_chain_rules.py`
- `src/wuxia/infrastructure/database/orm/story_event_chains.py`

History-interpretation follow-up order:
1. Wire and test exact deterministic predicates for the approved source families; keep a family disabled where canonical producers lack its required structured facts.
2. Add owner-scoped site persistence and player-selected eligible roster/leader/strategy inputs; then integrate `ExpeditionOutcome` into a canonical event materializer. Only successful outcomes with recovered artifacts may emit knowledge evidence.
3. Design historical backfill and lost-discovery/rediscovery semantics independently. Keep canonical events authoritative and defer gameplay effects or schism automation to a separate deterministic design and test plan.

Event store and outbox:
- `src/wuxia/infrastructure/event_sourcing/postgres_event_store.py`
- `src/wuxia/infrastructure/event_sourcing/outbox.py`
- `src/wuxia/infrastructure/database/orm/world_events.py`

Notification read-state projection:
- `src/wuxia/infrastructure/database/orm/player_notifications.py`

Engagement telemetry:
- `src/wuxia/infrastructure/database/orm/player_engagement_events.py`
- Canonical event types now include `chronicle_open`, `decision_completed`,
  `return_after_consequence`, `relationship_history_loaded`,
  `notification_acknowledge`, and `notification_dismiss`.
- `return_after_consequence` is emitted from a later chronicle read only when a completed
  decision exists in the prior seven days and the signal has not already been recorded that day.
- `relationship_history_loaded` describes the dashboard/API fetch and must not be interpreted
  as deliberate player intent.

Migrations:
- `alembic/script.py.mako`
- `scripts/check_forward_only.py`
- `alembic/versions/2026_09_02_0001_auth_and_simulation_pipeline.py`
- `alembic/versions/2026_09_02_0002_event_store_hardening.py`
- `alembic/versions/2026_09_02_0003_daily_chronicles_and_journals.py`
- `alembic/versions/2026_09_02_0004_relationship_story_opportunities.py`
- `alembic/versions/2026_09_02_0005_memory_engine_fields.py`
- `alembic/versions/2026_09_02_0006_story_chain_engine.py`
- `alembic/versions/2026_09_04_0008_sect_evolution_state.py`
- `alembic/versions/2026_09_04_0009_player_notification_state.py`
- `alembic/versions/2026_09_04_0010_outbox_processing_leases.py`
- `alembic/versions/2026_09_04_0011_auth_abuse_protection.py`
- `alembic/versions/2026_09_07_0012_sect_action_idempotency.py`
- `alembic/versions/2026_09_07_0013_player_engagement_telemetry.py`
- `alembic/versions/2026_09_07_0014_metrics_table_backfill.py`

Deployment:
- `infra/docker/Dockerfile`
- `.github/workflows/ci.yml`
- `.github/workflows/deploy-staging.yml`
- `.github/workflows/deploy-production.yml`
- `docs/deployment/azure-container-apps-runbook.md`
- `scripts/staging_dry_run.sh`

Shared-world and post-alpha product direction:
- `docs/architecture/world-interaction-system.md`
- `docs/architecture/post-alpha-shared-world-expansion.md`
- `docs/architecture/ai-rival-sects.md`
- `docs/architecture/culture-pack-system.md`

## Environment and Constraints

Required app config keys:
- `SECRET_KEY`
- `ADMIN_API_KEY`
- `DATABASE_URL`
- `JWT_ACCESS_TTL_MINUTES`
- `JWT_REFRESH_TTL_DAYS`
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_DEPLOYMENT`
- `AZURE_OPENAI_API_VERSION` (optional default exists)

Known local constraints in this workspace history:
- Docker availability may vary by environment
- local Postgres may be absent
- Azure CLI may be absent (`az` not installed)

Azure bootstrap helper:
- `./scripts/setup_dev.sh --with-azure [--azure-subscription <id>] [--azure-resource-group <name>]`
- this validates Azure CLI, account auth, containerapp extension, and optional resource-group presence

Local Postgres URL/test setup runbook:
- `docs/deployment/postgres-integration-testing.md`

## AI Agent and Skill Guidance

Use the repo-local assistant instructions and agent definitions to keep AI work aligned with the project’s architecture and safety boundaries.

Cross-session continuity protocol:
1. Start from `QUICKSTART_AI.md`, then read this file, `docs/README.md`, and the relevant architecture doc.
2. Verify migration head with `.venv/bin/alembic heads` before claiming schema state.
3. Run only focused tests for touched areas before broad suites.
4. If producing chronicle text, run causal validation using `narrative-audit` before final narrative output.
5. Keep specialization, evolution, and skill systems adjacent; do not merge canonical state across those domains.
6. For sect identity work, read `docs/architecture/emergent-sect-identity.md` and then only one owning implementation file before editing.
7. For replay/idempotency work, start from the nearest integration test and deterministic event id helper before reading workflows or unrelated docs.

Primary guidance files:
- `.github/copilot-instructions.md`
- `.github/agents/token-sentry-wuxia.agent.md`
- `.github/agents/project-health-review.agent.md`
- `.github/skills/project-health-review/SKILL.md`
- `.github/agents/wuxia-ops.agent.md`
- `.github/agents/sect-specialization.agent.md`
- `.github/agents/sect-evolution.agent.md`
- `.github/skills/sect-specialization/SKILL.md`
- `.github/skills/token-sentry-wuxia/SKILL.md`
- `.github/skills/post-alpha-shared-world/SKILL.md`
- `.github/skills/sect-evolution/SKILL.md`
- `.github/skills/worker-plane-alpha/SKILL.md`
- `.github/agents/narrative-audit.agent.md`
- `.github/skills/narrative-audit/SKILL.md`

Recommended agent routing:
- minimal-context coding or debugging: `token-sentry-wuxia`
- current-state and risk review: `project-health-review`
- deployment, migrations, Postgres replay, scheduler checks: `wuxia-ops`
- worker execution-plane implementation and rollout: `wuxia-ops` + `.github/skills/worker-plane-alpha/SKILL.md`
- sect evolution tuning and threshold design: `sect-evolution`
- emergent sect identity tuning and public naming rules: `sect-evolution`
- post-alpha inter-player expansion, PvP framing, and shared-world retention: `post-alpha-shared-world`
- specialization identity and narrative bias tuning: `sect-specialization`
- chronicle prose generation from canonical events: `storyteller`
- narrative causality and rule drift verification: `narrative-audit`

Cross-tool routing matrix (for non-Copilot and external AI assistants too):
- architecture and tradeoff review: read `docs/package/10_BACKEND_ARCHITECTURE.md`, `docs/architecture/worker-execution-plane-closed-alpha.md`, then run focused code reads only
- deployment and rollout tasks: follow `docs/deployment/azure-container-apps-runbook.md` and `.github/workflows/deploy-staging.yml` first
- operational debugging: start from `src/wuxia/application/worker_plane.py`, `src/wuxia/application/simulation_service.py`, and `src/wuxia/infrastructure/event_sourcing/outbox.py`
- release gating: use `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md` and this file's Go/No-Go checklist before feature work

These files are intended to:
- keep changes scoped to deterministic game logic and durable persistence
- prefer verification via repository tests and migration checks before completion claims
- avoid broad, speculative changes during local debugging
- route current-state project reviews through the project-health review helper so risks are ranked by severity, impact, and priority
- keep Azure deployment work and local Postgres verification in separate but linked runbooks
- keep sect specialization as an identity and narrative filter rather than a new game loop
- keep sect evolution as emergent mastery from repeated priorities rather than manual class selection
- keep sect evolution composite identities emergent from sustained reinforcement rather than manual combo selection
- keep emergent sect identity work anchored to derived tradition scores and replay-safe canonical identity events
- enforce Momentum-first wording while treating Qi as deprecated compatibility-only language unless historical continuity requires it
- require causal audits and review gates before finalizing chronicle output or narrative summaries

## Test Entry Points

Focused regression:
```bash
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest \
tests/unit/application/test_metrics_service.py \
tests/unit/application/test_chronicle_pipeline.py \
tests/unit/domain/test_event_sourcing.py -q
```

Sect evolution + notification regression:
```bash
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest \
tests/unit/api/test_sect_evolution_api.py \
tests/unit/api/test_admin_metrics_api.py \
tests/unit/api/test_public_tenant_isolation.py \
tests/unit/application/test_sect_evolution_service.py \
tests/unit/application/test_simulation_memory_capture_consumer.py -q
```

Security regressions:
```bash
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest \
tests/unit/api/test_public_tenant_isolation.py \
tests/unit/application/test_auth_service_token_rejection.py -q
```

Postgres integration verification:
```bash
POSTGRES_INTEGRATION_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest tests/integration/test_relationship_system_postgres.py -q
```

## Operational Verification

Staging dry-run helper:
```bash
./scripts/staging_dry_run.sh
```

Azure CLI/account verification helper:
```bash
./scripts/setup_dev.sh --with-azure --skip-migrations --skip-smoke-tests
```

Standalone Azure prerequisite check (shared by CI/local onboarding):
```bash
./scripts/check_azure_prereqs.sh --subscription <id> --resource-group wuxia-staging-rg
```

Staging worker shadow burn-in helper:
```bash
RESOURCE_GROUP=wuxia-staging-rg \
WORKER_CONTAINER_APP_NAME=wuxia-worker-staging \
BURN_IN_MINUTES=10 \
POLL_SECONDS=30 \
./scripts/staging_worker_shadow_burn_in.sh
```

CI replay/idempotency gate:

- workflow: `.github/workflows/ci.yml`
- job name: `Replay Idempotency Gate`
- activation condition: mandatory on pull requests and pushes for `main`, `release`, and `production`
- runtime DB: internal PostgreSQL service provisioned by workflow
- execution command: `bash ./scripts/replay_idempotency_gate.sh`
- local behavior: resets the local `public` schema by default before `alembic upgrade head`; automatic reset is limited to localhost integration URLs unless `REPLAY_GATE_RESET_SCHEMA=false`

CI frontend targeted notifications gate:

- workflow: `.github/workflows/ci.yml`
- job name: `Frontend Quality Gate`
- execution command: `npm run test:e2e:notifications`
- local wrapper: `./scripts/frontend_notifications_e2e.sh`
- covered behaviors: paged inbox reads, batch acknowledge flow, unread summary consumption, and dashboard entry into `/notifications`

CI Azure prereq check:

- workflow: `.github/workflows/ci.yml`
- job name: `Azure Prerequisites Check`
- activation condition: repo variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, and `AZURE_STAGING_RESOURCE_GROUP` are set
- execution command: `bash ./scripts/check_azure_prereqs.sh --subscription <id> --resource-group <rg>`

Local simulation scheduler mode:
- `SIMULATION_SCHEDULER_MODE=legacy` keeps the in-process scheduler behavior
- `SIMULATION_SCHEDULER_MODE=job` switches to the durable job-backed path
- the API dependency layer now honors this mode through `build_simulation_scheduler(...)` rather than constructing the legacy scheduler directly
- staging and production deploy workflows explicitly set `SIMULATION_SCHEDULER_MODE=job` on both API and worker revisions

Use the scheduler mode for local verification and deployment parity checks, and keep the legacy path as a rollback fallback while the job-based execution is being validated.

Staging 50-100 user rehearsal gate:
- preflight access: `bash ./scripts/check_staging_rehearsal_access.sh`
- command: `bash ./scripts/staging_alpha_rehearsal_report.sh`
- auth: provide `ACCESS_TOKEN` plus `REFRESH_TOKEN`, or `OPERATOR_EMAIL` and `OPERATOR_PASSWORD`
- output artifacts: markdown report plus raw NDJSON samples under `artifacts/rehearsal-reports/`
- pass criteria: `/readyz` stays green and the report passes lag, failed-message, dead-letter, chronicle failure-rate, average latency, p95 latency, and simulation-failure thresholds
- chronicle failure-rate semantics: only evaluated when `chronicle_attempts > 0`; zero-attempt windows are reported as `n/a (0 attempts)` and must not trigger a failure-rate alert

Checks performed by the script:
- Azure login
- migration job execution status
- secretref wiring in staging app env
- deploy workflow hardening patterns

## Release Readiness Checklist (Go/No-Go)

Go only if all checks pass:
- migration head check: `.venv/bin/alembic heads` returns the current branch head revision
- replay validation check: Postgres-backed replay test path confirms discovery/drift idempotency with no duplicate identity events
- sect identity replay check: `tests/integration/test_relationship_system_postgres.py::test_sect_identity_discoveries_replay_without_duplicate_identity_events`
- warning check: focused ORM tests run without SQLAlchemy relationship-overlap warnings for qi allocations
- auth ownership check: notification and sect evolution read/write surfaces remain scoped to the authenticated player principal

No-go triggers:
- replay creates duplicate sect evolution discovery or drift events
- migration head differs from expected branch head without an intentional migration update
- SQLAlchemy overlap warning for sect/qi allocation relationships reappears

## Contributor Fast-Start Pack (Low Token Bootstrap)

For new developers, AI agents, and fresh sessions, use this exact bootstrap order to avoid rebuilding context repeatedly:
1. Read only these files first: `docs/AI_CONTEXT.md`, `docs/README.md`, `.github/copilot-instructions.md`, and the single architecture file for the active task.
2. Run one scope check command: `git status --short`.
3. Run one schema check command: `.venv/bin/alembic heads`.
4. Run one focused test command for the touched area before any broad test run.
5. Record changes and decisions in docs immediately if behavior or workflow changed.

Canonical low-token workflow source:

- `docs/ai/token-usage-playbook.md`
- `.github/agents/token-sentry-wuxia.agent.md`
- `.github/skills/token-sentry-wuxia/SKILL.md`
For alpha launch work specifically:
- always consult `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md` first
- consult `docs/architecture/worker-execution-plane-closed-alpha.md` before modifying worker loops, lease logic, retries, or dead-letter workflows
- if a task is not in the alpha minimum-scope matrix, defer it unless it fixes a critical reliability or security issue

Minimal AI handoff payload (copy into PR/session summaries):
- Goal and scope
- Files changed
- Migration delta and head
- Verification commands and results
- Risks and no-go triggers
- Single next action

Recommended handoff template for contributors:
- task goal and scope
- files changed
- migrations added or none
- focused tests run and result
- known risks or warnings
- next step for the next contributor

## Token Efficiency Operating Mode

Default operating mode for AI tools and contributors:
- read bootstrap files first, then one task-specific file
- run path-scoped search before opening additional files
- add no more than 3 files per evidence round unless escalation is justified
- publish findings and delta plan early instead of reading the whole repo

Reference playbook:
- `docs/ai/token-usage-playbook.md`

Escalation triggers:
- cross-subsystem test failure with unclear ownership
- migration/schema/runtime mismatch
- security or data-consistency incident risk requiring broader proof

## How AI Tools Should Work Safely Here

1. Preserve deterministic gameplay boundaries.
2. Keep AI logic inside storytelling surfaces only.
3. Prefer forward-only migrations; do not mutate old revisions.
4. Avoid broad unscoped read queries; preserve tenant ownership checks.
5. Keep migration execution separate from API container startup.

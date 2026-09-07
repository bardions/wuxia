# Mobile Health Platform Integration

## Executive Summary

Chronicles of the Unknown should integrate Android Health Connect and Apple HealthKit as trusted activity-input providers, not as gameplay-authority systems. Health data is an input only. The backend remains the source of truth, Momentum is generated server-side, and no device or mobile client may directly mutate sect state.

The correct integration model is additive, not architectural replacement:

- mobile apps read step data locally from platform health stores
- mobile apps package that data into signed sync submissions
- the backend normalizes, deduplicates, validates, and risk-scores submissions
- the backend writes canonical activity records and derives Momentum from server-side rules
- downstream sect state changes continue to happen through the existing application and simulation boundaries

This preserves the current platform design while making room for mobile-native activity sync, delayed imports, offline recovery, device switching, and anti-cheat controls.

## Design Principles

- steps are an input only
- health data never directly changes game state
- backend remains the source of truth
- Momentum is generated server-side only
- anti-cheat protections must exist before broad rollout
- imports must be replay-safe and duplicate-resistant
- privacy collection must be minimal and purpose-bound
- platform-specific APIs must be isolated behind a shared domain contract

## 1. Domain Model

### Core decision

Store both raw imported step observations and normalized canonical activity windows.

Do not store only aggregate Momentum and do not rely only on raw mobile payloads.

Recommended layers:

1. source sync session
2. raw step sample window
3. canonical normalized activity window
4. Momentum ledger entry derived server-side

### Why this model

- raw records are needed for fraud review, duplicate prevention, and reconciliation
- normalized windows are needed so the game uses one server-defined rule set regardless of device source
- derived Momentum ledger entries preserve financial-style auditability for progression effects

### Core entities

- `activity_sync_sources`: one row per player-platform-device binding
- `activity_sync_sessions`: one row per sync attempt or historical import batch
- `activity_raw_samples`: raw source windows imported from Health Connect or HealthKit
- `activity_canonical_windows`: normalized server-approved activity windows
- `momentum_ledger`: append-only Momentum grants derived from canonical windows
- `activity_fraud_signals`: risk and anomaly findings tied to samples, sessions, or devices

### Storage guidance

How should steps be stored?

- store steps as time-bounded windows, not as a single ever-increasing lifetime counter
- each window should carry `started_at`, `ended_at`, `step_count`, `source_type`, `platform`, `external_sample_id`, `device_key`, `timezone_offset_minutes`, and provenance metadata
- preserve raw imported units exactly as received where possible, then normalize in a separate layer

Should raw steps be stored or only normalized activity?

- store both
- raw is required for audit, reconciliation, dispute handling, fraud review, and future normalization changes
- normalized activity is required because gameplay should only consume server-approved canonical windows

## 2. Mobile Architecture

The mobile layer should use a shared ingestion strategy with platform-specific collectors.

Recommended mobile shape:

- mobile client shell
- local sync coordinator
- platform collector adapter
- local durable sync queue
- auth/session layer
- background sync scheduler

Shared client responsibilities:

- request health permissions explicitly
- read incremental step windows since last successful sync anchor
- cache unsent samples locally for offline delivery
- submit idempotent sync batches to the backend
- reconcile accepted, rejected, and duplicate sample results
- show player-facing sync status without exposing raw backend risk logic

The client must not:

- calculate authoritative Momentum
- merge cross-device totals locally as truth
- award gameplay outcomes offline
- trust local timestamps without server review

## 3. Android Health Connect Integration

Health Connect should be treated as the Android source of step windows.

Recommended Android approach:

- read `StepsRecord` data in bounded time windows
- persist a local sync anchor based on the last fully acknowledged window end
- use background-safe sync jobs only when the user has granted permission and is authenticated
- tag submissions with an app-generated `device_install_id` plus platform source metadata

Android-specific flow:

1. user signs in
2. app requests Health Connect read access for steps
3. app reads historical bootstrap window subject to server-configured limits
4. app stores unsent windows in a local queue
5. app submits batches with idempotency keys and per-sample external ids
6. backend returns accepted, duplicate, quarantined, and rejected results
7. app advances local anchor only for acknowledged windows

Android notes:

- do not assume Health Connect data is unique across devices or apps
- preserve source metadata because imported records may originate from third-party trackers routed through Health Connect
- large historical backfills should be chunked by day to reduce replay and timeout risk

## 4. Apple HealthKit Integration

HealthKit should be treated as the Apple source of step windows.

Recommended Apple approach:

- read `HKQuantityTypeIdentifier.stepCount`
- use anchored queries or equivalent incremental retrieval for changed step samples
- persist a local anchor token only after the backend acknowledges the batch
- submit provenance details available from HealthKit where permitted and useful

Apple-specific flow:

1. user signs in
2. app requests HealthKit read permission for steps
3. app performs a bounded historical bootstrap import
4. app stores fetched windows in a durable queue
5. app submits batches with stable sample identifiers where available
6. backend classifies results and advances server sync state
7. app updates local anchors only after acknowledgment

Apple notes:

- HealthKit may aggregate data from watch and phone paths, so duplicate protection must happen server-side
- imports should remain window-based even if platform APIs expose sample-level sources
- the mobile app should never assume watch-originated steps are more authoritative than backend normalization

## 5. Data Synchronization Design

Synchronization should be incremental, idempotent, and server-anchored.

Recommended sync cadence:

- foreground sync on app open
- lightweight incremental sync after permission grant
- periodic background sync when OS policy allows
- manual pull-to-refresh or explicit sync button for recovery

How often should synchronization occur?

- foreground: on session start and after major app resume
- background: every 2 to 6 hours when allowed by platform policy
- bootstrap import: once on first connection, bounded by server-configured history window
- catch-up sync: immediately after reconnecting from offline state

Why not sync every few minutes?

- steps are progression input, not real-time combat fuel
- aggressive sync increases battery cost, duplicate risk, and noisy fraud signals
- a few-hour cadence is enough for product goals while preserving operational simplicity

Recommended backend sync contract:

- client sends a batch of raw windows
- backend hashes each sample into a deterministic dedupe key
- backend upserts or rejects duplicates
- backend normalizes accepted windows into canonical activity windows
- backend derives Momentum grants into an append-only ledger
- backend returns the accepted watermark and per-sample status

## 6. Permission Flows

Permission requests should be late, explicit, and tied to clear user value.

Recommended flow:

1. player reaches activity-connect screen
2. app explains why step access exists: to provide activity input for Momentum
3. app explains what is not done: no selling health data, no direct gameplay automation, no background spying beyond granted step reads
4. app requests platform permission
5. app shows connection state and last sync status

Rules:

- do not ask for broad health permissions beyond required activity inputs
- do not block general app browsing if health permission is denied
- do not repeatedly nag after denial; provide a reconnect affordance in settings

## 7. User Privacy Requirements

Collect the minimum data required to operate the progression input safely.

Required privacy rules:

- collect only activity data needed for Momentum calculation and fraud review
- store provenance metadata only when it has anti-cheat or reconciliation value
- avoid collecting unnecessary medical or sensitive health categories
- separate account identity from raw analytics exports where possible
- provide player-visible activity history and revocation controls
- define retention periods for raw samples, normalized windows, and fraud signals

Recommended retention posture:

- canonical Momentum-impacting records: long-lived for auditability
- raw import payload details: shorter retention window, then summarized or redacted where policy allows
- fraud evidence: retained per legal and support requirements with stricter access controls

## 8. GDPR Considerations

Health-linked activity data should be treated as high-sensitivity personal data.

Recommended GDPR posture:

- explicit consent before platform health import connection
- purpose limitation: progression input and fraud prevention only
- data minimization for fields and retention windows
- exportable player activity history and derived Momentum history
- delete or anonymize raw health-linked records on valid erasure requests unless limited retention is legally required for fraud or dispute handling
- maintain documented lawful basis and processor/subprocessor inventory
- restrict internal access through role-based controls and audit logs

Player rights support should include:

- connection revocation
- data export
- deletion request workflow
- explanation of automated fraud review at a high level

## 9. Security Requirements

The health integration path should inherit the current backend security model and add source-integrity protections.

Required controls:

- authenticated sync endpoints only
- per-request idempotency keys
- ownership binding between account, sect, and device source
- signed session tokens using existing auth flows
- server-generated request ids and audit trails
- transport encryption only; never permit plaintext sync channels
- rate limiting on sync endpoints to reduce abuse and accidental client storms

## 10. Anti-Cheat Requirements

The anti-cheat model should assume that mobile devices and imported health samples can be manipulated.

Core anti-cheat rule:

health platforms improve trust but do not eliminate fraud risk

Required safeguards:

- server-side Momentum calculation only
- sample window deduplication by deterministic fingerprint
- per-source daily caps and sanity thresholds
- speed and cadence anomaly detection
- impossible overlap detection across devices and sources
- historical import throttling and quarantine rules
- device-binding history and source reputation scoring
- manual review hooks for severe anomalies

How should Momentum be calculated safely?

- Momentum should be calculated only from canonical normalized windows accepted by the backend
- the calculation must apply configurable server rules, caps, and diminishing returns
- suspicious windows should be excluded, delayed, or partially credited pending review
- the final sect mutation should happen through the same audited backend service layer used by current activity ingestion

Recommended normalization guardrails:

- maximum credited steps per rolling hour
- maximum credited steps per local day
- tapering returns after configured thresholds
- cooldown handling for bursty impossible patterns
- source risk multiplier only for quarantine decisions, not silent player nerfing without visibility

## 11. Offline Synchronization

Offline support should queue raw windows locally and submit them later without granting offline gameplay state.

Rules:

- mobile apps may collect unsent step windows while offline
- mobile apps may not award Momentum locally
- the sync queue must be durable across app restarts
- each queued record needs a stable client-generated sample id
- replaying the same queue after reconnect should be safe and idempotent

Historical imports should be handled as a specialized offline-style batch flow:

- first-time imports should be bounded, such as 7 to 30 days depending on launch policy
- larger backfills should require explicit product approval and higher fraud scrutiny
- imported history should be credited according to the server's import policy, which may differ from real-time sync policy

## 12. Duplicate Prevention

Duplicate prevention must work across retries, devices, and platform aggregation quirks.

Recommended dedupe key inputs:

- player id
- platform
- source app or provenance id when available
- external sample id when available
- device key
- started_at
- ended_at
- step_count

Duplicate prevention layers:

- request-level idempotency key for whole sync batch replay
- sample-level dedupe fingerprint for exact duplicates
- window-overlap reconciliation for near-duplicates from multi-device aggregation
- canonical window merge rules to prevent double-crediting overlapping imports

How should historical imports be handled?

- historical imports should be marked explicitly with `import_mode=bootstrap` or equivalent
- they should be processed in date chunks with stricter caps and duplicate checks
- late historical windows should not bypass existing credited daily caps or import-specific caps

## 13. Device-Switch Handling

Device switching should be normal and low-friction, but it cannot trust the new device blindly.

Recommended model:

- bind sync sources to account plus logical install id
- maintain multiple active device bindings per account
- persist the last successful sync watermark per source binding
- allow the new device to bootstrap from the server's last accepted anchor rather than local device history alone

How should multiple devices be reconciled?

- treat every imported sample as a candidate, not truth
- dedupe exact matches first
- reconcile overlapping windows by canonicalization rules rather than summing blindly
- prefer the backend's accepted canonical timeline over any device-local total
- keep a player-visible note when some imported windows were dropped as duplicates or overlaps

## 14. Fraud Detection

Fraud detection should be layered, explainable, and tuned conservatively for alpha.

Recommended fraud signals:

- impossible hourly step totals
- impossible continuous daily totals
- repeated identical windows across multiple devices
- suspiciously regular machine-like cadence
- large backfills immediately after account creation
- many devices bound to one account in a short period
- source provenance drift patterns inconsistent with prior behavior

Fraud outcomes:

- accept
- accept with cap
- quarantine pending review
- reject
- temporarily suspend health import connection

Do not silently mutate sect state based on opaque risk decisions. If activity is withheld, the system should preserve operator evidence and give the player a clear recovery path.

## 15. API Contracts

Additive API design is preferred. Do not replace the current simple steps endpoint immediately.

Recommended new endpoints:

- `POST /api/v1/activity-sources/connect`
- `POST /api/v1/activity-sources/disconnect`
- `GET /api/v1/activity-sources`
- `POST /api/v1/activity-sync/sessions`
- `POST /api/v1/activity-sync/sessions/{session_id}/samples`
- `POST /api/v1/activity-sync/sessions/{session_id}/commit`
- `GET /api/v1/activity-sync/history`
- `GET /api/v1/activity-sync/status`

Recommended request shape for sample upload:

```json
{
  "source_platform": "health_connect",
  "device_install_id": "uuid",
  "import_mode": "incremental",
  "samples": [
    {
      "client_sample_id": "uuid",
      "external_sample_id": "platform-sample-id",
      "started_at": "2026-09-07T08:00:00Z",
      "ended_at": "2026-09-07T09:00:00Z",
      "step_count": 3200,
      "timezone_offset_minutes": -240,
      "source_app": "com.google.android.apps.fitness"
    }
  ]
}
```

Recommended response shape:

```json
{
  "session_id": "uuid",
  "accepted_count": 1,
  "duplicate_count": 0,
  "quarantined_count": 0,
  "rejected_count": 0,
  "accepted_through": "2026-09-07T09:00:00Z",
  "results": [
    {
      "client_sample_id": "uuid",
      "status": "accepted",
      "canonical_window_id": "uuid",
      "momentum_awarded": 12.5
    }
  ]
}
```

Compatibility strategy:

- keep `POST /steps` for manual or legacy activity submission during alpha
- treat health-platform ingestion as a higher-trust but still validated path
- migrate UI clients gradually toward sync-session APIs

## 16. Backend Architecture

The backend should add a dedicated activity sync pipeline without redesigning the existing core.

Recommended application services:

- `ActivitySourceService`: connect, disconnect, and list health sources
- `ActivitySyncService`: create sessions, ingest samples, dedupe, and commit sync batches
- `ActivityNormalizationService`: transform raw samples into canonical windows
- `ActivityFraudService`: risk-score sessions and samples
- `MomentumGrantService`: derive and ledger Momentum from accepted windows

Pipeline:

1. authenticate player
2. validate source binding and device state
3. ingest raw samples into append-only storage
4. dedupe and reconcile overlapping windows
5. normalize accepted windows
6. calculate Momentum server-side
7. write Momentum ledger rows
8. update sect Momentum using existing authoritative backend path
9. emit audit and metrics events

This should remain inside current boundaries:

- API layer receives sync batches
- application layer validates and transforms
- persistence layer stores raw and canonical records
- existing sect resource services remain authoritative for state mutation

## 17. Backend Changes

Minimum additive backend changes:

- new sync endpoints and request models
- new device/source binding model
- server-side sample dedupe and overlap reconciliation
- canonical activity normalization rules
- Momentum ledger attribution back to sample windows
- sync/fraud metrics and admin review surfaces

Important compatibility rule:

- do not let health-platform ingestion bypass ownership checks, idempotency controls, or auditability already established elsewhere in the backend

## 18. Database Schema

Recommended new tables:

### `activity_sync_sources`

- `id`
- `player_id`
- `platform` (`health_connect`, `healthkit`)
- `device_install_id`
- `platform_account_hash` nullable
- `status` (`active`, `revoked`, `suspended`)
- `last_sync_at`
- `last_accepted_through`
- `created_at`
- `updated_at`

Unique guidance:

- unique active binding on `player_id + platform + device_install_id`

### `activity_sync_sessions`

- `id`
- `player_id`
- `source_id`
- `import_mode` (`bootstrap`, `incremental`, `manual_repair`)
- `started_at`
- `completed_at`
- `request_id`
- `status` (`pending`, `committed`, `quarantined`, `failed`)
- `accepted_count`
- `duplicate_count`
- `rejected_count`
- `quarantined_count`
- `created_at`

### `activity_raw_samples`

- `id`
- `session_id`
- `player_id`
- `source_id`
- `platform`
- `client_sample_id`
- `external_sample_id` nullable
- `device_install_id`
- `source_app` nullable
- `started_at`
- `ended_at`
- `step_count`
- `timezone_offset_minutes`
- `dedupe_fingerprint`
- `sample_status` (`pending`, `accepted`, `duplicate`, `rejected`, `quarantined`)
- `rejection_reason` nullable
- `created_at`

Indexes:

- unique index on `dedupe_fingerprint`
- query index on `player_id, started_at`
- query index on `source_id, started_at`

### `activity_canonical_windows`

- `id`
- `player_id`
- `source_sample_id`
- `started_at`
- `ended_at`
- `normalized_steps`
- `normalization_version`
- `risk_state` (`accepted`, `capped`, `quarantined`)
- `created_at`

### `momentum_ledger`

- `id`
- `player_id`
- `sect_id`
- `canonical_window_id`
- `grant_reason` (`steps_import`)
- `momentum_amount`
- `calculation_version`
- `created_at`

### `activity_fraud_signals`

- `id`
- `player_id`
- `session_id` nullable
- `raw_sample_id` nullable
- `signal_type`
- `severity`
- `details_json`
- `created_at`

## 19. Testing Strategy

Testing should prove determinism, duplicate safety, and safe failure handling.

Required test layers:

- unit tests for dedupe fingerprints, overlap reconciliation, and Momentum normalization
- service tests for session commit, quarantine, and ledger writes
- API tests for idempotent sync retries and ownership enforcement
- migration tests for new tables and indexes
- mobile contract tests for Android and iOS payload parity
- replay tests proving resubmitted sample batches do not double-award Momentum
- fraud tests for impossible cadence and historical import throttling

Key behavior assertions:

- the same accepted sample batch cannot double-credit Momentum
- overlapping multi-device windows are not summed blindly
- offline replay after reconnect is safe
- suspicious data can be quarantined without corrupting canonical state
- revoking a source prevents future imports without deleting historical audit records

## 20. Rollout Strategy

Rollout should be staged and conservative.

### Alpha implementation

Goal:

- prepare the platform without turning health import into a launch dependency

Recommended alpha scope:

- preserve existing manual or simple step ingestion
- add schema, services, and hidden admin instrumentation first
- implement one platform pilot path behind feature flags
- support small bounded bootstrap import windows
- keep fraud thresholds strict and operator-visible
- do not expose cross-device complexity broadly until duplicate handling is proven

Alpha feature flags:

- `HEALTH_IMPORT_ENABLED`
- `HEALTH_IMPORT_HEALTH_CONNECT_ENABLED`
- `HEALTH_IMPORT_HEALTHKIT_ENABLED`
- `HEALTH_IMPORT_BOOTSTRAP_DAYS`
- `HEALTH_IMPORT_MAX_STEPS_PER_DAY`
- `HEALTH_IMPORT_QUARANTINE_ENABLED`

### Version 1.0 implementation

Goal:

- make health import a polished, trustworthy, multi-device progression input system

Recommended 1.0 scope:

- Android Health Connect and Apple HealthKit both supported
- stable background sync and reconnect handling
- player-visible activity history and import status
- support tooling for dispute review and fraud triage
- configurable normalization and safe live tuning
- mature duplicate and overlap reconciliation across phone and wearable ecosystems

## 21. Migration Path

Recommended sequence:

1. add raw sample, sync session, source binding, and Momentum ledger schema
2. implement backend sync services behind feature flags
3. wire admin visibility and fraud telemetry
4. pilot one mobile platform with internal users only
5. validate duplicate prevention, offline replay, and device-switch behavior
6. enable bounded bootstrap imports
7. expand to both platforms
8. gradually steer clients from direct `POST /steps` usage toward sync-session APIs where appropriate

This should remain an additive migration path. No redesign of the current FastAPI, SQLAlchemy, or deterministic simulation model is required.

## 22. Direct Answers To Specific Questions

How should steps be stored?

- as raw time-bounded source windows plus normalized canonical windows, not as a single mutable total

How often should synchronization occur?

- foreground on app open and resume, background every 2 to 6 hours when permitted, plus explicit recovery sync after offline periods

Should raw steps be stored or only normalized activity?

- both; raw for audit and fraud review, normalized for authoritative gameplay input

How should historical imports be handled?

- as bounded bootstrap batches with stricter caps, chunked processing, and separate fraud scrutiny

How should multiple devices be reconciled?

- by server-side dedupe plus overlap reconciliation into one canonical timeline, never by naive summation of device totals

How should Momentum be calculated safely?

- only on the server from accepted canonical windows, using configurable caps, normalization rules, and append-only ledger attribution
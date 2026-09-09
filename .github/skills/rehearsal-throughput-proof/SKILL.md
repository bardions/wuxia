---
name: rehearsal-throughput-proof
description: "Use when proving live/staging throughput for synthetic users: seed sect ownership via admin endpoint, enqueue runs, process completions, and capture chronicle_attempts-based evidence with token-efficient execution."
---

# Rehearsal Throughput Proof Skill

Use this skill for end-to-end rehearsal proof where synthetic users must create real chronicle attempts.

## When to use
- rehearsal report is passing with `chronicle_attempts == 0` and you need true throughput evidence
- synthetic users can authenticate but cannot enqueue due to missing sect ownership
- operator tokens may expire during long sampling windows and require refresh flow
- live/staging operational proof is needed without direct database mutation

## Throughput proof workflow
1. Preflight
   - confirm API and worker runtime modes are deployment-correct for active rehearsal
   - confirm `/readyz` is healthy
   - confirm `/api/v1/admin/events/rehearsal/seed-sects` exists in target environment
2. Auth setup
   - use operator bearer + admin key for admin routes
   - prefer refresh-capable auth inputs for long windows
3. Cohort setup
   - register synthetic users
   - fetch each player's principal-scoped profile (`/api/v1/player`) to gather player ids
4. Sect bootstrap
   - call `POST /api/v1/admin/events/rehearsal/seed-sects`
   - include player_ids and optional sect_name_prefix
   - verify `missing_players` is empty for intended cohort
5. Run execution
   - for each user, re-read `/api/v1/player` and resolve sect id
   - enqueue `POST /api/v1/simulation/daily/enqueue`
   - process `POST /api/v1/simulation/daily/completions/process?limit=...` until stable
6. Proof capture
   - query operational dashboard for the metric date
   - report at minimum:
     - chronicle_attempts
     - chronicle_success_rate
     - avg_chronicle_latency_seconds
     - p95_chronicle_latency_seconds
     - simulation_failures
     - queue_dead_letter

## Token optimization rules
- Keep cohort small for the first proof pass (3-5 users).
- Reuse one script/command block; avoid ad hoc command drift.
- Expand evidence only if one of the proof metrics fails validation.
- Report blocker cause in one line plus one exact next command.

## Safety and correctness
- Treat `chronicle_attempts == 0` as no-attempt semantics, not automatic failure-rate breach.
- Preserve ownership boundaries: only player-owned sects can enqueue.
- Avoid direct DB seeding when API bootstrap path is available.
- Keep this workflow in ops; do not mix with narrative generation logic.

## Known blocker signatures
- `value out of int64 range` during enqueue means deterministic run seed generation exceeded signed Postgres `BIGINT`.
- `uq_event_outbox_idempotency_key` during worker finalization means the chronicle outbox path is not idempotent across retries.
- `/readyz` outbox lag with low queue depth usually means failed outbox rows are aging past threshold, not that the queue is large.

## Minimal verification command set
- `.venv/bin/python -m pytest tests/unit/api/test_admin_rehearsal_seed_sects_api.py -q`
- `.venv/bin/python -m pytest tests/unit/api/test_admin_authorization_guards.py tests/unit/api/test_admin_metrics_api.py -q`
- `bash ./scripts/staging_alpha_rehearsal_report.sh`

## Script-to-skill translation
- Use the shell rehearsal script as the canonical live proof runner.
- Use the Python report renderer as the canonical summarizer for pass/fail threshold output.
- Keep the operational proof inside the agent/skill workflow; do not fall back to ad hoc shell-only execution when the repository already documents the same path.

## Exact token/admin inputs
- Set `ACCESS_TOKEN` and `REFRESH_TOKEN` from the operator login or refresh API responses.
- Set `ADMIN_API_KEY` from the deployment key vault secret used by the admin routes.
- Example shell setup:

```bash
export ACCESS_TOKEN="<access token>"
export REFRESH_TOKEN="<refresh token>"
export ADMIN_API_KEY="<admin api key>"
export METRIC_DATE="$(date -u +%F)"
```

- If the token expires mid-run, refresh it and continue the same proof window; do not restart the whole rehearsal from scratch unless the operator explicitly chooses a new cohort or date.

## Active next-step gate
- After the worker timezone fix is deployed, rerun the same rehearsal flow for the target metric date.
- The success condition is not only readiness but also real throughput evidence: `chronicle_attempts > 0` and the dashboard thresholds all green.

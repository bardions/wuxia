# Auth Abuse Protection (Closed Alpha)

## Threat Model

Primary abuse cases in closed alpha:

- brute-force login attempts against known accounts
- credential stuffing using leaked email/password pairs
- token spray against refresh and logout endpoints
- burst registration from one source to exhaust capacity

Assumptions:

- low-to-moderate traffic
- PostgreSQL available and authoritative
- no external WAF/rate-limit appliance required for alpha

## Rate Limiting Architecture

Protected endpoints:

- register
- login
- refresh
- logout

Design:

- database-backed bucket table: `auth_rate_limit_buckets`
- keying strategy uses hashed values only:
  - register/login/refresh/logout per IP hash
  - login per email hash
  - refresh per token-hash prefix
- fixed request window (`AUTH_RATE_LIMIT_WINDOW_SECONDS`)
- overflow applies exponential backoff block via `blocked_until`

Why this shape:

- works across multiple API replicas
- no Redis or external infra
- deterministic and easy to tune in alpha

## Account Lockout Strategy

Scope:

- login only

Behavior:

- failed password attempts are counted on `users.failed_login_attempts`
- failures outside the lockout window decay naturally by resetting the counter
- after threshold (`AUTH_LOGIN_LOCKOUT_THRESHOLD`), `users.lockout_until` is set
- lockout duration grows exponentially and is capped
- successful login resets failure counters and lockout state

## Backoff Strategy

Exponential with cap:

- formula: `min(max_seconds, base_seconds * 2^(steps-1))`
- used for:
  - endpoint bucket overflow blocks
  - account lockout duration after threshold

## Audit Schema

Auth audit table remains canonical:

- `auth_audit_events`

Persisted fields:

- `request_id`
- `ip_hash`
- `user_agent_hash`
- event metadata JSON (`metadata`) for reason/scope/retry hints

New anti-abuse operational table:

- `auth_rate_limit_buckets`
  - scope
  - bucket_key
  - window_started_at
  - request_count
  - blocked_until
  - last_request_at

## Request Metadata Enrichment

All protected auth routes enrich audit writes with:

- request id from request middleware (`x-request-id` fallback)
- hashed source IP (`auth_ip` namespace)
- hashed user agent (`auth_user_agent` namespace)

Raw IP/User-Agent are not stored in auth audit records.

## Implementation Plan

1. Add configuration knobs for limits, lockout, windows, and caps.
2. Add migration for user lockout fields and rate-limit bucket table.
3. Add DB-backed limiter checks in `AuthService` for register/login/refresh/logout.
4. Add login lockout updates and reset logic.
5. Enrich all auth audit events with request metadata.
6. Add focused tests for metadata hashing and backoff/lockout calculations.

## Test Strategy

Unit:

- hash fingerprint determinism and namespace separation
- backoff growth and cap behavior
- lockout threshold behavior
- auth API metadata forwarding to service methods

Integration (Postgres):

- repeated failed login transitions account to lockout
- per-IP burst on login/register returns `AUTH_RATE_LIMITED`
- refresh token spray triggers rate-limited response

## Rollout Plan

Phase 1 (default-on, conservative limits):

- apply migration
- deploy with low-risk defaults tuned for alpha
- monitor auth audit event mix:
  - `*_rate_limited`
  - `login_failed`
  - `login_locked`

Phase 2 (tuning):

- adjust per-endpoint thresholds from observed false positives
- keep lockout cap small enough for supportability in alpha

Rollback:

- raise limits and lockout thresholds via env vars first
- if needed, deploy a forward corrective migration; do not downgrade schema

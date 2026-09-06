# Auth Abuse Production Validation

This document defines production-style verification of authentication abuse controls for closed alpha.

## 1. Test Matrix

| Scenario | Attack pattern | Expected result |
| --- | --- | --- |
| Login abuse | Repeated invalid login attempts from same IP/account | `AUTH_RATE_LIMITED` after threshold with `retry_after_seconds` |
| Register abuse | Burst registrations from same IP | `AUTH_RATE_LIMITED` for `register_ip` with retry-after |
| Refresh abuse (reuse) | Reuse consumed refresh token | `AUTH_REFRESH_REUSED`, token family revoked |
| Refresh abuse (rate) | Burst invalid refresh calls for same token fingerprint | `AUTH_RATE_LIMITED` for `refresh_token` |
| Lockout | Wrong password attempts for existing user at/over threshold | `AUTH_ACCOUNT_LOCKED` with retry-after |
| Unlock | Login after lockout expiry | Successful login and token issuance |
| Retry-after behavior | Abuse and lockout responses | `error.details.retry_after_seconds >= 1` |
| Concurrent attacks | Parallel login failures against same account/IP | mixture of `AUTH_INVALID_CREDENTIALS` and protection events (`AUTH_RATE_LIMITED` or `AUTH_ACCOUNT_LOCKED`) |

## 2. PostgreSQL Test Setup

Required environment variables:

- `SECRET_KEY=test`
- `DATABASE_URL=postgresql+asyncpg://...`
- `POSTGRES_INTEGRATION_URL=$DATABASE_URL`
- `AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com`
- `AZURE_OPENAI_API_KEY=test`
- `AZURE_OPENAI_DEPLOYMENT=test`

Run:

```bash
bash ./scripts/auth_abuse_integration_gate.sh
```

The gate script applies migrations to `head` before running tests.

## 3. Fixtures

Implemented in [tests/integration/test_auth_abuse_postgres.py](tests/integration/test_auth_abuse_postgres.py):

- `integration_engine`: async engine from `POSTGRES_INTEGRATION_URL`
- `session_factory`: async SQLAlchemy session maker
- `_clean_auth_tables`: truncates auth/player tables before and after each test
- `_tight_auth_abuse_thresholds`: low test thresholds to produce deterministic abuse outcomes quickly
- `auth_client`: real FastAPI app client with DB session factory monkeypatched to Postgres integration session

## 4. Integration Test Implementation Plan

Phase 1 (completed): realistic endpoint-level abuse flows

- register flood protection
- login rate-limit protection
- refresh token reuse detection
- refresh token rate limiting
- account lockout and unlock flow
- concurrent login attack behavior

Phase 2 (optional hardening): add multi-IP, mixed-vector scenarios

- distributed login attempts across multiple IP hashes
- cross-endpoint abuse overlap (register+login+refresh in one burst)

## 5. CI Integration

CI workflow includes dedicated job:

- `Auth Abuse Integration Gate` in [.github/workflows/ci.yml](.github/workflows/ci.yml)

Job behavior:

- boots Postgres service (`postgres:16`)
- sets integration DB env vars
- installs dependencies
- runs `bash ./scripts/auth_abuse_integration_gate.sh`

## 6. Pass Criteria

- All tests in [tests/integration/test_auth_abuse_postgres.py](tests/integration/test_auth_abuse_postgres.py) pass.
- No unexpected 5xx responses in abuse tests.
- Abuse responses return stable API error codes and retry-after values in error details.
- Concurrent attack test confirms protection trigger under parallel requests.
- CI `Auth Abuse Integration Gate` passes on PR and push for protected branches.

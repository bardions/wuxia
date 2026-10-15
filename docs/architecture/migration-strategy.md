# Database Migration Strategy

## Objectives

- eliminate schema drift between SQLAlchemy models and PostgreSQL
- enforce a forward-only migration discipline
- make migration safety verifiable in CI and staging
- keep local development fast and deterministic

## Scope

Applies to all schema changes in Chronicles of the Unknown:

- FastAPI
- PostgreSQL
- SQLAlchemy 2.x async
- Alembic

## Alembic Folder Structure

```text
alembic/
  env.py
  script.py.mako
  versions/
    README.md
    2026_09_02_0001_baseline.py
scripts/
  check_forward_only.py
docs/
  schema/
    schema.sql
```

Notes:

- `alembic/script.py.mako` is configured with a forward-only default `downgrade()` implementation.
- `alembic/versions/` is append-only. Never rewrite committed revisions.
- `scripts/check_forward_only.py` validates policy in CI.

## Baseline Migration

Baseline has already been split into forward-only production revisions.

Current applied revision chain:

- `2026_09_02_0001_auth_and_simulation_pipeline`
- `2026_09_02_0002_event_store_hardening`
- `2026_09_02_0003_daily_chronicles_and_journals`

### Step 1: Stabilize metadata

- ensure all ORM models are importable through `wuxia.infrastructure.database.orm`
- fix known import/runtime errors before autogenerate

### Step 2: Generate new forward revision

```bash
export DB_USER=postgres
export DB_PASS=postgres
export DB_HOST=localhost
export DB_NAME=wuxia_steps
alembic revision --autogenerate -m "describe_new_schema_change"
```

### Step 3: Review and harden baseline

- verify all required tables, constraints, indexes, and enums are present
- remove accidental drops or environment-specific artifacts
- keep deterministic names for indexes/constraints

### Step 4: Apply baseline

```bash
alembic upgrade head
```

### Step 5: Stamp existing staging/prod if pre-existing schema exists

Use only if schema is already equivalent and verified.

```bash
alembic stamp <baseline_revision_id>
```

## Forward-Only Revision Policy

Rules:

- no destructive downgrades
- no mutation of old migration files after merge
- fix mistakes with a new corrective forward migration
- one migration PR should include both model diff and revision

Recommended revision naming:

- `YYYY_MM_DD_NNNN_short_description.py`

Branching guidance:

- rebase feature branch and regenerate migration when concurrent schema changes occur
- resolve multi-head state before merge using `alembic merge` only when unavoidable

## Example Migration Pipeline

1. update SQLAlchemy models
2. run `alembic revision --autogenerate -m "add rival sect daily events indexes"`
3. manually review generated operations
4. run `alembic upgrade head` locally
5. run tests
6. open PR with:
   - model changes
   - migration file
   - tests validating new constraints/indexes
7. CI runs migration checks
8. staging deploy runs migration job before app rollout
9. production deploy runs migration job in maintenance-safe window

## CI Validation Strategy

Required checks:

- migration scripts import and run
- database can upgrade from empty to `head`
- no drift between models and migration head (`alembic check`)
- forward-only policy enforcement

Failure conditions:

- pending autogenerate operations detected
- multiple heads without explicit merge strategy
- migration file contains downgrade operations violating policy

## Local Development Workflow

```bash
# one-time
cp .env.example .env
export DB_USER=wuxia DB_PASS=wuxia DB_HOST=localhost DB_NAME=wuxia

# create and apply a migration
.venv/bin/python -m alembic revision --autogenerate -m "describe_new_schema_change"
.venv/bin/python -m alembic upgrade head

# verify no drift
.venv/bin/python -m alembic check

# inspect current head
.venv/bin/python -m alembic heads
.venv/bin/python -m alembic history --verbose
```

Developer rules:

- never hand-edit `schema.sql` without matching migration and model updates
- if autogenerate misses objects (partial indexes, triggers), add explicit `op.execute(...)`
- include migration-focused tests for critical constraints

## Staging Deployment Workflow

Release order:

1. build app artifact
2. run migration job against staging DB
3. verify `alembic current` equals `alembic heads`
4. run smoke tests (auth, sect ownership, agent query paths)
5. shift traffic to new app version

## Environment Notes

Known local constraints from this workspace:

- if no local PostgreSQL is available, migration execution cannot be validated end-to-end
- integration tests depending on PostgreSQL should be gated behind an explicit environment variable
- forward-only static checks still run without a live database
- use `docs/deployment/postgres-integration-testing.md` to construct a valid URL and verify local reachability

Rollback model:

- because policy is forward-only, operational rollback is:
  - app rollback to previous image if compatible
  - DB restore via PITR for severe incidents
  - otherwise apply corrective forward migration

## Domain Integrity Checks

For each migration touching core gameplay state, include assertions/tests for:

- Agents: `agents.sect_id` integrity and required indexes
- Relationships: directional relation uniqueness and score bounds
- Memories: source-event references and retention fields
- Events: append-only behavior and event type compatibility

## Character Identity Migration (expand / backfill / dual-write / switch reads / contract)

`agents.identity` (JSONB, nullable) holds `CharacterIdentity`; `agents.name` stays as its formal form.

1. **Expand** (`2026_10_09_0031`): add the column; leave `name` and `uq_agents_sect_id_name` alone.
2. **Backfill** (same revision, idempotent, NULL rows only): stored name parts that reproduce `name` are
   split; every other row becomes one given name with `source = legacy_name`.
3. **Dual-write**: new agents (founders, arrivals) write `identity` and `name` together; founder provisioning
   is idempotent by `founding_order`, not by name.
4. **Switch reads**: use `resolve_identity`, which trusts a stored record only while it still matches `name`.
5. **Contract** (separate forward revision, later): replace `uq_agents_sect_id_name` once no code treats a
   display name as a key; then retire `legacy_name` rows by re-splitting where the pack allows.

Roles come from `traits[0].role` / `founding_order` and relationships, never from names.

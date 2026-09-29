# Alembic Versions

This folder is append-only.

Rules:

- commit one new migration file per schema change set
- do not modify existing committed revisions
- keep `downgrade()` forward-only (raise `NotImplementedError`)
- fix issues with corrective forward migrations

Exception for a bootstrap-blocking historical defect: if an earlier revision fails on a pristine database before a corrective migration can run, a narrowly scoped idempotent prerequisite repair may be added to that revision. Pair it with a new forward repair for databases already stamped past the affected revision, and validate both upgrade paths against PostgreSQL. Document the exception and preserve existing data.

Suggested filename pattern:

- `YYYY_MM_DD_NNNN_description.py`

# Alembic Versions

This folder is append-only.

Rules:

- commit one new migration file per schema change set
- do not modify existing committed revisions
- keep `downgrade()` forward-only (raise `NotImplementedError`)
- fix issues with corrective forward migrations

Suggested filename pattern:

- `YYYY_MM_DD_NNNN_description.py`

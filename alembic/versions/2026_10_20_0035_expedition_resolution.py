"""Persist deterministic expedition resolution and canonical event links.

Revision ID: 2026_10_20_0035
Revises: 2026_10_14_0034

Forward-only expand migration. Existing pending submissions remain pending until
the site profile and source-backed resolver inputs are available.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "2026_10_20_0035"
down_revision: Union[str, None] = "2026_10_14_0034"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TYPE event_type ADD VALUE IF NOT EXISTS 'expedition'")
    op.execute(
        "ALTER TYPE event_type ADD VALUE IF NOT EXISTS 'discovery'"
    )
    op.execute("ALTER TABLE expedition_submissions ADD COLUMN IF NOT EXISTS outcome JSON NULL")
    op.execute(
        "ALTER TABLE expedition_submissions ADD COLUMN IF NOT EXISTS "
        "resolution_event_id UUID NULL"
    )
    op.execute(
        "ALTER TABLE expedition_submissions ADD COLUMN IF NOT EXISTS "
        "discovery_event_ids JSON NOT NULL DEFAULT '[]'::json"
    )
    op.execute(
        "ALTER TABLE expedition_submissions ADD COLUMN IF NOT EXISTS "
        "resolution_blockers JSON NOT NULL DEFAULT '[]'::json"
    )
    op.execute(
        "ALTER TABLE expedition_submissions ADD COLUMN IF NOT EXISTS "
        "resolved_at TIMESTAMPTZ NULL"
    )
    op.execute(
        "ALTER TABLE expedition_submissions ADD COLUMN IF NOT EXISTS "
        "resolution_attempted_at TIMESTAMPTZ NULL"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_expedition_submissions_resolution_attempted_at "
        "ON expedition_submissions (resolution_attempted_at)"
    )
    op.execute(
        "ALTER TABLE historical_sites ADD COLUMN IF NOT EXISTS "
        "last_transition_event_id UUID NULL"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_expedition_submissions_resolution_event "
        "ON expedition_submissions (resolution_event_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")
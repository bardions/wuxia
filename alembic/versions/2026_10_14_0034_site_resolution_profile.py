"""Persist explicit, source-backed site resolution profiles.

Revision ID: 2026_10_14_0034
Revises: 2026_10_13_0033

Legacy sites remain NULL and are not resolvable until canonical profile facts exist.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_14_0034"
down_revision: str | None = "2026_10_13_0033"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        "ALTER TABLE historical_sites ADD COLUMN IF NOT EXISTS resolution_profile JSONB NULL"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")

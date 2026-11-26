"""Add authoritative lifecycle timing to sect action records.

Revision ID: 2026_09_16_0021
Revises: 2026_09_16_0020
"""

import sqlalchemy as sa

from alembic import op

revision = "2026_09_16_0021"
down_revision = "2026_09_16_0020"
branch_labels = None
depends_on = None
FORWARD_ONLY = True


def upgrade() -> None:
    op.add_column(
        "sect_action_idempotency",
        sa.Column("status", sa.String(length=24), nullable=False, server_default="committed"),
    )
    op.add_column(
        "sect_action_idempotency",
        sa.Column(
            "timing_era", sa.String(length=24), nullable=False, server_default="developing_sect"
        ),
    )
    op.add_column(
        "sect_action_idempotency",
        sa.Column("expected_return_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "sect_action_idempotency",
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute(
        "UPDATE sect_action_idempotency SET expected_return_at = created_at WHERE "
        "expected_return_at IS NULL"
    )
    op.alter_column("sect_action_idempotency", "expected_return_at", nullable=False)


def downgrade() -> None:
    raise NotImplementedError("Forward-only migrations are required for this project.")

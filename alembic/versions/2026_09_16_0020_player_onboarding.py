"""Persist first-visit onboarding completion on players.

Revision ID: 2026_09_16_0020
Revises: 2026_09_15_0019
"""
import sqlalchemy as sa

from alembic import op

revision = "2026_09_16_0020"
down_revision = "2026_09_15_0019"
branch_labels = None
depends_on = None
FORWARD_ONLY = True


def upgrade() -> None:
    op.add_column(
        "players",
        sa.Column("arrival_letter_completed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migrations are required for this project.")

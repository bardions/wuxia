"""Record whether a chronicle used the model or deterministic rendering.

Revision ID: 2026_09_23_0023
Revises: 2026_09_16_0022
"""
import sqlalchemy as sa

from alembic import op

revision = "2026_09_23_0023"
down_revision = "2026_09_16_0022"
branch_labels = None
depends_on = None
FORWARD_ONLY = True


def upgrade() -> None:
    op.add_column(
        "daily_chronicles",
        sa.Column(
            "generation_mode",
            sa.String(length=32),
            nullable=False,
            server_default="llm",
        ),
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migrations are required for this project.")

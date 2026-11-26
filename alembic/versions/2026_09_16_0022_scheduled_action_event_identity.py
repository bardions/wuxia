"""Persist stable future event identity for delayed sect actions.

Revision ID: 2026_09_16_0022
Revises: 2026_09_16_0021
"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "2026_09_16_0022"
down_revision = "2026_09_16_0021"
branch_labels = None
depends_on = None
FORWARD_ONLY = True


def upgrade() -> None:
    op.add_column(
        "sect_action_idempotency",
        sa.Column("resolution_event_id", UUID(as_uuid=True), nullable=True),
    )
    op.create_unique_constraint(
        "uq_sect_action_resolution_event_id",
        "sect_action_idempotency",
        ["resolution_event_id"],
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migrations are required for this project.")
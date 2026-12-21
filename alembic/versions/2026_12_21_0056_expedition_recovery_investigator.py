"""Persist an explicitly selected expedition evidence investigator.

Revision ID: 2026_12_21_0056
Revises: 2026_12_21_0055
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_12_21_0056"
down_revision: str | None = "2026_12_21_0055"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.add_column(
        "expedition_submissions",
        sa.Column("recovery_agent_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_expedition_submissions_recovery_agent",
        "expedition_submissions",
        "agents",
        ["recovery_agent_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Expedition recovery attribution is forward-only; restore from backup/PITR "
        "or a corrective migration."
    )

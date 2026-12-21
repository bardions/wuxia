"""Add source-event-backed Discovery growth for recovered expedition evidence.

Revision ID: 2026_12_21_0055
Revises: 2026_12_03_0054
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_12_21_0055"
down_revision: str | None = "2026_12_03_0054"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.drop_constraint(
        op.f("ck_agent_attribute_states_supported_key"),
        "agent_attribute_states",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_agent_attribute_states_supported_key"),
        "agent_attribute_states",
        "attribute_key IN ('wisdom', 'discovery')",
    )
    op.drop_constraint(
        op.f("ck_agent_attribute_growth_records_supported_key"),
        "agent_attribute_growth_records",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_agent_attribute_growth_records_supported_key"),
        "agent_attribute_growth_records",
        "attribute_key IN ('wisdom', 'discovery')",
    )
    op.alter_column(
        "agent_attribute_growth_records",
        "source_action_id",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=True,
    )
    op.create_check_constraint(
        op.f("ck_agent_attribute_growth_source_identity"),
        "agent_attribute_growth_records",
        "(attribute_key = 'wisdom' AND source_action_id IS NOT NULL) "
        "OR (attribute_key = 'discovery' AND source_action_id IS NULL)",
    )
    op.create_index(
        "uq_agent_attribute_growth_agent_attribute_event",
        "agent_attribute_growth_records",
        ["agent_id", "attribute_key", "source_event_id"],
        unique=True,
        postgresql_where=sa.text("source_action_id IS NULL"),
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Character development is forward-only; restore from backup/PITR "
        "or a corrective migration."
    )

"""Add the attributed Wisdom development pilot.

Revision ID: 2026_12_03_0054
Revises: 2026_11_10_0053
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_12_03_0054"
down_revision: str | None = "2026_11_10_0053"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.create_table(
        "agent_attribute_states",
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("attribute_key", sa.String(length=32), nullable=False),
        sa.Column("current_value", sa.SmallInteger(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "attribute_key = 'wisdom'",
            name=op.f("ck_agent_attribute_states_supported_key"),
        ),
        sa.CheckConstraint(
            "current_value >= 0 AND current_value <= 100",
            name=op.f("ck_agent_attribute_states_value_range"),
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name="fk_agent_attribute_states_agent",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "agent_id",
            "attribute_key",
            name="pk_agent_attribute_states",
        ),
    )
    op.create_table(
        "agent_attribute_growth_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("attribute_key", sa.String(length=32), nullable=False),
        sa.Column("source_action_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("previous_value", sa.SmallInteger(), nullable=False),
        sa.Column("gained_value", sa.SmallInteger(), nullable=False),
        sa.Column("new_value", sa.SmallInteger(), nullable=False),
        sa.Column("ruleset_version", sa.String(length=64), nullable=False),
        sa.Column("source_occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "attribute_key = 'wisdom'",
            name=op.f("ck_agent_attribute_growth_records_supported_key"),
        ),
        sa.CheckConstraint(
            "previous_value >= 0 AND previous_value < 100",
            name=op.f("ck_agent_attribute_growth_records_previous_range"),
        ),
        sa.CheckConstraint(
            "gained_value > 0 AND new_value <= 100 "
            "AND new_value = previous_value + gained_value",
            name=op.f("ck_agent_attribute_growth_records_value_transition"),
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name="fk_agent_attribute_growth_records_agent",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_action_id"],
            ["sect_action_idempotency.id"],
            name="fk_agent_attribute_growth_action",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_event_id"],
            ["events.id"],
            name="fk_agent_attribute_growth_event",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_agent_attribute_growth_records"),
        sa.UniqueConstraint(
            "source_action_id",
            "attribute_key",
            name="uq_agent_attribute_growth_source",
        ),
    )
    op.create_index(
        "ix_agent_attribute_growth_agent_created",
        "agent_attribute_growth_records",
        ["agent_id", "created_at"],
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Character development is forward-only; restore from backup/PITR "
        "or a corrective migration."
    )

"""Add structured route detection and Perception attribution.

Revision ID: 2026_12_22_0059
Revises: 2026_12_22_0058
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_12_22_0059"
down_revision: str | None = "2026_12_22_0058"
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
        "attribute_key IN ('wisdom', 'discovery', 'exploration', 'perception')",
    )
    op.drop_constraint(
        op.f("ck_agent_attribute_growth_records_supported_key"),
        "agent_attribute_growth_records",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_agent_attribute_growth_records_supported_key"),
        "agent_attribute_growth_records",
        "attribute_key IN ('wisdom', 'discovery', 'exploration', 'perception')",
    )
    op.drop_constraint(
        op.f("ck_agent_attribute_growth_source_identity"),
        "agent_attribute_growth_records",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_agent_attribute_growth_source_identity"),
        "agent_attribute_growth_records",
        "(attribute_key = 'wisdom' AND source_action_id IS NOT NULL) "
        "OR (attribute_key IN ('discovery', 'exploration', 'perception') "
        "AND source_action_id IS NULL)",
    )

    op.add_column(
        "exploration_routes",
        sa.Column("detection_kind", sa.String(length=16), nullable=True),
    )
    op.add_column(
        "exploration_routes",
        sa.Column("detection_threshold", sa.SmallInteger(), nullable=True),
    )
    op.add_column(
        "exploration_routes",
        sa.Column("detection_fact_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_unique_constraint(
        op.f("uq_exploration_routes_detection_fact_id"),
        "exploration_routes",
        ["detection_fact_id"],
    )
    op.add_column(
        "exploration_routes",
        sa.Column("detection_author_player_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "exploration_routes",
        sa.Column("detection_authored_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_exploration_routes_detection_author"),
        "exploration_routes",
        "players",
        ["detection_author_player_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_check_constraint(
        op.f("ck_exploration_routes_detection_fact"),
        "exploration_routes",
        "(detection_kind IS NULL AND detection_threshold IS NULL AND detection_fact_id IS NULL "
        "AND detection_author_player_id IS NULL AND detection_authored_at IS NULL) OR "
        "(detection_kind IS NOT NULL AND detection_kind IN ('clue', 'hazard') "
        "AND detection_threshold IS NOT NULL AND detection_threshold BETWEEN 0 AND 100 "
        "AND detection_fact_id IS NOT NULL AND detection_author_player_id IS NOT NULL "
        "AND detection_authored_at IS NOT NULL)",
    )

    op.create_table(
        "route_detection_records",
        sa.Column("route_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("detection_fact_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("detection_kind", sa.String(length=16), nullable=False),
        sa.Column("detector_agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("first_detection_event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "detection_kind IN ('clue', 'hazard')",
            name=op.f("ck_route_detection_records_kind"),
        ),
        sa.ForeignKeyConstraint(
            ["route_id"],
            ["exploration_routes.id"],
            name=op.f("fk_route_detection_records_route"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["detector_agent_id"],
            ["agents.id"],
            name=op.f("fk_route_detection_records_detector"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["first_detection_event_id"],
            ["events.id"],
            name=op.f("fk_route_detection_records_event"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("route_id", name=op.f("pk_route_detection_records")),
    )

    op.add_column(
        "expedition_submissions",
        sa.Column("detector_agent_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("detection_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_expedition_submissions_detector_agent"),
        "expedition_submissions",
        "agents",
        ["detector_agent_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_check_constraint(
        op.f("ck_expedition_submissions_detection_snapshot_shape"),
        "expedition_submissions",
        "(detector_agent_id IS NULL AND detection_snapshot IS NULL) OR "
        "(route_id IS NOT NULL AND detector_agent_id IS NOT NULL "
        "AND detection_snapshot IS NOT NULL)",
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Perception route detection is forward-only; restore from backup/PITR "
        "or a corrective migration."
    )

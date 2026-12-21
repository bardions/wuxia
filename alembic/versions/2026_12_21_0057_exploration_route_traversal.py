"""Add authored route traversal and Exploration attribution.

Revision ID: 2026_12_21_0057
Revises: 2026_12_21_0056
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_12_21_0057"
down_revision: str | None = "2026_12_21_0056"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TYPE event_type ADD VALUE IF NOT EXISTS 'exploration'")
    op.execute("ALTER TYPE event_participant_role ADD VALUE IF NOT EXISTS 'traverser'")

    op.drop_constraint(
        op.f("ck_agent_attribute_states_supported_key"),
        "agent_attribute_states",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_agent_attribute_states_supported_key"),
        "agent_attribute_states",
        "attribute_key IN ('wisdom', 'discovery', 'exploration')",
    )
    op.drop_constraint(
        op.f("ck_agent_attribute_growth_records_supported_key"),
        "agent_attribute_growth_records",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_agent_attribute_growth_records_supported_key"),
        "agent_attribute_growth_records",
        "attribute_key IN ('wisdom', 'discovery', 'exploration')",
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
        "OR (attribute_key IN ('discovery', 'exploration') AND source_action_id IS NULL)",
    )

    op.create_table(
        "exploration_routes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("author_player_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("route_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("base_duration_seconds", sa.Integer(), nullable=False, server_default="900"),
        sa.Column("traversable", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("route_version > 0", name=op.f("ck_exploration_routes_version")),
        sa.CheckConstraint(
            "base_duration_seconds BETWEEN 900 AND 43200",
            name=op.f("ck_exploration_routes_duration"),
        ),
        sa.ForeignKeyConstraint(
            ["author_player_id"], ["players.id"], name=op.f("fk_exploration_routes_author_player"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sect_id"], ["sects.id"], name=op.f("fk_exploration_routes_sect"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["site_id"],
            ["historical_sites.id"],
            name=op.f("fk_exploration_routes_site"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exploration_routes")),
        sa.UniqueConstraint("sect_id", "site_id", name="uq_exploration_routes_sect_site"),
    )
    op.create_index(
        op.f("ix_exploration_routes_sect_id"), "exploration_routes", ["sect_id"], unique=False
    )
    op.create_table(
        "agent_route_familiarity",
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("route_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("first_traversal_event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("route_version", sa.Integer(), nullable=False),
        sa.Column("first_traversed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "route_version > 0", name=op.f("ck_agent_route_familiarity_version")
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"], ["agents.id"], name=op.f("fk_agent_route_familiarity_agent"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["first_traversal_event_id"],
            ["events.id"],
            name=op.f("fk_agent_route_familiarity_first_event"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["route_id"],
            ["exploration_routes.id"],
            name=op.f("fk_agent_route_familiarity_route"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "agent_id", "route_id", name="pk_agent_route_familiarity"
        ),
    )
    op.create_index(
        "ix_agent_route_familiarity_route",
        "agent_route_familiarity",
        ["route_id", "agent_id"],
        unique=False,
    )

    op.add_column(
        "expedition_submissions",
        sa.Column("route_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "expedition_submissions", sa.Column("route_version", sa.Integer(), nullable=True)
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("route_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "expedition_submissions", sa.Column("traversal_status", sa.String(length=16), nullable=True)
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("traversal_expected_return_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("traversal_completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("traversal_resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("traversal_event_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("traversal_result", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column(
            "traversal_blockers",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.create_foreign_key(
        op.f("fk_expedition_submissions_route"),
        "expedition_submissions",
        "exploration_routes",
        ["route_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        op.f("fk_expedition_submissions_traversal_event"),
        "expedition_submissions",
        "events",
        ["traversal_event_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_check_constraint(
        op.f("ck_expedition_submissions_traversal_status"),
        "expedition_submissions",
        "traversal_status IS NULL OR traversal_status IN "
        "('pending', 'completed', 'failed', 'blocked')",
    )
    op.create_check_constraint(
        op.f("ck_expedition_submissions_traversal_shape"),
        "expedition_submissions",
        "(route_id IS NULL AND route_version IS NULL AND route_snapshot IS NULL "
        "AND traversal_status IS NULL AND traversal_expected_return_at IS NULL "
        "AND traversal_completed_at IS NULL AND traversal_resolved_at IS NULL "
        "AND traversal_event_id IS NULL "
        "AND traversal_result IS NULL) OR "
        "(route_id IS NOT NULL AND route_version > 0 AND route_snapshot IS NOT NULL "
        "AND traversal_status IS NOT NULL AND traversal_expected_return_at IS NOT NULL "
        "AND ((traversal_status = 'pending' AND traversal_resolved_at IS NULL "
        "AND traversal_event_id IS NULL AND traversal_result IS NULL) OR "
        "(traversal_status <> 'pending' AND traversal_resolved_at IS NOT NULL "
        "AND traversal_event_id IS NOT NULL AND traversal_result IS NOT NULL "
        "AND ((traversal_status = 'completed' AND traversal_completed_at IS NOT NULL) "
        "OR (traversal_status <> 'completed' AND traversal_completed_at IS NULL)))))",
    )
    op.add_column(
        "expedition_submissions",
        sa.Column(
            "traversal_retry_count",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("traversal_last_error", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("traversal_next_attempt_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "expedition_submissions",
        sa.Column("traversal_dead_lettered_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        op.f("ck_expedition_submissions_traversal_retry_count"),
        "expedition_submissions",
        "traversal_retry_count >= 0",
    )
    op.create_index(
        "ix_expedition_submissions_traversal_due",
        "expedition_submissions",
        [
            "traversal_expected_return_at",
            "traversal_next_attempt_at",
            "submitted_at",
        ],
        unique=False,
        postgresql_where=sa.text("traversal_status = 'pending'"),
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Exploration route traversal is forward-only; restore from backup/PITR "
        "or a corrective migration."
    )

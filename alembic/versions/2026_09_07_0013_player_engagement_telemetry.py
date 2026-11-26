"""player_engagement_telemetry

Revision ID: 2026_09_07_0013
Revises: 2026_09_07_0012
Create Date: 2026-09-07 00:45:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_09_07_0013"
down_revision: str | None = "2026_09_07_0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.create_table(
        "player_engagement_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["players.id"],
            ondelete="CASCADE",
            name=op.f("fk_player_engagement_events_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["sect_id"],
            ["sects.id"],
            ondelete="SET NULL",
            name=op.f("fk_player_engagement_events_sect_id_sects"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_player_engagement_events")),
    )
    op.create_index(
        op.f("ix_player_engagement_events_player_id"),
        "player_engagement_events",
        ["player_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_player_engagement_events_sect_id"),
        "player_engagement_events",
        ["sect_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_player_engagement_events_event_type"),
        "player_engagement_events",
        ["event_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_player_engagement_events_created_at"),
        "player_engagement_events",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

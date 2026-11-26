"""sect_action_idempotency

Revision ID: 2026_09_07_0012
Revises: 2026_09_04_0011
Create Date: 2026-09-07 00:12:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_09_07_0012"
down_revision: str | None = "2026_09_04_0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.create_table(
        "sect_action_idempotency",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idempotency_key", sa.String(length=160), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("response_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["players.id"],
            ondelete="CASCADE",
            name=op.f("fk_sect_action_idempotency_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["sect_id"],
            ["sects.id"],
            ondelete="CASCADE",
            name=op.f("fk_sect_action_idempotency_sect_id_sects"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sect_action_idempotency")),
        sa.UniqueConstraint(
            "player_id", "idempotency_key", name="uq_sect_action_idempotency_player_key"
        ),
    )
    op.create_index(
        op.f("ix_sect_action_idempotency_player_id"),
        "sect_action_idempotency",
        ["player_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_sect_action_idempotency_sect_id"),
        "sect_action_idempotency",
        ["sect_id"],
        unique=False,
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

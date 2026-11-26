"""daily_chronicles_and_journals

Revision ID: 2026_09_02_0003
Revises: 2026_09_02_0002
Create Date: 2026-09-02 02:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_09_02_0003"
down_revision: str | None = "2026_09_02_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.create_table(
        "daily_chronicles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("simulation_date", sa.Date(), nullable=False),
        sa.Column("narrative", sa.Text(), nullable=False),
        sa.Column("style", sa.String(length=32), nullable=False),
        sa.Column("locale", sa.String(length=16), nullable=False),
        sa.Column("used_fallback", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("word_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completion_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("model_deployment", sa.String(length=120), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["daily_simulation_runs.id"],
            name=op.f("fk_daily_chronicles_run_id_daily_simulation_runs"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sect_id"],
            ["sects.id"],
            name=op.f("fk_daily_chronicles_sect_id_sects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_daily_chronicles")),
        sa.UniqueConstraint("run_id", name=op.f("uq_daily_chronicles_run_id")),
    )
    op.create_index(
        op.f("ix_daily_chronicles_generated_at"), "daily_chronicles", ["generated_at"], unique=False
    )
    op.create_index(
        op.f("ix_daily_chronicles_run_id"), "daily_chronicles", ["run_id"], unique=False
    )
    op.create_index(
        op.f("ix_daily_chronicles_sect_id"), "daily_chronicles", ["sect_id"], unique=False
    )
    op.create_index(
        op.f("ix_daily_chronicles_simulation_date"),
        "daily_chronicles",
        ["simulation_date"],
        unique=False,
    )

    op.create_table(
        "agent_journals",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chronicle_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("linked_event_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("entry_text", sa.Text(), nullable=False),
        sa.Column("word_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name=op.f("fk_agent_journals_agent_id_agents"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["chronicle_id"],
            ["daily_chronicles.id"],
            name=op.f("fk_agent_journals_chronicle_id_daily_chronicles"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["linked_event_id"],
            ["events.id"],
            name=op.f("fk_agent_journals_linked_event_id_events"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["daily_simulation_runs.id"],
            name=op.f("fk_agent_journals_run_id_daily_simulation_runs"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sect_id"],
            ["sects.id"],
            name=op.f("fk_agent_journals_sect_id_sects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agent_journals")),
        sa.UniqueConstraint("run_id", "agent_id", name="uq_agent_journals_run_agent"),
    )
    op.create_index(
        op.f("ix_agent_journals_agent_id"), "agent_journals", ["agent_id"], unique=False
    )
    op.create_index(
        op.f("ix_agent_journals_chronicle_id"), "agent_journals", ["chronicle_id"], unique=False
    )
    op.create_index(
        op.f("ix_agent_journals_created_at"), "agent_journals", ["created_at"], unique=False
    )
    op.create_index(op.f("ix_agent_journals_run_id"), "agent_journals", ["run_id"], unique=False)
    op.create_index(op.f("ix_agent_journals_sect_id"), "agent_journals", ["sect_id"], unique=False)


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

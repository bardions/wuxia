"""story_chain_engine

Revision ID: 2026_09_02_0006
Revises: 2026_09_02_0005
Create Date: 2026-09-02 10:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_02_0006"
down_revision: str | None = "2026_09_02_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS story_event_chains (
            id UUID PRIMARY KEY,
            chain_id UUID NOT NULL,
            root_event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            initiator_agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            target_agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            step_kind VARCHAR(40) NOT NULL,
            event_type event_type NOT NULL,
            scheduled_for TIMESTAMPTZ NOT NULL,
            status VARCHAR(32) NOT NULL DEFAULT 'pending',
            produced_event_id UUID UNIQUE REFERENCES events(id) ON DELETE SET NULL,
            payload JSONB NOT NULL DEFAULT '{}'::jsonb,
            retry_count INTEGER NOT NULL DEFAULT 0,
            max_retries INTEGER NOT NULL DEFAULT 5,
            created_at TIMESTAMPTZ NOT NULL,
            processed_at TIMESTAMPTZ,
            last_error VARCHAR(500),
            CONSTRAINT ck_story_event_chains_no_self CHECK (initiator_agent_id <> target_agent_id),
            CONSTRAINT uq_story_chain_unique_step UNIQUE (
                root_event_id,
                initiator_agent_id,
                target_agent_id,
                step_kind
            )
        );
        """
    )

    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_story_event_chains_chain_id
            ON story_event_chains (chain_id);
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_story_event_chains_root_event_id
            ON story_event_chains (root_event_id);
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_story_event_chains_sect_id
            ON story_event_chains (sect_id);
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_story_event_chains_schedule
            ON story_event_chains (status, scheduled_for ASC);
        """
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

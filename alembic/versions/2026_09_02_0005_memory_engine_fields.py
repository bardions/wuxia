"""memory_engine_fields

Revision ID: 2026_09_02_0005
Revises: 2026_09_02_0004
Create Date: 2026-09-02 08:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_02_0005"
down_revision: str | None = "2026_09_02_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS memories (
            id UUID PRIMARY KEY,
            agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            event_id UUID REFERENCES events(id) ON DELETE SET NULL,
            source_event_id UUID,
            memory_type VARCHAR(32) NOT NULL,
            summary TEXT NOT NULL,
            importance DOUBLE PRECISION NOT NULL DEFAULT 0.5,
            emotional_weight DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            replay_count INTEGER NOT NULL DEFAULT 0,
            timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            expires_at TIMESTAMPTZ,
            last_recalled_at TIMESTAMPTZ
        );
        """
    )

    op.execute(
        """
        ALTER TABLE memories
            ADD COLUMN IF NOT EXISTS source_event_id UUID;
        """
    )

    op.execute(
        """
        ALTER TABLE memories
            ADD COLUMN IF NOT EXISTS timestamp TIMESTAMPTZ;
        """
    )

    op.execute(
        """
        UPDATE memories
        SET source_event_id = event_id
        WHERE source_event_id IS NULL
          AND event_id IS NOT NULL;
        """
    )

    op.execute(
        """
        UPDATE memories
        SET timestamp = created_at
        WHERE timestamp IS NULL;
        """
    )

    op.execute(
        """
        ALTER TABLE memories
            ALTER COLUMN timestamp SET NOT NULL,
            ALTER COLUMN timestamp SET DEFAULT NOW();
        """
    )

    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_memories_source_event_id
            ON memories (source_event_id);
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_memories_timestamp
            ON memories (timestamp DESC);
        """
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

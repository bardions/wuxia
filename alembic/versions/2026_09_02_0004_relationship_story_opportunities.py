"""relationship_story_opportunities

Revision ID: 2026_09_02_0004
Revises: 2026_09_02_0003
Create Date: 2026-09-02 05:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_02_0004"
down_revision: str | None = "2026_09_02_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS relationships (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            source_agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            target_agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            relationship_type VARCHAR(40) NOT NULL DEFAULT 'neutral',
            score INTEGER NOT NULL DEFAULT 0,
            previous_type VARCHAR(40),
            last_event_id UUID REFERENCES events(id) ON DELETE SET NULL,
            updated_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_relationships_direction UNIQUE (source_agent_id, target_agent_id),
            CONSTRAINT ck_relationships_no_self CHECK (source_agent_id <> target_agent_id),
            CONSTRAINT ck_relationships_score_bounds CHECK (score BETWEEN -100 AND 100)
        );
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS relationship_changes (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            source_agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            target_agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            relationship_event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            interaction_kind VARCHAR(40) NOT NULL,
            score_before INTEGER NOT NULL,
            score_after INTEGER NOT NULL,
            delta INTEGER NOT NULL,
            old_type VARCHAR(40) NOT NULL,
            new_type VARCHAR(40) NOT NULL,
            story_hook VARCHAR(240) NOT NULL,
            occurred_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT ck_relationship_changes_no_self CHECK (source_agent_id <> target_agent_id),
            CONSTRAINT ck_relationship_changes_score_before CHECK (
                score_before BETWEEN -100 AND 100
            ),
            CONSTRAINT ck_relationship_changes_score_after CHECK (score_after BETWEEN -100 AND 100)
        );
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'ck_relationships_score_bounds'
            ) THEN
                ALTER TABLE relationships
                    ADD CONSTRAINT ck_relationships_score_bounds
                    CHECK (score BETWEEN -100 AND 100);
            END IF;
        END $$;
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'ck_relationships_no_self'
            ) THEN
                ALTER TABLE relationships
                    ADD CONSTRAINT ck_relationships_no_self
                    CHECK (source_agent_id <> target_agent_id);
            END IF;
        END $$;
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uq_relationships_direction
            ON relationships (source_agent_id, target_agent_id);
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_relationship_changes_sect_id ON "
        "relationship_changes (sect_id);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_relationship_changes_source_agent_id ON "
        "relationship_changes (source_agent_id);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_relationship_changes_target_agent_id ON "
        "relationship_changes (target_agent_id);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_relationship_changes_event_id ON "
        "relationship_changes (relationship_event_id);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_relationship_changes_occurred_at ON "
        "relationship_changes (occurred_at DESC);"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

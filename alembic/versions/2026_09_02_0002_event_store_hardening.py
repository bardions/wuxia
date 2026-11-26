"""event_store_hardening

Revision ID: 2026_09_02_0002
Revises: 2026_09_02_0001
Create Date: 2026-09-02 00:30:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_02_0002"
down_revision: str | None = "2026_09_02_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS world_events (
            global_position BIGSERIAL PRIMARY KEY,
            event_id UUID NOT NULL UNIQUE,
            stream_id UUID NOT NULL,
            stream_version INTEGER NOT NULL,
            kind VARCHAR(64) NOT NULL,
            actor_id UUID NOT NULL,
            sect_id UUID NOT NULL,
            occurred_at TIMESTAMPTZ NOT NULL,
            payload JSONB NOT NULL DEFAULT '{}'::jsonb,
            metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            CONSTRAINT uq_world_events_stream_version UNIQUE (stream_id, stream_version)
        );
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_world_events_event_id ON world_events (event_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_world_events_stream_id ON world_events (stream_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_world_events_kind ON world_events (kind);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_world_events_actor_id ON world_events (actor_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_world_events_sect_id ON world_events (sect_id);")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_world_events_occurred_at ON world_events (occurred_at);"
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS event_outbox (
            id UUID PRIMARY KEY,
            event_id UUID NOT NULL UNIQUE,
            kind VARCHAR(64) NOT NULL,
            idempotency_key VARCHAR(160),
            payload JSONB NOT NULL DEFAULT '{}'::jsonb,
            metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            status VARCHAR(32) NOT NULL DEFAULT 'pending',
            retry_count INTEGER NOT NULL DEFAULT 0,
            max_retries INTEGER NOT NULL DEFAULT 10,
            next_retry_at TIMESTAMPTZ NULL,
            created_at TIMESTAMPTZ NOT NULL,
            published_at TIMESTAMPTZ NULL,
            dead_lettered_at TIMESTAMPTZ NULL,
            last_error VARCHAR(500) NULL
        );
        """
    )
    op.execute("ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(160);")
    op.execute(
        "ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS max_retries INTEGER NOT NULL DEFAULT 10;"
    )
    op.execute("ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS next_retry_at TIMESTAMPTZ NULL;")
    op.execute(
        "ALTER TABLE event_outbox ADD COLUMN IF NOT EXISTS dead_lettered_at TIMESTAMPTZ NULL;"
    )

    op.execute(
        "UPDATE event_outbox SET idempotency_key = event_id::text WHERE idempotency_key IS NULL;"
    )
    op.execute("ALTER TABLE event_outbox ALTER COLUMN idempotency_key SET NOT NULL;")

    op.execute("CREATE INDEX IF NOT EXISTS ix_event_outbox_event_id ON event_outbox (event_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_event_outbox_kind ON event_outbox (kind);")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_event_outbox_idempotency_key ON event_outbox "
        "(idempotency_key);"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_event_outbox_idempotency_key ON event_outbox "
        "(idempotency_key);"
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_event_outbox_status ON event_outbox (status);")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_event_outbox_created_at ON event_outbox (created_at);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_event_outbox_next_retry_at ON event_outbox (next_retry_at);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_event_outbox_retry_scan ON event_outbox (status, "
        "next_retry_at);"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

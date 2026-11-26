"""Create the rival sect daily event projection table.

Revision ID: 2026_09_29_0027
Revises: 2026_09_29_0026
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_29_0027"
down_revision: str | None = "2026_09_29_0026"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS rival_sect_daily_events (
            id UUID NOT NULL CONSTRAINT pk_rival_sect_daily_events PRIMARY KEY,
            player_sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            rival_sect_id UUID NOT NULL REFERENCES rival_sects(id) ON DELETE CASCADE,
            event_type rival_sect_event_type NOT NULL,
            severity DOUBLE PRECISION NOT NULL,
            headline VARCHAR(180) NOT NULL,
            summary TEXT NOT NULL,
            payload JSONB NOT NULL,
            occurred_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_rival_sect_daily_events_player_sect_id ON "
        "rival_sect_daily_events (player_sect_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_rival_sect_daily_events_rival_sect_id ON "
        "rival_sect_daily_events (rival_sect_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_rival_sect_daily_events_occurred_at ON "
        "rival_sect_daily_events (occurred_at)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

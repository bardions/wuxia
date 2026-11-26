"""Project canonical stream sequence onto narrative events.

Revision ID: 2026_11_05_0047
Revises: 2026_11_05_0046
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0047"
down_revision: str | None = "2026_11_05_0046"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TABLE events ADD COLUMN IF NOT EXISTS stream_id UUID")
    op.execute("ALTER TABLE events ADD COLUMN IF NOT EXISTS stream_version INTEGER")
    op.execute(
        """
        UPDATE events AS narrative
        SET stream_id = world.stream_id,
            stream_version = world.stream_version,
            simulation_date = COALESCE(narrative.simulation_date, world.simulation_date)
        FROM world_events AS world
        WHERE world.event_id = narrative.id
          AND (
              narrative.stream_id IS NULL
              OR narrative.stream_version IS NULL
              OR narrative.simulation_date IS NULL
          )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_events_canonical_chronology "
        "ON events (sect_id, simulation_date, stream_version, id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_events_source_chronology "
        "ON events (sect_id, simulation_date, id)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Canonical event ordering is forward-only; restore via backup/PITR or a corrective "
        "migration."
    )

"""Add canonical in-world dates to event records.

Revision ID: 2026_11_05_0046
Revises: 2026_11_05_0045
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0046"
down_revision: str | None = "2026_11_05_0045"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TABLE events ADD COLUMN IF NOT EXISTS simulation_date DATE")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_events_simulation_date ON events (sect_id, simulation_date)"
    )
    op.execute("ALTER TABLE world_events ADD COLUMN IF NOT EXISTS simulation_date DATE")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_world_events_simulation_date "
        "ON world_events (sect_id, simulation_date, stream_version)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Canonical event chronology is forward-only; restore via backup/PITR or a "
        "corrective migration."
    )

"""Add canonical simulation dates to rival daily events.

Revision ID: 2026_11_05_0052
Revises: 2026_11_05_0051
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0052"
down_revision: str | None = "2026_11_05_0051"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        "ALTER TABLE rival_sect_daily_events ADD COLUMN IF NOT EXISTS simulation_date DATE"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_rival_daily_events_chronology "
        "ON rival_sect_daily_events (player_sect_id, simulation_date, id)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Rival-event chronology is forward-only; restore via backup/PITR or a corrective migration."
    )
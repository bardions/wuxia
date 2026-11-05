"""Add canonical simulation dates to historical site evolution rows.

Revision ID: 2026_11_05_0049
Revises: 2026_11_05_0048
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0049"
down_revision: str | None = "2026_11_05_0048"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TABLE site_evolutions ADD COLUMN IF NOT EXISTS simulation_date DATE")
    op.execute(
        """
        UPDATE site_evolutions AS evolution
        SET simulation_date = source.simulation_date
        FROM world_events AS source
        WHERE source.event_id = evolution.source_event_id
          AND evolution.simulation_date IS NULL
          AND source.simulation_date IS NOT NULL
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_site_evolutions_simulation_date "
        "ON site_evolutions (simulation_date, site_id, event_id)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Site chronology is forward-only; restore via backup/PITR or a corrective migration."
    )
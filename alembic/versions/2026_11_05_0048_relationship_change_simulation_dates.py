"""Add canonical simulation dates to relationship changes.

Revision ID: 2026_11_05_0048
Revises: 2026_11_05_0047
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0048"
down_revision: str | None = "2026_11_05_0047"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        "ALTER TABLE relationship_changes ADD COLUMN IF NOT EXISTS simulation_date DATE"
    )
    op.execute(
        """
        UPDATE relationship_changes AS change
        SET simulation_date = event.simulation_date
        FROM events AS event
        WHERE event.id = change.relationship_event_id
          AND change.simulation_date IS NULL
          AND event.simulation_date IS NOT NULL
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_relationship_changes_simulation_date "
        "ON relationship_changes (sect_id, simulation_date, relationship_event_id)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Relationship chronology is forward-only; restore via backup/PITR or a corrective migration."
    )
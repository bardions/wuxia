"""Add canonical simulation dates to world-history projections.

Revision ID: 2026_11_05_0050
Revises: 2026_11_05_0049
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0050"
down_revision: str | None = "2026_11_05_0049"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        "ALTER TABLE world_history_evidence ADD COLUMN IF NOT EXISTS simulation_date DATE"
    )
    op.execute(
        "ALTER TABLE world_history_legacy ADD COLUMN IF NOT EXISTS simulation_date DATE"
    )
    op.execute(
        "ALTER TABLE future_generation_impacts ADD COLUMN IF NOT EXISTS simulation_date DATE"
    )
    op.execute(
        """
        UPDATE world_history_evidence AS evidence
        SET simulation_date = source.simulation_date
        FROM world_events AS source
        WHERE source.event_id = evidence.source_event_id
          AND evidence.simulation_date IS NULL
          AND source.simulation_date IS NOT NULL
        """
    )
    op.execute(
        """
        UPDATE world_history_evidence AS evidence
        SET simulation_date = source.simulation_date
        FROM events AS source
        WHERE source.id = evidence.source_event_id
          AND evidence.simulation_date IS NULL
          AND source.simulation_date IS NOT NULL
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_world_history_evidence_simulation_date "
        "ON world_history_evidence (sect_id, simulation_date, source_event_id)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "World-history chronology is forward-only; restore via backup/PITR or a corrective migration."
    )
"""Add canonical simulation dates to memory projections.

Revision ID: 2026_11_05_0051
Revises: 2026_11_05_0050
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0051"
down_revision: str | None = "2026_11_05_0050"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TABLE memories ADD COLUMN IF NOT EXISTS simulation_date DATE")
    op.execute(
        """
        UPDATE memories AS memory
        SET simulation_date = event.simulation_date
        FROM events AS event
        WHERE event.id = COALESCE(memory.source_event_id, memory.event_id)
          AND memory.simulation_date IS NULL
          AND event.simulation_date IS NOT NULL
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_memories_sect_simulation_date "
        "ON memories (simulation_date, agent_id)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Memory chronology is forward-only; restore via backup/PITR or a corrective migration."
    )
"""metrics_table_backfill

Revision ID: 2026_09_07_0014
Revises: 2026_09_07_0013
Create Date: 2026-09-07 01:20:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_07_0014"
down_revision: str | None = "2026_09_07_0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS activities (
            id UUID PRIMARY KEY,
            player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            activity_type activity_type NOT NULL,
            magnitude DOUBLE PRECISION NOT NULL,
            raw_qi DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            recorded_at TIMESTAMP NOT NULL
        );
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_activities_player_id ON activities (player_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_activities_sect_id ON activities (sect_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_activities_recorded_at ON activities (recorded_at);")

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS qi_allocations (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            qi_before DOUBLE PRECISION NOT NULL,
            qi_after DOUBLE PRECISION NOT NULL,
            reserve_qi DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            operations_qi DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            development_qi DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            agent_pool_qi DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            emergency_qi DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            note VARCHAR(255),
            allocated_at TIMESTAMP NOT NULL
        );
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_qi_allocations_sect_id ON qi_allocations (sect_id);")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_qi_allocations_allocated_at ON qi_allocations "
        "(allocated_at);"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

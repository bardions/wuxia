"""sect_evolution_state

Revision ID: 2026_09_04_0008
Revises: 2026_09_03_0007
Create Date: 2026-09-04 00:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_04_0008"
down_revision: str | None = "2026_09_03_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE sects
            ADD COLUMN IF NOT EXISTS evolution_mastery_states JSONB NOT NULL DEFAULT '{}'::jsonb,
            ADD COLUMN IF NOT EXISTS evolution_identity_summary JSONB NOT NULL DEFAULT '{}'::jsonb;
        """
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

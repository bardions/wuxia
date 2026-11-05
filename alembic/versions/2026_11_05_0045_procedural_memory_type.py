"""Add procedural agent memories.

Revision ID: 2026_11_05_0045
Revises: 2026_11_05_0044
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0045"
down_revision: str | None = "2026_11_05_0044"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TYPE memory_type ADD VALUE IF NOT EXISTS 'procedural'")


def downgrade() -> None:
    raise NotImplementedError(
        "Memory types are append-only; restore via backup/PITR or a corrective migration."
    )
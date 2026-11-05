"""Persist worker tick failures for operational alpha metrics.

Revision ID: 2026_10_23_0042
Revises: 2026_10_21_0041
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_23_0042"
down_revision: str | None = "2026_10_21_0041"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS worker_failure_ticks (
            id UUID PRIMARY KEY,
            worker_id VARCHAR(120) NOT NULL,
            occurred_at TIMESTAMPTZ NOT NULL,
            failure_count INTEGER NOT NULL CHECK (failure_count > 0)
        )
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_worker_failure_ticks_occurred_at
        ON worker_failure_ticks (occurred_at)
        """
    )


def downgrade() -> None:
    raise NotImplementedError("Worker failure metrics migrations are forward-only.")
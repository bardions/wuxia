"""Add canonical founding record review event types.

Revision ID: 2026_11_05_0044
Revises: 2026_11_03_0043
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_05_0044"
down_revision: str | None = "2026_11_03_0043"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    for event_type in (
        "record_review_requested",
        "record_review_completed",
        "record_review_blocked",
        "record_review_abandoned",
    ):
        op.execute(f"ALTER TYPE event_type ADD VALUE IF NOT EXISTS '{event_type}'")


def downgrade() -> None:
    raise NotImplementedError(
        "Event types are append-only; restore via backup/PITR or a corrective migration."
    )
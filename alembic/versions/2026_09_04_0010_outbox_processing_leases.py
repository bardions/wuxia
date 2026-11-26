"""outbox_processing_leases

Revision ID: 2026_09_04_0010
Revises: 2026_09_04_0009
Create Date: 2026-09-04 18:30:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_04_0010"
down_revision: str | None = "2026_09_04_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE event_outbox
            ADD COLUMN IF NOT EXISTS leased_by VARCHAR(120),
            ADD COLUMN IF NOT EXISTS lease_expires_at TIMESTAMPTZ,
            ADD COLUMN IF NOT EXISTS processing_started_at TIMESTAMPTZ;
        """
    )

    op.execute(
        """
        UPDATE event_outbox
        SET processing_started_at = COALESCE(processing_started_at, created_at)
        WHERE status = 'processing' AND processing_started_at IS NULL;
        """
    )

    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_event_outbox_lease_expires_at ON event_outbox "
        "(lease_expires_at);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_event_outbox_processing_started_at ON event_outbox "
        "(processing_started_at);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_event_outbox_processing_lease_scan ON event_outbox "
        "(status, lease_expires_at);"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

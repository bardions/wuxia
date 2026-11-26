"""player_notification_state

Revision ID: 2026_09_04_0009
Revises: 2026_09_04_0008
Create Date: 2026-09-04 00:30:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_04_0009"
down_revision: str | None = "2026_09_04_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS player_notifications (
            id UUID PRIMARY KEY,
            player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
            event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            acknowledged_at TIMESTAMPTZ,
            dismissed_at TIMESTAMPTZ,
            CONSTRAINT uq_player_notifications_player_event UNIQUE (player_id, event_id)
        );
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_player_notifications_player_id
            ON player_notifications (player_id);
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_player_notifications_event_id
            ON player_notifications (event_id);
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_player_notifications_unread
            ON player_notifications (player_id, dismissed_at, acknowledged_at);
        """
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

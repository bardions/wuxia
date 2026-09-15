"""normalize email identity

Revision ID: 2026_09_15_0017
Revises: 2026_09_15_0016
"""
from typing import Sequence, Union

from alembic import op


revision: str = "2026_09_15_0017"
down_revision: Union[str, None] = "2026_09_15_0016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("UPDATE users SET email = lower(trim(email))")
    op.execute("UPDATE players SET email = lower(trim(email))")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower ON users (lower(email))")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_players_email_lower ON players (lower(email))")
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS regional_landmark_influence (
            id UUID PRIMARY KEY,
            landmark_id UUID NOT NULL REFERENCES regional_landmarks(id) ON DELETE CASCADE,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            snapshot_id UUID NOT NULL REFERENCES seasonal_realm_snapshots(id) ON DELETE CASCADE,
            share_percentage DOUBLE PRECISION NOT NULL,
            status VARCHAR(32) NOT NULL,
            calculated_at TIMESTAMP WITH TIME ZONE NOT NULL
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_landmark_sect_snapshot "
        "ON regional_landmark_influence (landmark_id, sect_id, snapshot_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration. Restore via backup/PITR or a corrective forward migration.")

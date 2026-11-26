"""Ensure the rival sect table exists for databases already past revision 0019.

Revision ID: 2026_09_29_0025
Revises: 2026_09_29_0024
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_29_0025"
down_revision: str | None = "2026_09_29_0024"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS rival_sects (
            id UUID NOT NULL CONSTRAINT pk_rival_sects PRIMARY KEY,
            name VARCHAR(120) NOT NULL CONSTRAINT uq_rival_sects_name UNIQUE,
            tier sect_tier NOT NULL,
            doctrine TEXT NOT NULL,
            aggression DOUBLE PRECISION NOT NULL,
            cunning DOUBLE PRECISION NOT NULL,
            commerce DOUBLE PRECISION NOT NULL,
            martial_pressure DOUBLE PRECISION NOT NULL,
            qi_reserve DOUBLE PRECISION NOT NULL,
            preferred_locale VARCHAR(16) NOT NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
        )
        """
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

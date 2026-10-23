"""Constrain the supported Historical Site origin families.

Revision ID: 2026_10_21_0037
Revises: 2026_10_21_0036
"""
from typing import Sequence, Union

from alembic import op

revision: str = "2026_10_21_0037"
down_revision: Union[str, None] = "2026_10_21_0036"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, None] = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        "ALTER TABLE historical_sites DROP CONSTRAINT IF EXISTS ck_historical_sites_origin_family"
    )
    op.execute(
        "ALTER TABLE historical_sites ADD CONSTRAINT ck_historical_sites_origin_family "
        "CHECK (origin_family IN ('disaster', 'discovery', 'collapse', 'war', 'migration'))"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")
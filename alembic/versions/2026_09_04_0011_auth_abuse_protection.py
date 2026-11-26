"""auth_abuse_protection

Revision ID: 2026_09_04_0011
Revises: 2026_09_04_0010
Create Date: 2026-09-04 00:11:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_09_04_0011"
down_revision: str | None = "2026_09_04_0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("users", sa.Column("lockout_until", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "users", sa.Column("last_failed_login_at", sa.DateTime(timezone=True), nullable=True)
    )

    op.create_table(
        "auth_rate_limit_buckets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("scope", sa.String(length=32), nullable=False),
        sa.Column("bucket_key", sa.String(length=160), nullable=False),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("request_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("blocked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_request_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_rate_limit_buckets")),
        sa.UniqueConstraint("scope", "bucket_key", name="uq_auth_rate_limit_scope_key"),
    )
    op.create_index(
        "ix_auth_rate_limit_buckets_scope_updated",
        "auth_rate_limit_buckets",
        ["scope", "updated_at"],
        unique=False,
    )
    op.create_index(
        "ix_auth_rate_limit_buckets_blocked_until",
        "auth_rate_limit_buckets",
        ["blocked_until"],
        unique=False,
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

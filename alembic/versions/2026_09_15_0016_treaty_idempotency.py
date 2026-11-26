"""add treaty idempotency key

Revision ID: 2026_09_15_0016
Revises: 2026_09_15_0015
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_15_0016"
down_revision: str | None = "2026_09_15_0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TABLE treaties ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(160)")
    op.execute("UPDATE treaties SET idempotency_key = id::text WHERE idempotency_key IS NULL")
    op.execute("ALTER TABLE treaties ALTER COLUMN idempotency_key SET NOT NULL")
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_treaties_initiator_idempotency "
        "ON treaties (initiator_sect_id, idempotency_key)"
    )
    op.execute("UPDATE users SET email = lower(trim(email))")
    op.execute("UPDATE players SET email = lower(trim(email))")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower ON users (lower(email))")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_players_email_lower ON players (lower(email))")


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

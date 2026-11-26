"""Persist owner-validated expedition inputs without resolving outcomes.

Revision ID: 2026_10_13_0033
Revises: 2026_10_13_0032

Forward-only expand migration. Resolution remains pending until canonical resolver inputs exist.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_13_0033"
down_revision: str | None = "2026_10_13_0032"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS expedition_submissions (
            id UUID PRIMARY KEY,
            player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            site_id UUID NOT NULL REFERENCES historical_sites(id) ON DELETE RESTRICT,
            leader_agent_id UUID NOT NULL,
            member_agent_ids JSON NOT NULL,
            strategy VARCHAR(16) NOT NULL,
            idempotency_key VARCHAR(160) NOT NULL,
            request_hash VARCHAR(64) NOT NULL,
            status VARCHAR(24) NOT NULL DEFAULT 'submitted',
            resolution_status VARCHAR(24) NOT NULL DEFAULT 'pending',
            submitted_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_expedition_submissions_player_key UNIQUE (player_id, idempotency_key),
            CONSTRAINT ck_expedition_submissions_strategy CHECK (strategy IN ('split', 'grouped')),
            CONSTRAINT ck_expedition_submissions_status CHECK (status IN ('submitted', 'rejected')),
            CONSTRAINT ck_expedition_submissions_resolution CHECK (
                resolution_status IN ('pending', 'resolved')
            )
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_expedition_submissions_player_id ON "
        "expedition_submissions (player_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_expedition_submissions_sect_id ON "
        "expedition_submissions (sect_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_expedition_submissions_site_id ON "
        "expedition_submissions (site_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")

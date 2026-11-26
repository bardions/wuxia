"""Add historical_sites (expand only; nothing writes it until a producer and handler exist).

Revision ID: 2026_10_13_0032
Revises: 2026_10_09_0031

Idempotent: replays of the same (source_event_id, site_kind, source_subject_id) are rejected
by `uq_historical_sites_replay_key`. Private sites must name an owning sect.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_13_0032"
down_revision: str | None = "2026_10_09_0031"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS historical_sites (
            id UUID PRIMARY KEY,
            source_event_id UUID NOT NULL,
            site_kind VARCHAR(64) NOT NULL,
            source_subject_id UUID NOT NULL,
            region_id UUID NOT NULL,
            origin_sect_id UUID REFERENCES sects(id) ON DELETE SET NULL,
            visibility_scope VARCHAR(16) NOT NULL DEFAULT 'private',
            lifecycle_state VARCHAR(32) NOT NULL DEFAULT 'ruin',
            version INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_historical_sites_replay_key
                UNIQUE (source_event_id, site_kind, source_subject_id),
            CONSTRAINT ck_historical_sites_visibility
                CHECK (visibility_scope IN ('private', 'regional', 'world')),
            CONSTRAINT ck_historical_sites_private_has_owner
                CHECK (visibility_scope <> 'private' OR origin_sect_id IS NOT NULL)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_historical_sites_source_event_id ON "
        "historical_sites (source_event_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_historical_sites_region_id ON historical_sites (region_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_historical_sites_origin_sect_id ON historical_sites "
        "(origin_sect_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")

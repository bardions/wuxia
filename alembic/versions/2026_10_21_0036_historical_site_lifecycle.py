"""Add Historical Sites V1 origin family and lifecycle evolution ledger.

Revision ID: 2026_10_21_0036
Revises: 2026_10_20_0035
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_21_0036"
down_revision: str | None = "2026_10_20_0035"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("ALTER TYPE event_type ADD VALUE IF NOT EXISTS 'site_creation'")
    op.execute("ALTER TYPE event_type ADD VALUE IF NOT EXISTS 'site_evolution'")
    op.execute(
        "ALTER TABLE historical_sites ADD COLUMN IF NOT EXISTS "
        "origin_family VARCHAR(24) NOT NULL DEFAULT 'disaster'"
    )
    op.execute(
        "UPDATE historical_sites SET lifecycle_state = 'ruined' "
        "WHERE lifecycle_state IN ('ruin', 'resolved', 'exhausted')"
    )
    op.execute(
        "ALTER TABLE historical_sites DROP CONSTRAINT IF EXISTS ck_historical_sites_lifecycle_state"
    )
    op.execute(
        "ALTER TABLE historical_sites ADD CONSTRAINT ck_historical_sites_lifecycle_state "
        "CHECK (lifecycle_state IN ('active', 'declining', 'ruined', 'lost', 'recovered'))"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS site_evolutions (
            id UUID PRIMARY KEY,
            site_id UUID NOT NULL REFERENCES historical_sites(id) ON DELETE CASCADE,
            source_event_id UUID NOT NULL,
            event_id UUID NOT NULL UNIQUE,
            from_state VARCHAR(16) NULL,
            to_state VARCHAR(16) NOT NULL,
            source_family VARCHAR(24) NOT NULL,
            reason TEXT NOT NULL,
            site_version INTEGER NOT NULL,
            occurred_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_site_evolution_replay UNIQUE (site_id, source_event_id, to_state),
            CONSTRAINT ck_site_evolution_from_state CHECK (
                from_state IS NULL OR from_state IN (
                    'active', 'declining', 'ruined', 'lost', 'recovered'
                )
            ),
            CONSTRAINT ck_site_evolution_to_state CHECK (
                to_state IN ('active', 'declining', 'ruined', 'lost', 'recovered')
            ),
            CONSTRAINT ck_site_evolution_family CHECK (
                source_family IN ('disaster', 'discovery', 'collapse', 'war', 'migration')
            )
        )
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_site_evolutions_site_id ON site_evolutions (site_id)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_site_evolutions_source_event_id ON site_evolutions "
        "(source_event_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_site_evolutions_event_id ON site_evolutions (event_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")

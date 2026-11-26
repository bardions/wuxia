"""realm archive and diplomacy persistence

Revision ID: 2026_09_15_0015
Revises: 2026_09_07_0014
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_15_0015"
down_revision: str | None = "2026_09_07_0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS treaties (
            id UUID PRIMARY KEY,
            kind VARCHAR(64) NOT NULL,
            idempotency_key VARCHAR(160) NOT NULL,
            initiator_sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            target_sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            status VARCHAR(32) NOT NULL,
            proposed_at TIMESTAMP WITH TIME ZONE NOT NULL,
            signed_at TIMESTAMP WITH TIME ZONE,
            expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
            duration_days INTEGER NOT NULL,
            shared_mastery VARCHAR(64),
            trade_yield_bonus DOUBLE PRECISION NOT NULL DEFAULT 0.0,
            breach_penalty_score INTEGER NOT NULL DEFAULT 50,
            breached_by_sect_id UUID,
            breached_at TIMESTAMP WITH TIME ZONE,
            fulfilled_at TIMESTAMP WITH TIME ZONE,
            notes TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMP WITH TIME ZONE NOT NULL
        );
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_treaties_initiator_sect_id ON treaties (initiator_sect_id)"
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_treaties_target_sect_id ON treaties (target_sect_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_treaties_status ON treaties (status)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_treaties_expires_at ON treaties (expires_at)")
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_treaties_initiator_idempotency "
        "ON treaties (initiator_sect_id, idempotency_key)"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS regional_landmarks (
            id UUID PRIMARY KEY,
            name VARCHAR(160) NOT NULL UNIQUE,
            region_name VARCHAR(160) NOT NULL,
            dominant_affinity VARCHAR(64) NOT NULL,
            base_prestige_gravity DOUBLE PRECISION NOT NULL DEFAULT 100.0,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL
        );
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_regional_landmarks_region_name ON "
        "regional_landmarks (region_name)"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS seasonal_realm_snapshots (
            id UUID PRIMARY KEY,
            simulation_day INTEGER NOT NULL UNIQUE,
            year INTEGER NOT NULL,
            season VARCHAR(16) NOT NULL,
            sect_records JSONB NOT NULL DEFAULT '[]'::jsonb,
            landmark_influence_maps JSONB NOT NULL DEFAULT '[]'::jsonb,
            major_milestone_headlines JSONB NOT NULL DEFAULT '[]'::jsonb,
            realm_chronicle TEXT NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL
        );
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_seasonal_realm_snapshots_created_at ON "
        "seasonal_realm_snapshots (created_at)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

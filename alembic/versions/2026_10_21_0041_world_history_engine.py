"""Persist canonical world-history reduction and generation impacts.

Revision ID: 2026_10_21_0041
Revises: 2026_10_21_0040
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_21_0041"
down_revision: str | None = "2026_10_21_0040"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS world_history_evidence (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            evidence_id UUID NOT NULL,
            source_event_id UUID NOT NULL,
            entity_id UUID NOT NULL,
            generation_id UUID NOT NULL,
            evidence_kind VARCHAR(32) NOT NULL,
            polarity VARCHAR(16) NOT NULL,
            weight INTEGER NOT NULL,
            created_event_id UUID NOT NULL UNIQUE,
            occurred_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_world_history_evidence_source_id UNIQUE (source_event_id, evidence_id),
            CONSTRAINT ck_world_history_evidence_kind CHECK (
                evidence_kind IN (
                    'site', 'scar', 'fragment', 'legend', 'rediscovery',
                    'tradition', 'counter_evidence'
                )
            ),
            CONSTRAINT ck_world_history_evidence_polarity
                CHECK (polarity IN ('supports', 'contradicts')),
            CONSTRAINT ck_world_history_polarity_kind CHECK (
                (evidence_kind = 'counter_evidence' AND polarity = 'contradicts') OR
                (evidence_kind <> 'counter_evidence' AND polarity = 'supports')
            ),
            CONSTRAINT ck_world_history_evidence_weight CHECK (weight BETWEEN 1 AND 3)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS world_history_legacy (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            generation_id UUID NOT NULL,
            source_generation_ids JSON NOT NULL,
            history_digest VARCHAR(64) NOT NULL,
            projection_event_id UUID NOT NULL UNIQUE,
            projection JSON NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_world_history_legacy_generation UNIQUE (sect_id, generation_id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS future_generation_impacts (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            generation_id UUID NOT NULL,
            legacy_projection_id UUID NOT NULL
                REFERENCES world_history_legacy(id) ON DELETE CASCADE,
            impact_event_id UUID NOT NULL UNIQUE,
            history_digest VARCHAR(64) NOT NULL,
            available_options JSON NOT NULL,
            vulnerabilities JSON NOT NULL,
            source_event_ids JSON NOT NULL,
            ruleset_version INTEGER NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_future_generation_impact UNIQUE (sect_id, generation_id)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_world_history_evidence_sect_generation "
        "ON world_history_evidence (sect_id, generation_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_world_history_evidence_source_event "
        "ON world_history_evidence (source_event_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_world_history_legacy_sect ON world_history_legacy (sect_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_future_generation_impact_sect "
        "ON future_generation_impacts (sect_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")

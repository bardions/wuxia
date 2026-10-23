"""Persist history-derived legendary discovery evaluations.

Revision ID: 2026_10_21_0040
Revises: 2026_10_21_0039
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_21_0040"
down_revision: str | None = "2026_10_21_0039"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS legendary_discoveries (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            concept VARCHAR(24) NOT NULL,
            status VARCHAR(16) NOT NULL,
            evaluation_event_id UUID NOT NULL,
            generation_ids JSON NOT NULL,
            advantage_key VARCHAR(96) NULL,
            vulnerability_key VARCHAR(96) NULL,
            updated_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_legendary_discovery_sect_concept UNIQUE (sect_id, concept),
            CONSTRAINT ck_legendary_discovery_concept CHECK (
                concept IN (
                    'creation', 'paradox', 'fate', 'infinity',
                    'origin', 'oblivion', 'rebirth'
                )
            ),
            CONSTRAINT ck_legendary_discovery_status CHECK (
                status IN ('insufficient', 'emergent', 'contested')
            )
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS legendary_discovery_evidence (
            id UUID PRIMARY KEY,
            legendary_discovery_id UUID NOT NULL
                REFERENCES legendary_discoveries(id) ON DELETE CASCADE,
            source_event_id UUID NOT NULL,
            generation_id UUID NOT NULL,
            evidence_kind VARCHAR(32) NOT NULL,
            polarity VARCHAR(16) NOT NULL,
            weight INTEGER NOT NULL,
            CONSTRAINT uq_legendary_discovery_evidence UNIQUE (
                legendary_discovery_id, source_event_id, generation_id, evidence_kind, polarity
            ),
            CONSTRAINT ck_legendary_evidence_kind CHECK (
                evidence_kind IN (
                    'tradition', 'discovery', 'historical_scar', 'counter_evidence'
                )
            ),
            CONSTRAINT ck_legendary_evidence_polarity
                CHECK (polarity IN ('supports', 'contradicts')),
            CONSTRAINT ck_legendary_evidence_polarity_kind CHECK (
                (evidence_kind = 'counter_evidence' AND polarity = 'contradicts') OR
                (evidence_kind <> 'counter_evidence' AND polarity = 'supports')
            ),
            CONSTRAINT ck_legendary_evidence_weight CHECK (weight BETWEEN 1 AND 2)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS legendary_discovery_evaluations (
            event_id UUID PRIMARY KEY,
            legendary_discovery_id UUID NOT NULL
                REFERENCES legendary_discoveries(id) ON DELETE CASCADE,
            evidence_digest VARCHAR(64) NOT NULL,
            status VARCHAR(16) NOT NULL,
            support_score INTEGER NOT NULL,
            counter_score INTEGER NOT NULL,
            evidence_event_ids JSON NOT NULL,
            generation_ids JSON NOT NULL,
            tradeoff JSON NULL,
            ruleset_version INTEGER NOT NULL,
            occurred_at TIMESTAMPTZ NOT NULL
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_legendary_discoveries_sect_id "
        "ON legendary_discoveries (sect_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_legendary_evidence_discovery_id "
        "ON legendary_discovery_evidence (legendary_discovery_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_legendary_evidence_source_event_id "
        "ON legendary_discovery_evidence (source_event_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_legendary_evaluations_discovery_id "
        "ON legendary_discovery_evaluations (legendary_discovery_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")

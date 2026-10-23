"""Persist deterministic contested-discovery candidates and outcomes.

Revision ID: 2026_10_21_0039
Revises: 2026_10_21_0038
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_21_0039"
down_revision: str | None = "2026_10_21_0038"
branch_labels: str | Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS discovery_contests (
            id UUID PRIMARY KEY,
            discovery_id UUID NOT NULL REFERENCES lost_discoveries(id) ON DELETE CASCADE,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            status VARCHAR(16) NOT NULL DEFAULT 'open',
            outcome VARCHAR(32) NULL,
            version INTEGER NOT NULL DEFAULT 0,
            last_event_id UUID NULL,
            created_at TIMESTAMPTZ NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_discovery_contest_discovery UNIQUE (discovery_id),
            CONSTRAINT ck_discovery_contest_status CHECK (status IN ('open', 'resolved')),
            CONSTRAINT ck_discovery_contest_outcome CHECK (
                outcome IS NULL OR outcome IN (
                    'consensus', 'permanent_dispute', 'schism', 'synthesis'
                )
            ),
            CONSTRAINT ck_discovery_contest_version CHECK (version >= 0)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS interpretation_candidates (
            id UUID PRIMARY KEY,
            contest_id UUID NOT NULL REFERENCES discovery_contests(id) ON DELETE CASCADE,
            candidate_key VARCHAR(80) NOT NULL,
            synthesized_from JSON NOT NULL DEFAULT '[]'::json,
            created_event_id UUID NOT NULL UNIQUE,
            created_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_interpretation_candidate_key UNIQUE (contest_id, candidate_key),
            CONSTRAINT ck_interpretation_candidate_key
                CHECK (length(candidate_key) BETWEEN 1 AND 80)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS interpretation_evidence (
            id UUID PRIMARY KEY,
            candidate_id UUID NOT NULL REFERENCES interpretation_candidates(id) ON DELETE CASCADE,
            source_event_id UUID NOT NULL,
            evidence_kind VARCHAR(32) NOT NULL,
            polarity VARCHAR(16) NOT NULL,
            weight INTEGER NOT NULL,
            CONSTRAINT uq_interpretation_evidence_citation
                UNIQUE (candidate_id, source_event_id, evidence_kind, polarity),
            CONSTRAINT ck_interpretation_evidence_kind CHECK (
                evidence_kind IN (
                    'primary_record', 'verified_fragment',
                    'independent_record', 'witness_testimony'
                )
            ),
            CONSTRAINT ck_interpretation_evidence_polarity
                CHECK (polarity IN ('supports', 'contradicts')),
            CONSTRAINT ck_interpretation_evidence_weight CHECK (weight BETWEEN 1 AND 3)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS discovery_contest_resolutions (
            event_id UUID PRIMARY KEY,
            contest_id UUID NOT NULL REFERENCES discovery_contests(id) ON DELETE CASCADE,
            source_event_id UUID NOT NULL,
            outcome VARCHAR(32) NOT NULL,
            candidate_keys JSON NOT NULL,
            component_candidate_keys JSON NOT NULL DEFAULT '[]'::json,
            evidence_event_ids JSON NOT NULL,
            scores JSON NOT NULL,
            ruleset_version INTEGER NOT NULL,
            occurred_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT ck_discovery_contest_resolution_outcome CHECK (
                outcome IN ('consensus', 'permanent_dispute', 'schism', 'synthesis')
            )
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_discovery_contests_sect_id ON discovery_contests (sect_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_interpretation_candidates_contest_id "
        "ON interpretation_candidates (contest_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_interpretation_evidence_candidate_id "
        "ON interpretation_evidence (candidate_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_interpretation_evidence_source_event_id "
        "ON interpretation_evidence (source_event_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_discovery_contest_resolutions_contest_id "
        "ON discovery_contest_resolutions (contest_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_discovery_contest_resolutions_source_event_id "
        "ON discovery_contest_resolutions (source_event_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")

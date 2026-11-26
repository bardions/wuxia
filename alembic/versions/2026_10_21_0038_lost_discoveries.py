"""Persist the evidence-backed lost discovery lifecycle.

Revision ID: 2026_10_21_0038
Revises: 2026_10_21_0037
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_21_0038"
down_revision: str | None = "2026_10_21_0037"
branch_labels: str | Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


_states = (
    "'unknown', 'hypothesis', 'discovery', 'tradition', 'legacy', 'lost', 'fragmented', "
    "'rediscovered'"
)


def upgrade() -> None:
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS lost_discoveries (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            discovery_key VARCHAR(160) NOT NULL,
            discovery_kind VARCHAR(64) NOT NULL,
            source_event_id UUID NOT NULL,
            lifecycle_state VARCHAR(16) NOT NULL DEFAULT 'unknown',
            version INTEGER NOT NULL DEFAULT 0,
            last_transition_event_id UUID NULL,
            created_at TIMESTAMPTZ NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_lost_discovery_sect_key UNIQUE (sect_id, discovery_key),
            CONSTRAINT ck_lost_discovery_state CHECK (lifecycle_state IN ({_states})),
            CONSTRAINT ck_lost_discovery_version CHECK (version >= 0)
        )
        """
    )
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS discovery_transitions (
            id UUID PRIMARY KEY,
            discovery_id UUID NOT NULL REFERENCES lost_discoveries(id) ON DELETE CASCADE,
            source_event_id UUID NOT NULL,
            from_state VARCHAR(16) NOT NULL,
            to_state VARCHAR(16) NOT NULL,
            version INTEGER NOT NULL,
            occurred_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_discovery_transition_replay UNIQUE (
                discovery_id, source_event_id, to_state
            ),
            CONSTRAINT ck_discovery_transition_from_state CHECK (from_state IN ({_states})),
            CONSTRAINT ck_discovery_transition_to_state CHECK (to_state IN ({_states})),
            CONSTRAINT ck_discovery_transition_version CHECK (version > 0)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS discovery_fragments (
            id UUID PRIMARY KEY,
            discovery_id UUID NOT NULL REFERENCES lost_discoveries(id) ON DELETE CASCADE,
            source_event_id UUID NOT NULL,
            fragment_key VARCHAR(160) NOT NULL,
            fragment_kind VARCHAR(64) NOT NULL,
            content_digest VARCHAR(64) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_discovery_fragment_replay UNIQUE (
                discovery_id, source_event_id, fragment_key
            ),
            CONSTRAINT ck_discovery_fragment_key CHECK (length(fragment_key) BETWEEN 1 AND 160),
            CONSTRAINT ck_discovery_fragment_digest CHECK (content_digest ~ '^[0-9a-f]{64}$')
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS discovery_recovery_evidence (
            id UUID PRIMARY KEY,
            discovery_id UUID NOT NULL REFERENCES lost_discoveries(id) ON DELETE CASCADE,
            source_event_id UUID NOT NULL,
            fragment_id UUID NOT NULL REFERENCES discovery_fragments(id) ON DELETE RESTRICT,
            evidence_kind VARCHAR(32) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL,
            CONSTRAINT uq_discovery_recovery_evidence_replay
                UNIQUE (discovery_id, source_event_id, fragment_id, evidence_kind),
            CONSTRAINT ck_discovery_recovery_evidence_kind CHECK (
                evidence_kind IN ('verified_fragment', 'independent_record', 'witness_testimony')
            )
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_lost_discoveries_sect_id ON lost_discoveries (sect_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_lost_discoveries_source_event_id ON "
        "lost_discoveries (source_event_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_discovery_transitions_discovery_id ON "
        "discovery_transitions (discovery_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_discovery_fragments_discovery_id ON "
        "discovery_fragments (discovery_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_discovery_recovery_evidence_discovery_id ON "
        "discovery_recovery_evidence (discovery_id)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration.")

"""Persist deterministic Story Thread projections.

Revision ID: 2026_11_03_0043
Revises: 2026_10_23_0042
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_03_0043"
down_revision: str | None = "2026_10_23_0042"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS story_issue_threads (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            status VARCHAR(16) NOT NULL CHECK (
                status IN ('open', 'active', 'escalating', 'dormant', 'resolved', 'superseded')
            ),
            root_event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            latest_event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            unresolved_question TEXT NULL,
            unresolved_consequence_event_id UUID NULL REFERENCES events(id) ON DELETE SET NULL,
            opened_simulation_date DATE NOT NULL,
            last_advanced_simulation_date DATE NOT NULL,
            superseded_by_thread_id UUID NULL REFERENCES story_issue_threads(id) ON DELETE SET NULL,
            human_stakes INTEGER NOT NULL DEFAULT 0,
            consequence_visibility INTEGER NOT NULL DEFAULT 0,
            relationship_impact INTEGER NOT NULL DEFAULT 0,
            continuity INTEGER NOT NULL DEFAULT 0,
            novelty INTEGER NOT NULL DEFAULT 0,
            updated_at TIMESTAMPTZ NOT NULL
        )
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_story_issue_threads_select
        ON story_issue_threads (
            sect_id,
            human_stakes DESC,
            consequence_visibility DESC,
            relationship_impact DESC,
            continuity DESC,
            novelty DESC,
            last_advanced_simulation_date DESC,
            root_event_id
        )
        WHERE status IN ('open', 'active', 'escalating')
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS story_issue_thread_events (
            thread_id UUID NOT NULL REFERENCES story_issue_threads(id) ON DELETE CASCADE,
            event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            transition VARCHAR(16) NOT NULL CHECK (
                transition IN ('open', 'advance', 'escalate', 'resolve', 'supersede')
            ),
            simulation_date DATE NOT NULL,
            occurred_at TIMESTAMPTZ NOT NULL,
            PRIMARY KEY (thread_id, event_id)
        )
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_story_issue_thread_events_event
        ON story_issue_thread_events (event_id, thread_id)
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS story_issue_participants (
            thread_id UUID NOT NULL REFERENCES story_issue_threads(id) ON DELETE CASCADE,
            agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            last_event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            last_occurred_at TIMESTAMPTZ NOT NULL,
            priority INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (thread_id, agent_id)
        )
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_story_issue_participants_recent
        ON story_issue_participants (thread_id, last_occurred_at DESC, agent_id)
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_story_issue_participants_agent_thread
        ON story_issue_participants (agent_id, thread_id)
        """
    )


def downgrade() -> None:
    raise NotImplementedError("Story Issue projection migrations are forward-only.")
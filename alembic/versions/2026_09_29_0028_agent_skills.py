"""Create the agent skill junction table.

Revision ID: 2026_09_29_0028
Revises: 2026_09_29_0027
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_29_0028"
down_revision: str | None = "2026_09_29_0027"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS agent_skills (
            id UUID NOT NULL CONSTRAINT pk_agent_skills PRIMARY KEY,
            agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
            level INTEGER NOT NULL,
            xp INTEGER NOT NULL,
            acquired_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
        )
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_agent_skills_agent_id ON agent_skills (agent_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_agent_skills_skill_id ON agent_skills (skill_id)")


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

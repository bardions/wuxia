"""Create agent skill mutation state.

Revision ID: 2026_09_29_0029
Revises: 2026_09_29_0028
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_29_0029"
down_revision: str | None = "2026_09_29_0028"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS skill_modifiers (
            id UUID NOT NULL CONSTRAINT pk_skill_modifiers PRIMARY KEY,
            skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
            stat VARCHAR(80) NOT NULL,
            additive DOUBLE PRECISION NOT NULL,
            multiplicative DOUBLE PRECISION NOT NULL
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_skill_modifiers_skill_id ON skill_modifiers (skill_id)"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS skill_mutations (
            id UUID NOT NULL CONSTRAINT pk_skill_mutations PRIMARY KEY,
            skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
            name VARCHAR(120) NOT NULL,
            summary TEXT NOT NULL,
            unlock_level INTEGER NOT NULL,
            trigger mutation_trigger NOT NULL,
            modifiers JSONB NOT NULL
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_skill_mutations_skill_id ON skill_mutations (skill_id)"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS agent_skill_mutations (
            id UUID NOT NULL CONSTRAINT pk_agent_skill_mutations PRIMARY KEY,
            agent_skill_id UUID NOT NULL REFERENCES agent_skills(id) ON DELETE CASCADE,
            mutation_id UUID NOT NULL REFERENCES skill_mutations(id) ON DELETE CASCADE,
            unlocked BOOLEAN NOT NULL,
            active BOOLEAN NOT NULL,
            unlocked_at TIMESTAMP WITHOUT TIME ZONE
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_agent_skill_mutations_agent_skill_id ON "
        "agent_skill_mutations (agent_skill_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_agent_skill_mutations_mutation_id ON "
        "agent_skill_mutations (mutation_id)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

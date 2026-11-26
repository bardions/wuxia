"""Add bounded player mutation replay metrics.

Revision ID: 2026_09_29_0030
Revises: 2026_09_29_0029
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_29_0030"
down_revision: str | None = "2026_09_29_0029"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS player_mutation_replay_metrics (
            id UUID NOT NULL CONSTRAINT pk_player_mutation_replay_metrics PRIMARY KEY,
            operation VARCHAR(80) NOT NULL,
            outcome VARCHAR(32) NOT NULL,
            latency_ms INTEGER NOT NULL,
            occurred_at TIMESTAMP WITH TIME ZONE NOT NULL
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_player_mutation_replay_metrics_operation ON "
        "player_mutation_replay_metrics (operation)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_player_mutation_replay_metrics_outcome ON "
        "player_mutation_replay_metrics (outcome)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_player_mutation_replay_metrics_occurred_at ON "
        "player_mutation_replay_metrics (occurred_at)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

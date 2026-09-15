"""persist npc sect decisions

Revision ID: 2026_09_15_0019
Revises: 2026_09_15_0018
"""
from typing import Sequence, Union

from alembic import op


revision: str = "2026_09_15_0019"
down_revision: Union[str, None] = "2026_09_15_0018"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS npc_sect_decisions (
            id UUID PRIMARY KEY,
            npc_sect_id UUID NOT NULL REFERENCES rival_sects(id) ON DELETE CASCADE,
            target_sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            simulation_day INTEGER NOT NULL,
            decision_kind VARCHAR(32) NOT NULL,
            pressure_score DOUBLE PRECISION NOT NULL,
            signals JSONB NOT NULL DEFAULT '{}'::jsonb,
            canonical_event_id UUID REFERENCES events(id) ON DELETE SET NULL,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL
        )
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_npc_sect_decisions_npc_sect_id ON npc_sect_decisions (npc_sect_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_npc_sect_decisions_target_sect_id ON npc_sect_decisions (target_sect_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_npc_sect_decisions_simulation_day ON npc_sect_decisions (simulation_day)")
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_npc_decision_sect_day "
        "ON npc_sect_decisions (npc_sect_id, target_sect_id, simulation_day)"
    )


def downgrade() -> None:
    raise NotImplementedError("Forward-only migration. Restore via backup/PITR or a corrective forward migration.")

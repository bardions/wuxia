"""Create runtime tables missing from the migration history.

Revision ID: 2026_09_29_0026
Revises: 2026_09_29_0025
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_29_0026"
down_revision: str | None = "2026_09_29_0025"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS event_participants (
            event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
            role event_participant_role NOT NULL,
            CONSTRAINT pk_event_participants PRIMARY KEY (event_id, agent_id)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_event_participants_agent_id ON event_participants (agent_id)"
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS skills (
            id UUID NOT NULL CONSTRAINT pk_skills PRIMARY KEY,
            name VARCHAR(120) NOT NULL CONSTRAINT uq_skills_name UNIQUE,
            category skill_category NOT NULL,
            description TEXT,
            max_level INTEGER NOT NULL
        )
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS buildings (
            id UUID NOT NULL CONSTRAINT pk_buildings PRIMARY KEY,
            sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            name VARCHAR(120) NOT NULL,
            building_type building_type NOT NULL,
            level INTEGER NOT NULL,
            qi_cost_to_upgrade DOUBLE PRECISION NOT NULL,
            is_active BOOLEAN NOT NULL,
            built_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
        )
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_buildings_sect_id ON buildings (sect_id)")

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS inter_sect_relations (
            id UUID NOT NULL CONSTRAINT pk_inter_sect_relations PRIMARY KEY,
            player_sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
            rival_sect_id UUID NOT NULL REFERENCES rival_sects(id) ON DELETE CASCADE,
            disposition rival_sect_disposition NOT NULL,
            relation_score INTEGER NOT NULL,
            trust_score INTEGER NOT NULL,
            trade_openness DOUBLE PRECISION NOT NULL,
            espionage_pressure DOUBLE PRECISION NOT NULL,
            competition_focus DOUBLE PRECISION NOT NULL,
            last_contact_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
            updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_inter_sect_relations_player_sect_id ON "
        "inter_sect_relations (player_sect_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_inter_sect_relations_rival_sect_id ON "
        "inter_sect_relations (rival_sect_id)"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

"""Physical training results and event-attributed Strength.

Revision ID: 2026_12_29_0063
Revises: 2026_12_29_0062
"""

from alembic import op

revision = "2026_12_29_0063"
down_revision = "2026_12_29_0062"
branch_labels = None
depends_on = None
FORWARD_ONLY = True


def upgrade() -> None:
    op.execute("""
    DO $$ BEGIN
    ALTER TABLE agent_attribute_states
      DROP CONSTRAINT IF EXISTS ck_agent_attribute_states_supported_key;
    ALTER TABLE agent_attribute_states ADD CONSTRAINT ck_agent_attribute_states_supported_key
      CHECK (attribute_key IN
        ('wisdom','discovery','exploration','perception','survival','strength'));
    ALTER TABLE agent_attribute_growth_records
      DROP CONSTRAINT IF EXISTS ck_agent_attribute_growth_records_supported_key;
    ALTER TABLE agent_attribute_growth_records
      ADD CONSTRAINT ck_agent_attribute_growth_records_supported_key
      CHECK (attribute_key IN
        ('wisdom','discovery','exploration','perception','survival','strength'));
    ALTER TABLE agent_attribute_growth_records
      DROP CONSTRAINT IF EXISTS ck_agent_attribute_growth_source_identity;
    ALTER TABLE agent_attribute_growth_records
      ADD CONSTRAINT ck_agent_attribute_growth_source_identity CHECK (
        (attribute_key = 'wisdom' AND source_action_id IS NOT NULL) OR
        (attribute_key IN ('discovery','exploration','perception','survival','strength')
          AND source_action_id IS NULL));
    CREATE TABLE IF NOT EXISTS physical_challenge_runs (
      id uuid CONSTRAINT pk_physical_challenge_runs PRIMARY KEY,
      player_id uuid NOT NULL CONSTRAINT fk_physical_challenge_runs_player_id_players
        REFERENCES players(id) ON DELETE RESTRICT,
      sect_id uuid NOT NULL CONSTRAINT fk_physical_challenge_runs_sect_id_sects
        REFERENCES sects(id) ON DELETE RESTRICT,
      performer_agent_id uuid NOT NULL
        CONSTRAINT fk_physical_challenge_runs_performer_agent_id_agents
        REFERENCES agents(id) ON DELETE RESTRICT,
      event_id uuid NOT NULL CONSTRAINT fk_physical_challenge_runs_event_id_events
        REFERENCES events(id) ON DELETE RESTRICT,
      idempotency_key varchar(160) NOT NULL,
      request_hash varchar(64) NOT NULL,
      input_snapshot jsonb NOT NULL,
      result jsonb NOT NULL,
      completed_at timestamptz NOT NULL,
      CONSTRAINT uq_physical_challenge_player_key UNIQUE(player_id,idempotency_key),
      CONSTRAINT uq_physical_challenge_runs_event_id UNIQUE(event_id)
    );
    CREATE INDEX IF NOT EXISTS ix_physical_challenge_runs_sect_id
      ON physical_challenge_runs(sect_id);
    END $$;
    """)


def downgrade() -> None:
    raise NotImplementedError("Physical challenges are forward-only.")

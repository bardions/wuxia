"""Immutable SafeRetreat exposures and one-response/first-success receipts.

Revision ID: 2026_12_29_0062
Revises: 2026_12_29_0061
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_12_29_0062"
down_revision: str | None = "2026_12_29_0061"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("""
    DO $$
    DECLARE constraint_row record; expected_name text;
    BEGIN
    ALTER TABLE expedition_submissions ADD COLUMN IF NOT EXISTS survival_snapshot jsonb;
    ALTER TABLE expedition_submissions ALTER COLUMN traversal_status TYPE varchar(24);
    ALTER TABLE expedition_submissions
      DROP CONSTRAINT IF EXISTS ck_expedition_submissions_survival_snapshot;
    ALTER TABLE expedition_submissions ADD CONSTRAINT ck_expedition_submissions_survival_snapshot
      CHECK (survival_snapshot IS NULL OR (route_id IS NOT NULL
        AND jsonb_typeof(survival_snapshot) = 'object'
        AND survival_snapshot ?& ARRAY['roster','participants']
        AND survival_snapshot @> '{"enabled": true,"ruleset_version":"survival_safe_retreat_v1",
          "preparation": 0,"preparation_provenance":"missing_producer"}'::jsonb
        AND jsonb_typeof(survival_snapshot->'roster') = 'array'
        AND jsonb_typeof(survival_snapshot->'participants') = 'array'));
    ALTER TABLE expedition_submissions
      DROP CONSTRAINT IF EXISTS ck_expedition_submissions_traversal_status;
    ALTER TABLE expedition_submissions ADD CONSTRAINT ck_expedition_submissions_traversal_status
      CHECK (traversal_status IS NULL OR traversal_status IN
        ('pending','completed','failed','blocked','awaiting_response','withdrawn'));
    ALTER TABLE agent_attribute_states
      DROP CONSTRAINT IF EXISTS ck_agent_attribute_states_supported_key;
    ALTER TABLE agent_attribute_states ADD CONSTRAINT ck_agent_attribute_states_supported_key
      CHECK (attribute_key IN ('wisdom','discovery','exploration','perception','survival'));
    ALTER TABLE agent_attribute_growth_records
      DROP CONSTRAINT IF EXISTS ck_agent_attribute_growth_records_supported_key;
    ALTER TABLE agent_attribute_growth_records
      ADD CONSTRAINT ck_agent_attribute_growth_records_supported_key
      CHECK (attribute_key IN ('wisdom','discovery','exploration','perception','survival'));
    ALTER TABLE agent_attribute_growth_records
      DROP CONSTRAINT IF EXISTS ck_agent_attribute_growth_source_identity;
    ALTER TABLE agent_attribute_growth_records
      ADD CONSTRAINT ck_agent_attribute_growth_source_identity CHECK (
        (attribute_key = 'wisdom' AND source_action_id IS NOT NULL) OR
        (attribute_key IN ('discovery','exploration','perception','survival')
          AND source_action_id IS NULL));
    CREATE TABLE IF NOT EXISTS survival_exposures (
      id uuid PRIMARY KEY,
      submission_id uuid NOT NULL REFERENCES expedition_submissions(id) ON DELETE RESTRICT,
      sect_id uuid NOT NULL REFERENCES sects(id) ON DELETE RESTRICT,
      hazard_source_event_id uuid NOT NULL REFERENCES world_events(event_id) ON DELETE RESTRICT,
      retreat_difficulty smallint NOT NULL,
      input_snapshot jsonb NOT NULL,
      state varchar(16) NOT NULL,
      exposed_at timestamptz NOT NULL,
      CONSTRAINT uq_survival_exposure_source UNIQUE (submission_id,hazard_source_event_id),
      CONSTRAINT ck_survival_exposure_state CHECK (state IN ('active','withdrawn')),
      CONSTRAINT ck_survival_exposure_difficulty CHECK (retreat_difficulty BETWEEN 0 AND 100),
      CONSTRAINT ck_survival_exposure_inputs CHECK (
        jsonb_typeof(input_snapshot) = 'object' AND
        input_snapshot @> '{"preparation": 0,"preparation_provenance":"missing_producer"}'::jsonb
        AND input_snapshot ?& ARRAY['roster','participants','hazard_fact','ruleset_version']
        AND jsonb_typeof(input_snapshot->'roster') = 'array'
        AND jsonb_typeof(input_snapshot->'participants') = 'array')
    );
    CREATE TABLE IF NOT EXISTS survival_responses (
      exposure_id uuid PRIMARY KEY REFERENCES survival_exposures(id) ON DELETE RESTRICT,
      player_id uuid NOT NULL REFERENCES players(id) ON DELETE RESTRICT,
      responder_agent_id uuid NOT NULL REFERENCES agents(id) ON DELETE RESTRICT,
      event_id uuid NOT NULL UNIQUE REFERENCES events(id) ON DELETE RESTRICT,
      idempotency_key varchar(160) NOT NULL,
      request_hash varchar(64) NOT NULL,
      outcome varchar(16) NOT NULL,
      result jsonb NOT NULL,
      responded_at timestamptz NOT NULL,
      CONSTRAINT uq_survival_response_player_key UNIQUE (player_id,idempotency_key),
      CONSTRAINT ck_survival_response_outcome CHECK (outcome IN ('success','failure'))
    );
    CREATE TABLE IF NOT EXISTS survival_success_receipts (
      responder_agent_id uuid NOT NULL REFERENCES agents(id) ON DELETE RESTRICT,
      hazard_source_event_id uuid NOT NULL REFERENCES world_events(event_id) ON DELETE RESTRICT,
      response_event_id uuid NOT NULL REFERENCES events(id) ON DELETE RESTRICT,
      PRIMARY KEY (responder_agent_id,hazard_source_event_id)
    );
    ALTER TABLE survival_responses DROP CONSTRAINT IF EXISTS ck_survival_response_result;
    ALTER TABLE survival_responses ADD CONSTRAINT ck_survival_response_result CHECK (
      jsonb_typeof(result) = 'object' AND result->>'outcome' = outcome
      AND result ?& ARRAY['outcome','exposure_id']
      AND result->>'exposure_id' = exposure_id::text
      AND ((outcome = 'success' AND result @>
        '{"response":"safe_retreat","exposure_state":"withdrawn","passage_status":"withdrawn"}'::jsonb)
        OR (outcome = 'failure' AND result @>
        '{"response":"safe_retreat","exposure_state":"active","passage_status":"awaiting_response"}'::jsonb))
    );
    FOR constraint_row IN
      SELECT c.conname, c.contype, t.relname AS table_name,
        a.attname AS column_name, f.relname AS foreign_table
      FROM pg_constraint c
      JOIN pg_class t ON t.oid = c.conrelid
      JOIN pg_namespace n ON n.oid = t.relnamespace
      LEFT JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = c.conkey[1]
      LEFT JOIN pg_class f ON f.oid = c.confrelid
      WHERE n.nspname = current_schema()
        AND t.relname IN ('survival_exposures','survival_responses','survival_success_receipts')
        AND (c.contype IN ('p','f') OR
          (c.contype = 'u' AND a.attname = 'event_id' AND array_length(c.conkey,1) = 1))
    LOOP
      expected_name := CASE constraint_row.contype
        WHEN 'p' THEN 'pk_' || constraint_row.table_name
        WHEN 'f' THEN 'fk_' || constraint_row.table_name || '_' ||
          constraint_row.column_name || '_' || constraint_row.foreign_table
        ELSE 'uq_' || constraint_row.table_name || '_' || constraint_row.column_name END;
      IF constraint_row.table_name = 'survival_success_receipts'
        AND constraint_row.contype = 'f'
        AND constraint_row.column_name = 'hazard_source_event_id' THEN
        expected_name := 'fk_survival_success_hazard_source';
      END IF;
      IF constraint_row.conname <> expected_name THEN
        EXECUTE format('ALTER TABLE %I RENAME CONSTRAINT %I TO %I',
          constraint_row.table_name, constraint_row.conname, expected_name);
      END IF;
    END LOOP;
    END $$;
    """)


def downgrade() -> None:
    raise NotImplementedError("SafeRetreat is forward-only.")

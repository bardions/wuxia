"""Allow explicitly sourced active site hazards alongside legacy detection rows.

Revision ID: 2026_12_29_0061
Revises: 2026_12_22_0060
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_12_29_0061"
down_revision: str | None = "2026_12_22_0060"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute("""
    DO $$
    DECLARE existing_rule text;
    BEGIN
      SELECT pg_get_expr(conbin, conrelid) INTO existing_rule
      FROM pg_constraint
      WHERE conrelid = 'exploration_routes'::regclass
        AND conname = 'ck_exploration_routes_source_backed_detection';
      IF existing_rule IS NOT NULL AND position('active_site_hazard' in existing_rule) = 0 THEN
        ALTER TABLE exploration_routes
          DROP CONSTRAINT ck_exploration_routes_source_backed_detection;
        EXECUTE 'ALTER TABLE exploration_routes ADD CONSTRAINT '
          || 'ck_exploration_routes_source_backed_detection CHECK ('
          || existing_rule || $rule$ OR
          (detection_kind = 'hazard' AND detection_fact_id IS NOT NULL
          AND jsonb_typeof(detection_fact) = 'object'
          AND detection_fact ?& ARRAY['source_event_id', 'subject_id', 'site_id', 'source_facts']
          AND jsonb_typeof(detection_fact->'source_facts') = 'object'
          AND jsonb_typeof(detection_fact->'source_event_id') = 'string'
          AND jsonb_typeof(detection_fact->'subject_id') = 'string'
          AND jsonb_typeof(detection_fact->'site_id') = 'string'
          AND detection_fact->'source_facts' ? 'perception_difficulty'
          AND detection_fact->>'site_id' = site_id::text
          AND detection_fact->>'source_event_id' ~
            '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
          AND detection_fact->>'subject_id' ~
            '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
          AND detection_fact @>
            '{"schema_version": 1, "fact_type": "active_site_hazard",
              "source_facts": {"hazard_type": "unstable_passage", "active": true}}'::jsonb
          AND detection_fact->'source_facts'->'perception_difficulty'
            = to_jsonb(detection_threshold)))$rule$;
      END IF;
    END $$;
    """)


def downgrade() -> None:
    raise NotImplementedError("Explicit hazard detection is forward-only.")

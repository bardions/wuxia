"""Add structured character identity to agents (expand + backfill; `name` is kept).

Revision ID: 2026_10_09_0031
Revises: 2026_09_29_0030

Strategy (expand / backfill / dual-write / switch reads / contract):
1. Expand (this revision): nullable `agents.identity` JSONB. `agents.name` and
   `uq_agents_sect_id_name` are untouched, so old code keeps working.
2. Backfill (this revision): rows whose stored name parts reproduce `name` exactly are split;
   everything else becomes one given name with source `legacy_name`. Only NULL rows are written.
3. Dual-write: new agents write `identity` and `name` (= identity formal form) together.
4. Switch reads: readers use `resolve_identity`, which prefers a valid stored record that still
   matches `name`. Later work.
5. Contract: replacing `uq_agents_sect_id_name` is a separate forward revision, once nothing
   treats a display name as a key. Later work.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_10_09_0031"
down_revision: str | None = "2026_09_29_0030"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True

BACKFILL_SQL = r"""
WITH src AS (
    SELECT
        a.id,
        btrim(regexp_replace(a.name, '\s+', ' ', 'g')) AS formal,
        NULLIF(btrim(a.traits::jsonb #>> '{0,title}'), '') AS title,
        NULLIF(btrim(a.traits::jsonb #>> '{0,name_parts,given}'), '') AS given,
        NULLIF(btrim(a.traits::jsonb #>> '{0,name_parts,lineage}'), '') AS lineage,
        NULLIF(btrim(a.traits::jsonb #>> '{0,name_parts,epithet}'), '') AS epithet
    FROM agents a
    WHERE a.identity IS NULL
),
shaped AS (
    SELECT
        src.*,
        (given IS NOT NULL AND concat_ws(' ', given, lineage) = formal) AS composed
    FROM src
)
UPDATE agents a
SET identity = jsonb_build_object(
    'schema_version', 1,
    'source', CASE WHEN s.composed THEN 'composed' ELSE 'legacy_name' END,
    'given_name', CASE WHEN s.composed THEN s.given ELSE s.formal END,
    'lineage_name', CASE WHEN s.composed THEN s.lineage END,
    'courtesy_name', NULL::text,
    'epithet', CASE WHEN s.composed THEN s.epithet END,
    'display_forms', jsonb_build_object(
        'formal', s.formal,
        'casual', CASE WHEN s.composed THEN s.given ELSE s.formal END,
        'title_form', CASE WHEN s.title IS NOT NULL
            THEN s.title || ' ' || s.formal ELSE s.formal END
    )
)
FROM shaped s
WHERE a.id = s.id AND s.formal <> ''
"""


def upgrade() -> None:
    op.execute("ALTER TABLE agents ADD COLUMN IF NOT EXISTS identity JSONB")
    op.execute(BACKFILL_SQL)


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

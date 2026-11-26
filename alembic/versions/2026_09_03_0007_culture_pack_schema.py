"""culture_pack_schema

Revision ID: 2026_09_03_0007
Revises: 2026_09_02_0006
Create Date: 2026-09-03 00:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_09_03_0007"
down_revision: str | None = "2026_09_02_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS culture_packs (
            id UUID PRIMARY KEY,
            slug VARCHAR(64) NOT NULL UNIQUE,
            display_name VARCHAR(128) NOT NULL,
            default_locale VARCHAR(16) NOT NULL,
            theme VARCHAR(64) NOT NULL,
            lore_summary TEXT NOT NULL,
            version VARCHAR(16) NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS culture_localizations (
            id UUID PRIMARY KEY,
            culture_pack_id UUID NOT NULL REFERENCES culture_packs(id) ON DELETE CASCADE,
            locale_code VARCHAR(16) NOT NULL,
            message_key VARCHAR(128) NOT NULL,
            message_value JSONB NOT NULL DEFAULT '{}'::jsonb,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            CONSTRAINT uq_culture_localization_key UNIQUE (
                culture_pack_id, locale_code, message_key
            )
        );
        """
    )

    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_culture_localizations_culture_pack_id
            ON culture_localizations (culture_pack_id);
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS culture_pack_config (
            id UUID PRIMARY KEY,
            culture_pack_id UUID NOT NULL REFERENCES culture_packs(id) ON DELETE CASCADE,
            config_json JSONB NOT NULL DEFAULT '{}'::jsonb,
            version VARCHAR(16) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )

    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_culture_pack_config_culture_pack_id
            ON culture_pack_config (culture_pack_id);
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS sect_cultures (
            id UUID PRIMARY KEY,
            sect_id UUID NOT NULL UNIQUE REFERENCES sects(id) ON DELETE CASCADE,
            culture_pack_id UUID NOT NULL REFERENCES culture_packs(id) ON DELETE CASCADE,
            locale_code VARCHAR(16) NOT NULL DEFAULT 'en-US',
            variant_seed VARCHAR(128),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )

    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_sect_cultures_culture_pack_id
            ON sect_cultures (culture_pack_id);
        """
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

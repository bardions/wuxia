"""auth_and_simulation_pipeline

Revision ID: 2026_09_02_0001
Revises: None
Create Date: 2026-09-02 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_09_02_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'sect_tier') THEN
                CREATE TYPE sect_tier AS ENUM ('mortal', 'earth', 'sky', 'immortal');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'cultivation_stage') THEN
                CREATE TYPE cultivation_stage AS ENUM (
                    'qi_condensation', 'foundation', 'core_formation', 'nascent_soul',
                    'void_refinement', 'body_integration', 'mahayana'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'activity_type') THEN
                CREATE TYPE activity_type AS ENUM ('steps', 'meditation', 'training');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'event_type') THEN
                CREATE TYPE event_type AS ENUM (
                    'conflict', 'alliance', 'breakthrough', 'betrayal', 'discovery',
                    'ritual', 'training', 'death', 'diplomacy', 'trade', 'espionage',
                    'competition'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'rival_sect_disposition') THEN
                CREATE TYPE rival_sect_disposition AS ENUM (
                    'allied', 'neutral', 'competitive', 'hostile'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'rival_sect_event_type') THEN
                CREATE TYPE rival_sect_event_type AS ENUM (
                    'diplomacy', 'trade', 'espionage', 'competition'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'skill_category') THEN
                CREATE TYPE skill_category AS ENUM (
                    'combat', 'crafting', 'spiritual', 'social', 'knowledge'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'building_type') THEN
                CREATE TYPE building_type AS ENUM (
                    'training_hall', 'meditation_chamber', 'library', 'forge', 'garden', 'treasury'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'relationship_type') THEN
                CREATE TYPE relationship_type AS ENUM (
                    'neutral', 'friend', 'rival', 'mentor', 'disciple', 'trusted_companion', 'enemy'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'event_participant_role') THEN
                CREATE TYPE event_participant_role AS ENUM ('initiator', 'target', 'witness');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'memory_type') THEN
                CREATE TYPE memory_type AS ENUM (
                    'triumph', 'trauma', 'bond', 'grudge', 'revelation', 'oath',
                    'training', 'defeat', 'friendship', 'promotion', 'betrayal'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'mutation_trigger') THEN
                CREATE TYPE mutation_trigger AS ENUM (
                    'level_reached', 'event_chain', 'relationship_state'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'sect_specialization') THEN
                CREATE TYPE sect_specialization AS ENUM (
                    'balanced', 'martial', 'scholar', 'diplomatic', 'shadow'
                );
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'sect_specialization_tier') THEN
                CREATE TYPE sect_specialization_tier AS ENUM ('founder', 'established', 'renowned');
            END IF;
        END $$;
        """
    )
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=False)

    op.create_table(
        "players",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("username", sa.String(length=80), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_players")),
        sa.UniqueConstraint("email", name=op.f("uq_players_email")),
        sa.UniqueConstraint("username", name=op.f("uq_players_username")),
    )
    op.create_index(op.f("ix_players_email"), "players", ["email"], unique=False)
    op.create_index(op.f("ix_players_username"), "players", ["username"], unique=False)

    op.create_table(
        "player_accounts",
        sa.Column("player_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["players.id"],
            name=op.f("fk_player_accounts_player_id_players"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_player_accounts_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("player_id", name=op.f("pk_player_accounts")),
        sa.UniqueConstraint("user_id", name=op.f("uq_player_accounts_user_id")),
    )
    op.create_index(
        op.f("ix_player_accounts_user_id"), "player_accounts", ["user_id"], unique=False
    )

    op.create_table(
        "refresh_token_families",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoke_reason", sa.String(length=120), nullable=True),
        sa.Column("user_agent_hash", sa.String(length=120), nullable=True),
        sa.Column("ip_hash", sa.String(length=120), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_refresh_token_families_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refresh_token_families")),
    )
    op.create_index(
        op.f("ix_refresh_token_families_user_id"),
        "refresh_token_families",
        ["user_id"],
        unique=False,
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("jti", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rotated_from", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reuse_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(
            ["family_id"],
            ["refresh_token_families.id"],
            name=op.f("fk_refresh_tokens_family_id_refresh_token_families"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["rotated_from"],
            ["refresh_tokens.id"],
            name=op.f("fk_refresh_tokens_rotated_from_refresh_tokens"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_refresh_tokens_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refresh_tokens")),
        sa.UniqueConstraint("jti", name=op.f("uq_refresh_tokens_jti")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_refresh_tokens_token_hash")),
    )
    op.create_index(
        op.f("ix_refresh_tokens_family_id"), "refresh_tokens", ["family_id"], unique=False
    )
    op.create_index(op.f("ix_refresh_tokens_jti"), "refresh_tokens", ["jti"], unique=False)
    op.create_index(
        op.f("ix_refresh_tokens_token_hash"), "refresh_tokens", ["token_hash"], unique=False
    )
    op.create_index(op.f("ix_refresh_tokens_user_id"), "refresh_tokens", ["user_id"], unique=False)

    op.create_table(
        "auth_audit_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("ip_hash", sa.String(length=120), nullable=True),
        sa.Column("user_agent_hash", sa.String(length=120), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_auth_audit_events_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_audit_events")),
    )
    op.create_index(
        op.f("ix_auth_audit_events_event_type"), "auth_audit_events", ["event_type"], unique=False
    )
    op.create_index(
        op.f("ix_auth_audit_events_occurred_at"), "auth_audit_events", ["occurred_at"], unique=False
    )
    op.create_index(
        op.f("ix_auth_audit_events_user_id"), "auth_audit_events", ["user_id"], unique=False
    )

    op.create_table(
        "sects",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("tier", sa.String(length=32), nullable=False, server_default="mortal"),
        sa.Column("qi_current", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("qi_lifetime_total", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("qi_last_updated", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("momentum_current", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("momentum_cap", sa.Float(), nullable=False, server_default="100.0"),
        sa.Column("momentum_last_updated", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "specialization", sa.String(length=32), nullable=False, server_default="balanced"
        ),
        sa.Column(
            "specialization_tier", sa.String(length=32), nullable=False, server_default="founder"
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["players.id"],
            name=op.f("fk_sects_player_id_players"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sects")),
        sa.UniqueConstraint("name", name=op.f("uq_sects_name")),
    )
    op.create_index(op.f("ix_sects_player_id"), "sects", ["player_id"], unique=False)

    op.create_table(
        "agents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "cultivation_stage",
            sa.String(length=32),
            nullable=False,
            server_default="qi_condensation",
        ),
        sa.Column("qi_affinity", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("loyalty", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column(
            "traits",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "goals",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["sect_id"], ["sects.id"], name=op.f("fk_agents_sect_id_sects"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agents")),
        sa.UniqueConstraint("sect_id", "name", name=op.f("uq_agents_sect_id_name")),
    )
    op.create_index(op.f("ix_agents_sect_id"), "agents", ["sect_id"], unique=False)

    op.create_table(
        "events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("severity", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column(
            "context",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("story_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["sect_id"], ["sects.id"], name=op.f("fk_events_sect_id_sects"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_events")),
    )
    op.create_index(op.f("ix_events_occurred_at"), "events", ["occurred_at"], unique=False)
    op.create_index(op.f("ix_events_sect_id"), "events", ["sect_id"], unique=False)

    op.create_table(
        "stories",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("narrative", sa.Text(), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completion_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("model_deployment", sa.String(length=120), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["event_id"], ["events.id"], name=op.f("fk_stories_event_id_events"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["sect_id"], ["sects.id"], name=op.f("fk_stories_sect_id_sects"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stories")),
        sa.UniqueConstraint("event_id", name=op.f("uq_stories_event_id")),
    )
    op.create_index(op.f("ix_stories_event_id"), "stories", ["event_id"], unique=False)
    op.create_index(op.f("ix_stories_sect_id"), "stories", ["sect_id"], unique=False)
    op.create_index(op.f("ix_stories_generated_at"), "stories", ["generated_at"], unique=False)

    op.execute(
        "ALTER TABLE events ADD CONSTRAINT fk_events_story_id FOREIGN KEY (story_id) "
        "REFERENCES stories(id) ON DELETE SET NULL;"
    )

    op.create_table(
        "daily_simulation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sect_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("simulation_date", sa.Date(), nullable=False),
        sa.Column("run_key", sa.String(length=160), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("deterministic_seed", sa.BigInteger(), nullable=False),
        sa.Column("lease_owner", sa.String(length=120), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("next_retry_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("committed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["sect_id"],
            ["sects.id"],
            name=op.f("fk_daily_simulation_runs_sect_id_sects"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_daily_simulation_runs")),
        sa.UniqueConstraint("run_key", name=op.f("uq_daily_simulation_runs_run_key")),
        sa.UniqueConstraint(
            "sect_id", "simulation_date", name="uq_daily_simulation_runs_sect_date"
        ),
    )
    op.create_index(
        op.f("ix_daily_simulation_runs_lease_expires_at"),
        "daily_simulation_runs",
        ["lease_expires_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_daily_simulation_runs_run_key"), "daily_simulation_runs", ["run_key"], unique=False
    )
    op.create_index(
        op.f("ix_daily_simulation_runs_sect_id"), "daily_simulation_runs", ["sect_id"], unique=False
    )
    op.create_index(
        op.f("ix_daily_simulation_runs_status"), "daily_simulation_runs", ["status"], unique=False
    )
    op.create_index(
        "ix_daily_sim_runs_status_retry",
        "daily_simulation_runs",
        ["status", "next_retry_at"],
        unique=False,
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Forward-only migration. Restore via backup/PITR or a corrective forward migration."
    )

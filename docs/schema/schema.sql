-- =============================================================================
-- Chronicles of the Unknown — PostgreSQL Schema
-- Generated: 2026-09-01
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ---------------------------------------------------------------------------
-- ENUMS
-- ---------------------------------------------------------------------------

CREATE TYPE sect_tier AS ENUM (
    'mortal',
    'earth',
    'sky',
    'immortal'
);

CREATE TYPE cultivation_stage AS ENUM (
    'qi_condensation',
    'foundation',
    'core_formation',
    'nascent_soul',
    'void_refinement',
    'body_integration',
    'mahayana'
);

CREATE TYPE activity_type AS ENUM (
    'steps',
    'meditation',
    'training'
);

CREATE TYPE event_type AS ENUM (
    'conflict',
    'alliance',
    'breakthrough',
    'betrayal',
    'discovery',
    'ritual',
    'training',
    'death',
    'diplomacy',
    'trade',
    'espionage',
    'competition'
);

CREATE TYPE rival_sect_disposition AS ENUM (
    'allied',
    'neutral',
    'competitive',
    'hostile'
);

CREATE TYPE rival_sect_event_type AS ENUM (
    'diplomacy',
    'trade',
    'espionage',
    'competition'
);

CREATE TYPE skill_category AS ENUM (
    'combat',
    'crafting',
    'spiritual',
    'social',
    'knowledge'
);

CREATE TYPE building_type AS ENUM (
    'training_hall',
    'meditation_chamber',
    'library',
    'forge',
    'garden',
    'treasury'
);

CREATE TYPE relationship_type AS ENUM (
    'neutral',
    'friend',
    'rival',
    'mentor',
    'disciple',
    'trusted_companion',
    'enemy'
);

CREATE TYPE event_participant_role AS ENUM (
    'initiator',
    'target',
    'witness'
);

CREATE TYPE memory_type AS ENUM (
    'triumph',
    'trauma',
    'bond',
    'grudge',
    'revelation',
    'oath',
    'training',
    'defeat',
    'friendship',
    'promotion',
    'betrayal'
);

CREATE TYPE mutation_trigger AS ENUM (
    'level_reached',
    'event_chain',
    'relationship_state'
);

-- ---------------------------------------------------------------------------
-- PLAYERS
-- ---------------------------------------------------------------------------

CREATE TABLE players (
    id                UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    username          VARCHAR(80) NOT NULL UNIQUE,
    email             VARCHAR(255) NOT NULL UNIQUE,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_active_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- USERS / AUTH
-- ---------------------------------------------------------------------------

CREATE TABLE users (
    id                   UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    email                VARCHAR(255) NOT NULL UNIQUE,
    password_hash        TEXT         NOT NULL,
    is_active            BOOLEAN      NOT NULL DEFAULT TRUE,
    failed_login_attempts INT         NOT NULL DEFAULT 0,
    lockout_until        TIMESTAMPTZ,
    last_failed_login_at TIMESTAMPTZ,
    password_changed_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    created_at           TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at           TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE player_accounts (
    player_id   UUID        PRIMARY KEY REFERENCES players(id) ON DELETE CASCADE,
    user_id     UUID        NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE refresh_token_families (
    id               UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    revoked_at       TIMESTAMPTZ,
    revoke_reason    VARCHAR(120),
    user_agent_hash  VARCHAR(120),
    ip_hash          VARCHAR(120)
);

CREATE TABLE refresh_tokens (
    id             UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    family_id      UUID         NOT NULL REFERENCES refresh_token_families(id) ON DELETE CASCADE,
    user_id        UUID         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash     VARCHAR(128) NOT NULL UNIQUE,
    jti            UUID         UNIQUE,
    issued_at      TIMESTAMPTZ  NOT NULL,
    expires_at     TIMESTAMPTZ  NOT NULL,
    consumed_at    TIMESTAMPTZ,
    revoked_at     TIMESTAMPTZ,
    rotated_from   UUID         REFERENCES refresh_tokens(id) ON DELETE SET NULL,
    reuse_detected BOOLEAN      NOT NULL DEFAULT FALSE
);

CREATE TABLE auth_audit_events (
    id               UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID         REFERENCES users(id) ON DELETE SET NULL,
    event_type       VARCHAR(64)  NOT NULL,
    occurred_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    request_id       VARCHAR(64),
    ip_hash          VARCHAR(120),
    user_agent_hash  VARCHAR(120),
    metadata         JSONB        NOT NULL DEFAULT '{}'
);

CREATE TABLE auth_rate_limit_buckets (
    id                UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    scope             VARCHAR(32)  NOT NULL,
    bucket_key        VARCHAR(160) NOT NULL,
    window_started_at TIMESTAMPTZ  NOT NULL,
    request_count     INT          NOT NULL DEFAULT 0,
    blocked_until     TIMESTAMPTZ,
    last_request_at   TIMESTAMPTZ  NOT NULL,
    created_at        TIMESTAMPTZ  NOT NULL,
    updated_at        TIMESTAMPTZ  NOT NULL,
    UNIQUE (scope, bucket_key)
);

-- ---------------------------------------------------------------------------
-- SECTS
-- Qi is embedded directly — one pool per sect, no indirection needed.
-- ---------------------------------------------------------------------------

CREATE TABLE sects (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id           UUID            NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    name                VARCHAR(120)    NOT NULL UNIQUE,
    tier                sect_tier       NOT NULL DEFAULT 'mortal',
    qi_current          DOUBLE PRECISION NOT NULL DEFAULT 0.0
                            CHECK (qi_current >= 0.0),
    qi_lifetime_total   DOUBLE PRECISION NOT NULL DEFAULT 0.0
                            CHECK (qi_lifetime_total >= 0.0),
    qi_last_updated     TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    evolution_mastery_states JSONB       NOT NULL DEFAULT '{}',
    evolution_identity_summary JSONB     NOT NULL DEFAULT '{}',
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- DAILY_SIMULATION_RUNS (idempotent run ledger per sect/day)
-- ---------------------------------------------------------------------------

CREATE TABLE daily_simulation_runs (
    id                UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    sect_id           UUID         NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    simulation_date   DATE         NOT NULL,
    run_key           VARCHAR(160) NOT NULL UNIQUE,
    status            VARCHAR(32)  NOT NULL,
    deterministic_seed BIGINT      NOT NULL,
    lease_owner       VARCHAR(120),
    lease_expires_at  TIMESTAMPTZ,
    attempts          INT          NOT NULL DEFAULT 0,
    max_attempts      INT          NOT NULL DEFAULT 8,
    next_retry_at     TIMESTAMPTZ,
    error_code        VARCHAR(64),
    error_message     TEXT,
    started_at        TIMESTAMPTZ,
    committed_at      TIMESTAMPTZ,
    completed_at      TIMESTAMPTZ,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    UNIQUE (sect_id, simulation_date)
);

-- ---------------------------------------------------------------------------
-- AGENTS
-- traits and goals are JSONB: flexible, schema-evolved without migrations.
-- ---------------------------------------------------------------------------

CREATE TABLE agents (
    id                  UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    sect_id             UUID                NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    name                VARCHAR(120)        NOT NULL,
    cultivation_stage   cultivation_stage   NOT NULL DEFAULT 'qi_condensation',
    qi_affinity         DOUBLE PRECISION    NOT NULL DEFAULT 1.0
                            CHECK (qi_affinity > 0.0),
    loyalty             DOUBLE PRECISION    NOT NULL DEFAULT 0.5
                            CHECK (loyalty >= 0.0 AND loyalty <= 1.0),
    traits              JSONB               NOT NULL DEFAULT '[]',
    goals               JSONB               NOT NULL DEFAULT '[]',
    identity            JSONB,
    created_at          TIMESTAMPTZ         NOT NULL DEFAULT NOW(),
    UNIQUE (sect_id, name)
);

-- ---------------------------------------------------------------------------
-- SKILLS  (master catalogue — sect-agnostic)
-- ---------------------------------------------------------------------------

CREATE TABLE skills (
    id          UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(120)    NOT NULL UNIQUE,
    category    skill_category  NOT NULL,
    description TEXT,
    max_level   INT             NOT NULL DEFAULT 10 CHECK (max_level > 0)
);

-- ---------------------------------------------------------------------------
-- AGENT_SKILLS  (junction)
-- ---------------------------------------------------------------------------

CREATE TABLE agent_skills (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id    UUID        NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    skill_id    UUID        NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    level       INT         NOT NULL DEFAULT 1 CHECK (level >= 1),
    xp          INT         NOT NULL DEFAULT 0 CHECK (xp >= 0),
    acquired_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (agent_id, skill_id)
);

-- ---------------------------------------------------------------------------
-- PLAYER_NOTIFICATIONS
-- per-player read-state projection for canonical sect evolution notifications.
-- ---------------------------------------------------------------------------

CREATE TABLE player_notifications (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id       UUID        NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    event_id        UUID        NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    acknowledged_at TIMESTAMPTZ,
    dismissed_at    TIMESTAMPTZ,
    CONSTRAINT uq_player_notifications_player_event UNIQUE (player_id, event_id)
);

CREATE INDEX IF NOT EXISTS ix_player_notifications_player_id
    ON player_notifications (player_id);

CREATE INDEX IF NOT EXISTS ix_player_notifications_event_id
    ON player_notifications (event_id);

CREATE INDEX IF NOT EXISTS ix_player_notifications_unread
    ON player_notifications (player_id, dismissed_at, acknowledged_at);

-- ---------------------------------------------------------------------------
-- PLAYER_MUTATION_IDEMPOTENCY
-- request/response replay records for player-facing mutation endpoints.
-- ---------------------------------------------------------------------------

CREATE TABLE player_mutation_idempotency (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id       UUID        NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    operation       VARCHAR(80) NOT NULL,
    idempotency_key VARCHAR(160) NOT NULL,
    request_hash    VARCHAR(64) NOT NULL,
    response_payload JSONB      NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_player_mutation_idempotency_operation_key
        UNIQUE (player_id, operation, idempotency_key)
);

CREATE INDEX IF NOT EXISTS ix_player_mutation_idempotency_player_id
    ON player_mutation_idempotency (player_id);

-- ---------------------------------------------------------------------------
-- SKILL_MODIFIERS (base skill stat effects)
-- ---------------------------------------------------------------------------

CREATE TABLE skill_modifiers (
    id             UUID             PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_id       UUID             NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    stat           VARCHAR(80)      NOT NULL,
    additive       DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    multiplicative DOUBLE PRECISION NOT NULL DEFAULT 1.0
                         CHECK (multiplicative > 0.0)
);

-- ---------------------------------------------------------------------------
-- SKILL_MUTATIONS (unlockable skill evolutions)
-- ---------------------------------------------------------------------------

CREATE TABLE skill_mutations (
    id            UUID             PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_id      UUID             NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    name          VARCHAR(120)     NOT NULL,
    summary       TEXT             NOT NULL,
    unlock_level  INT              NOT NULL CHECK (unlock_level >= 1),
    trigger       mutation_trigger NOT NULL,
    modifiers     JSONB            NOT NULL DEFAULT '{}'
);

-- ---------------------------------------------------------------------------
-- AGENT_SKILL_MUTATIONS (which mutations an agent has unlocked/activated)
-- ---------------------------------------------------------------------------

CREATE TABLE agent_skill_mutations (
    id             UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_skill_id UUID        NOT NULL REFERENCES agent_skills(id) ON DELETE CASCADE,
    mutation_id    UUID        NOT NULL REFERENCES skill_mutations(id) ON DELETE CASCADE,
    unlocked       BOOLEAN     NOT NULL DEFAULT TRUE,
    active         BOOLEAN     NOT NULL DEFAULT TRUE,
    unlocked_at    TIMESTAMPTZ,
    UNIQUE (agent_skill_id, mutation_id)
);

-- ---------------------------------------------------------------------------
-- INITIAL SKILL SEED (commercial baseline)
-- ---------------------------------------------------------------------------

INSERT INTO skills (id, name, category, description, max_level)
VALUES
('11111111-1111-1111-1111-111111111111', 'Iron Palm', 'combat',
 'Palm-focused striking art that trades precision for force.', 10),
('22222222-2222-2222-2222-222222222222', 'Wind Step', 'spiritual',
 'Footwork art that amplifies agility and repositioning.', 10),
('33333333-3333-3333-3333-333333333333', 'Stone Body', 'combat',
 'Body-tempering discipline that fortifies defense.', 10)
ON CONFLICT (id) DO NOTHING;

-- ---------------------------------------------------------------------------
-- BUILDINGS
-- ---------------------------------------------------------------------------

CREATE TABLE buildings (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    sect_id             UUID            NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    name                VARCHAR(120)    NOT NULL,
    building_type       building_type   NOT NULL,
    level               INT             NOT NULL DEFAULT 1 CHECK (level >= 1),
    qi_cost_to_upgrade  DOUBLE PRECISION NOT NULL DEFAULT 0.0
                            CHECK (qi_cost_to_upgrade >= 0.0),
    is_active           BOOLEAN         NOT NULL DEFAULT TRUE,
    built_at            TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    UNIQUE (sect_id, name)
);

-- ---------------------------------------------------------------------------
-- EVENTS
-- story_id FK is deferred — stories table does not exist yet at this point.
-- ---------------------------------------------------------------------------

CREATE TABLE events (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    sect_id     UUID        NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    event_type  event_type  NOT NULL,
    severity    DOUBLE PRECISION NOT NULL DEFAULT 0.0
                    CHECK (severity >= 0.0 AND severity <= 1.0),
    context     JSONB       NOT NULL DEFAULT '{}',
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    story_id    UUID                             -- FK added below
);

-- ---------------------------------------------------------------------------
-- EVENT_PARTICIPANTS  (junction: event ↔ agent with role)
-- ---------------------------------------------------------------------------

CREATE TABLE event_participants (
    event_id    UUID                    NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    agent_id    UUID                    NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    role        event_participant_role  NOT NULL DEFAULT 'witness',
    PRIMARY KEY (event_id, agent_id)
);

-- ---------------------------------------------------------------------------
-- RELATIONSHIPS
-- Directional: source → target. The inverse row is also stored
-- so each party can own its perspective independently.
--
-- score      : integer -100 (pure enmity) to +100 (devoted loyalty)
-- type       : auto-derived from score via application-layer rules,
--              except MENTOR/DISCIPLE which are explicit role assignments.
-- previous_type : last type before the most recent transition (for stories)
-- last_event_id : FK to the event that caused the most recent change
-- ---------------------------------------------------------------------------

CREATE TABLE relationships (
    id                UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    sect_id           UUID                NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    source_agent_id   UUID                NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    target_agent_id   UUID                NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    relationship_type relationship_type   NOT NULL DEFAULT 'neutral',
    score             INT                 NOT NULL DEFAULT 0
                          CHECK (score >= -100 AND score <= 100),
    previous_type     relationship_type,
    last_event_id     UUID                REFERENCES events(id) ON DELETE SET NULL,
    updated_at        TIMESTAMPTZ         NOT NULL DEFAULT NOW(),
    UNIQUE (source_agent_id, target_agent_id),
    CHECK (source_agent_id <> target_agent_id)
);

-- ---------------------------------------------------------------------------
-- RELATIONSHIP_CHANGES
-- Immutable directional ledger for every relationship mutation.
-- Each row represents one perspective (source -> target) and always includes
-- a story hook used by chronicle generation.
-- ---------------------------------------------------------------------------

CREATE TABLE relationship_changes (
    id                    UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    sect_id               UUID        NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    source_agent_id       UUID        NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    target_agent_id       UUID        NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    relationship_event_id UUID        NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    interaction_kind      VARCHAR(40) NOT NULL,
    score_before          INT         NOT NULL CHECK (score_before >= -100 AND score_before <= 100),
    score_after           INT         NOT NULL CHECK (score_after >= -100 AND score_after <= 100),
    delta                 INT         NOT NULL,
    old_type              VARCHAR(40) NOT NULL,
    new_type              VARCHAR(40) NOT NULL,
    story_hook            VARCHAR(240) NOT NULL,
    occurred_at           TIMESTAMPTZ NOT NULL,
    CHECK (source_agent_id <> target_agent_id)
);

-- ---------------------------------------------------------------------------
-- STORY_EVENT_CHAINS
-- Scheduled follow-up beats generated from prior events so narrative remains
-- causal across days (events influence future events).
-- ---------------------------------------------------------------------------

CREATE TABLE story_event_chains (
    id                 UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    chain_id           UUID        NOT NULL,
    root_event_id      UUID        NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    sect_id            UUID        NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    initiator_agent_id UUID        NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    target_agent_id    UUID        NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    step_kind          VARCHAR(40) NOT NULL,
    event_type         event_type  NOT NULL,
    scheduled_for      TIMESTAMPTZ NOT NULL,
    status             VARCHAR(32) NOT NULL DEFAULT 'pending',
    produced_event_id  UUID UNIQUE REFERENCES events(id) ON DELETE SET NULL,
    payload            JSONB       NOT NULL DEFAULT '{}'::jsonb,
    retry_count        INT         NOT NULL DEFAULT 0,
    max_retries        INT         NOT NULL DEFAULT 5,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at       TIMESTAMPTZ,
    last_error         VARCHAR(500),
    UNIQUE (root_event_id, initiator_agent_id, target_agent_id, step_kind),
    CHECK (initiator_agent_id <> target_agent_id)
);

-- ---------------------------------------------------------------------------
-- MEMORIES
--
-- summary          : one-line narrative memory that influences decisions
-- source_event_id  : canonical event reference for where the memory came from
-- importance       : 0.0–1.0, set at creation from (type + severity + emotion)
-- emotional_weight : −1.0 terrible → +1.0 joyful (valence, separate from importance)
-- timestamp        : event-time anchor for retention and decision weighting
-- replay_count     : incremented each time memory influences a decision
-- last_recalled_at : anchor point for Ebbinghaus decay calculation
-- expires_at       : hard expiry (NULL = decays naturally via forgetting curve)
-- ---------------------------------------------------------------------------

CREATE TABLE memories (
    id               UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id         UUID        NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    event_id         UUID        REFERENCES events(id) ON DELETE SET NULL,
    source_event_id  UUID,
    memory_type      memory_type NOT NULL,
    summary          TEXT        NOT NULL,
    importance       DOUBLE PRECISION NOT NULL DEFAULT 0.5
                         CHECK (importance >= 0.0 AND importance <= 1.0),
    emotional_weight DOUBLE PRECISION NOT NULL DEFAULT 0.0
                         CHECK (emotional_weight >= -1.0 AND emotional_weight <= 1.0),
    replay_count     INT         NOT NULL DEFAULT 0 CHECK (replay_count >= 0),
    timestamp        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at       TIMESTAMPTZ,
    last_recalled_at TIMESTAMPTZ
);

-- ---------------------------------------------------------------------------
-- STORIES  (LLM-generated narrative — one per event)
-- ---------------------------------------------------------------------------

CREATE TABLE stories (
    id                UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id          UUID        NOT NULL UNIQUE REFERENCES events(id) ON DELETE CASCADE,
    sect_id           UUID        NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    narrative         TEXT        NOT NULL,
    prompt_tokens     INT         NOT NULL DEFAULT 0 CHECK (prompt_tokens >= 0),
    completion_tokens INT         NOT NULL DEFAULT 0 CHECK (completion_tokens >= 0),
    model_deployment  VARCHAR(120) NOT NULL,
    generated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Close the deferred FK from events → stories
ALTER TABLE events
    ADD CONSTRAINT fk_events_story_id
    FOREIGN KEY (story_id) REFERENCES stories(id) ON DELETE SET NULL;

-- ---------------------------------------------------------------------------
-- ACTIVITIES  (player physical input → raw Qi)
-- ---------------------------------------------------------------------------

CREATE TABLE activities (
    id            UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id     UUID            NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    sect_id       UUID            NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    activity_type activity_type   NOT NULL,
    magnitude     DOUBLE PRECISION NOT NULL CHECK (magnitude >= 0.0),
    raw_qi        DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (raw_qi >= 0.0),
    recorded_at   TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- QI_ALLOCATIONS (persisted sect-level budget decisions)
-- ---------------------------------------------------------------------------

CREATE TABLE qi_allocations (
    id              UUID             PRIMARY KEY DEFAULT gen_random_uuid(),
    sect_id         UUID             NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    qi_before       DOUBLE PRECISION NOT NULL CHECK (qi_before >= 0.0),
    qi_after        DOUBLE PRECISION NOT NULL CHECK (qi_after >= 0.0),
    reserve_qi      DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (reserve_qi >= 0.0),
    operations_qi   DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (operations_qi >= 0.0),
    development_qi  DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (development_qi >= 0.0),
    agent_pool_qi   DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (agent_pool_qi >= 0.0),
    emergency_qi    DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (emergency_qi >= 0.0),
    note            VARCHAR(255),
    allocated_at    TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- RIVAL_SECTS (AI-controlled factions external to the player's sect)
-- ---------------------------------------------------------------------------

CREATE TABLE rival_sects (
    id                UUID             PRIMARY KEY DEFAULT gen_random_uuid(),
    name              VARCHAR(120)     NOT NULL UNIQUE,
    tier              sect_tier        NOT NULL DEFAULT 'mortal',
    doctrine          TEXT             NOT NULL,
    aggression        DOUBLE PRECISION NOT NULL DEFAULT 0.5
                          CHECK (aggression >= 0.0 AND aggression <= 1.0),
    cunning           DOUBLE PRECISION NOT NULL DEFAULT 0.5
                          CHECK (cunning >= 0.0 AND cunning <= 1.0),
    commerce          DOUBLE PRECISION NOT NULL DEFAULT 0.5
                          CHECK (commerce >= 0.0 AND commerce <= 1.0),
    martial_pressure  DOUBLE PRECISION NOT NULL DEFAULT 0.5
                          CHECK (martial_pressure >= 0.0 AND martial_pressure <= 1.0),
    qi_reserve        DOUBLE PRECISION NOT NULL DEFAULT 0.0
                          CHECK (qi_reserve >= 0.0),
    preferred_locale  VARCHAR(16)      NOT NULL DEFAULT 'en-US',
    created_at        TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- INTER_SECT_RELATIONS (one player sect vs one AI rival sect)
-- ---------------------------------------------------------------------------

CREATE TABLE inter_sect_relations (
    id                 UUID                    PRIMARY KEY DEFAULT gen_random_uuid(),
    player_sect_id     UUID                    NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    rival_sect_id      UUID                    NOT NULL REFERENCES rival_sects(id) ON DELETE CASCADE,
    disposition        rival_sect_disposition  NOT NULL,
    relation_score     INT                     NOT NULL DEFAULT 0
                           CHECK (relation_score >= -100 AND relation_score <= 100),
    trust_score        INT                     NOT NULL DEFAULT 0
                           CHECK (trust_score >= -100 AND trust_score <= 100),
    trade_openness     DOUBLE PRECISION        NOT NULL DEFAULT 0.0
                           CHECK (trade_openness >= 0.0 AND trade_openness <= 1.0),
    espionage_pressure DOUBLE PRECISION        NOT NULL DEFAULT 0.0
                           CHECK (espionage_pressure >= 0.0 AND espionage_pressure <= 1.0),
    competition_focus  DOUBLE PRECISION        NOT NULL DEFAULT 0.0
                           CHECK (competition_focus >= 0.0 AND competition_focus <= 1.0),
    last_contact_at    TIMESTAMPTZ             NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ             NOT NULL DEFAULT NOW(),
    UNIQUE (player_sect_id, rival_sect_id)
);

-- ---------------------------------------------------------------------------
-- RIVAL_SECT_DAILY_EVENTS (deterministic inter-sect incidents per day)
-- ---------------------------------------------------------------------------

CREATE TABLE rival_sect_daily_events (
    id              UUID                   PRIMARY KEY DEFAULT gen_random_uuid(),
    player_sect_id  UUID                   NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    rival_sect_id   UUID                   NOT NULL REFERENCES rival_sects(id) ON DELETE CASCADE,
    event_type      rival_sect_event_type  NOT NULL,
    severity        DOUBLE PRECISION       NOT NULL DEFAULT 0.0
                        CHECK (severity >= 0.0 AND severity <= 1.0),
    headline        VARCHAR(180)           NOT NULL,
    summary         TEXT                   NOT NULL,
    payload         JSONB                  NOT NULL DEFAULT '{}',
    occurred_at     TIMESTAMPTZ            NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- WORLD_EVENTS (append-only event store)
-- Every world action is recorded here as an immutable event.
-- stream_id is typically sect_id, allowing stream-local replay.
-- ---------------------------------------------------------------------------

CREATE TABLE world_events (
    global_position BIGSERIAL      PRIMARY KEY,
    event_id        UUID           NOT NULL UNIQUE,
    stream_id       UUID           NOT NULL,
    stream_version  INT            NOT NULL CHECK (stream_version > 0),
    kind            VARCHAR(64)    NOT NULL,
    actor_id        UUID           NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    sect_id         UUID           NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    occurred_at     TIMESTAMPTZ    NOT NULL,
    payload         JSONB          NOT NULL DEFAULT '{}',
    metadata        JSONB          NOT NULL DEFAULT '{}',
    UNIQUE (stream_id, stream_version)
);

-- ---------------------------------------------------------------------------
-- EVENT_OUTBOX (reliable publisher queue)
-- Outbox rows are produced in the same transaction as world_events,
-- then asynchronously delivered to downstream buses/consumers.
-- ---------------------------------------------------------------------------

CREATE TABLE event_outbox (
    id            UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id      UUID         NOT NULL UNIQUE REFERENCES world_events(event_id) ON DELETE CASCADE,
    kind          VARCHAR(64)  NOT NULL,
    idempotency_key VARCHAR(160) NOT NULL,
    payload       JSONB        NOT NULL DEFAULT '{}',
    metadata      JSONB        NOT NULL DEFAULT '{}',
    status        VARCHAR(32)  NOT NULL DEFAULT 'pending',
    leased_by     VARCHAR(120),
    lease_expires_at TIMESTAMPTZ,
    processing_started_at TIMESTAMPTZ,
    retry_count   INT          NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    max_retries   INT          NOT NULL DEFAULT 10 CHECK (max_retries >= 0),
    next_retry_at TIMESTAMPTZ,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    published_at  TIMESTAMPTZ,
    dead_lettered_at TIMESTAMPTZ,
    last_error    VARCHAR(500)
);

CREATE UNIQUE INDEX uq_event_outbox_idempotency_key ON event_outbox (idempotency_key);

-- ---------------------------------------------------------------------------
-- DAILY_CHRONICLES (one chronicle per run)
-- ---------------------------------------------------------------------------

CREATE TABLE daily_chronicles (
    id                UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id            UUID         NOT NULL UNIQUE REFERENCES daily_simulation_runs(id) ON DELETE CASCADE,
    sect_id           UUID         NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    simulation_date   DATE         NOT NULL,
    narrative         TEXT         NOT NULL,
    style             VARCHAR(32)  NOT NULL,
    locale            VARCHAR(16)  NOT NULL,
    used_fallback     BOOLEAN      NOT NULL DEFAULT FALSE,
    word_count        INT          NOT NULL DEFAULT 0,
    prompt_tokens     INT          NOT NULL DEFAULT 0,
    completion_tokens INT          NOT NULL DEFAULT 0,
    model_deployment  VARCHAR(120),
    generated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- AGENT_JOURNALS (per-agent narrative entries)
-- ---------------------------------------------------------------------------

CREATE TABLE agent_journals (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    chronicle_id    UUID        NOT NULL REFERENCES daily_chronicles(id) ON DELETE CASCADE,
    run_id          UUID        NOT NULL REFERENCES daily_simulation_runs(id) ON DELETE CASCADE,
    sect_id         UUID        NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    agent_id        UUID        NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    linked_event_id UUID        REFERENCES events(id) ON DELETE SET NULL,
    entry_text      TEXT        NOT NULL,
    word_count      INT         NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (run_id, agent_id)
);

-- =============================================================================
-- INDEXES
-- =============================================================================

-- players
CREATE INDEX ix_players_last_active ON players (last_active_at DESC);

-- users
CREATE INDEX ix_users_email ON users (email);

-- player_accounts
CREATE INDEX ix_player_accounts_user_id ON player_accounts (user_id);

-- refresh_token_families
CREATE INDEX ix_refresh_token_families_user_id ON refresh_token_families (user_id);

-- refresh_tokens
CREATE INDEX ix_refresh_tokens_family_id ON refresh_tokens (family_id);
CREATE INDEX ix_refresh_tokens_user_id   ON refresh_tokens (user_id);
CREATE INDEX ix_refresh_tokens_jti       ON refresh_tokens (jti);
CREATE INDEX ix_refresh_tokens_token_hash ON refresh_tokens (token_hash);

-- auth_audit_events
CREATE INDEX ix_auth_audit_events_user_id     ON auth_audit_events (user_id);
CREATE INDEX ix_auth_audit_events_event_type  ON auth_audit_events (event_type);
CREATE INDEX ix_auth_audit_events_occurred_at ON auth_audit_events (occurred_at);

-- sects
CREATE INDEX ix_sects_player_id   ON sects (player_id);
CREATE INDEX ix_sects_tier        ON sects (tier);

-- daily_simulation_runs
CREATE INDEX ix_daily_simulation_runs_sect_id          ON daily_simulation_runs (sect_id);
CREATE INDEX ix_daily_simulation_runs_status           ON daily_simulation_runs (status);
CREATE INDEX ix_daily_simulation_runs_run_key          ON daily_simulation_runs (run_key);
CREATE INDEX ix_daily_simulation_runs_lease_expires_at ON daily_simulation_runs (lease_expires_at);
CREATE INDEX ix_daily_sim_runs_status_retry            ON daily_simulation_runs (status, next_retry_at);

-- agents
CREATE INDEX ix_agents_sect_id            ON agents (sect_id);
CREATE INDEX ix_agents_cultivation_stage  ON agents (cultivation_stage);

-- agent_skills
CREATE INDEX ix_agent_skills_agent_id  ON agent_skills (agent_id);
CREATE INDEX ix_agent_skills_skill_id  ON agent_skills (skill_id);
CREATE INDEX ix_agent_skills_level_xp  ON agent_skills (agent_id, level DESC, xp DESC);

-- skills
CREATE INDEX ix_skills_category ON skills (category);

-- skill_modifiers
CREATE INDEX ix_skill_modifiers_skill_id ON skill_modifiers (skill_id);

-- skill_mutations
CREATE INDEX ix_skill_mutations_skill_id      ON skill_mutations (skill_id);
CREATE INDEX ix_skill_mutations_unlock_level  ON skill_mutations (skill_id, unlock_level);

-- agent_skill_mutations
CREATE INDEX ix_agent_skill_mutations_agent_skill_id ON agent_skill_mutations (agent_skill_id);
CREATE INDEX ix_agent_skill_mutations_mutation_id    ON agent_skill_mutations (mutation_id);

-- buildings
CREATE INDEX ix_buildings_sect_id       ON buildings (sect_id);
CREATE INDEX ix_buildings_building_type ON buildings (building_type);
CREATE INDEX ix_buildings_is_active     ON buildings (sect_id, is_active);

-- events
CREATE INDEX ix_events_sect_id          ON events (sect_id);
CREATE INDEX ix_events_event_type       ON events (event_type);
CREATE INDEX ix_events_occurred_at      ON events (occurred_at DESC);
CREATE INDEX ix_events_sect_occurred    ON events (sect_id, occurred_at DESC);
CREATE INDEX ix_events_no_story         ON events (sect_id)
    WHERE story_id IS NULL;                    -- fast "pending story generation" scans

-- event_participants
CREATE INDEX ix_event_participants_agent_id ON event_participants (agent_id);

-- relationships
CREATE INDEX ix_relationships_sect_id         ON relationships (sect_id);
CREATE INDEX ix_relationships_source_agent_id ON relationships (source_agent_id);
CREATE INDEX ix_relationships_target_agent_id ON relationships (target_agent_id);
CREATE INDEX ix_relationship_changes_sect_id  ON relationship_changes (sect_id);
CREATE INDEX ix_relationship_changes_source_agent_id ON relationship_changes (source_agent_id);
CREATE INDEX ix_relationship_changes_target_agent_id ON relationship_changes (target_agent_id);
CREATE INDEX ix_relationship_changes_event_id ON relationship_changes (relationship_event_id);
CREATE INDEX ix_relationship_changes_occurred_at ON relationship_changes (occurred_at DESC);

-- story_event_chains
CREATE INDEX ix_story_event_chains_chain_id      ON story_event_chains (chain_id);
CREATE INDEX ix_story_event_chains_root_event_id ON story_event_chains (root_event_id);
CREATE INDEX ix_story_event_chains_sect_id       ON story_event_chains (sect_id);
CREATE INDEX ix_story_event_chains_schedule      ON story_event_chains (status, scheduled_for ASC);

-- memories
CREATE INDEX ix_memories_agent_id      ON memories (agent_id);
CREATE INDEX ix_memories_event_id      ON memories (event_id);
CREATE INDEX ix_memories_source_event_id ON memories (source_event_id);
CREATE INDEX ix_memories_agent_importance ON memories (agent_id, importance DESC);
CREATE INDEX ix_memories_expires_at    ON memories (expires_at)
    WHERE expires_at IS NOT NULL;              -- fast expiry sweeps
CREATE INDEX ix_memories_recalled      ON memories (agent_id, last_recalled_at DESC NULLS LAST);
CREATE INDEX ix_memories_timestamp     ON memories (timestamp DESC);

-- stories
CREATE INDEX ix_stories_sect_id      ON stories (sect_id);
CREATE INDEX ix_stories_generated_at ON stories (generated_at DESC);

-- activities
CREATE INDEX ix_activities_player_id        ON activities (player_id);
CREATE INDEX ix_activities_sect_id          ON activities (sect_id);
CREATE INDEX ix_activities_recorded_at      ON activities (recorded_at DESC);
CREATE INDEX ix_activities_player_recorded  ON activities (player_id, recorded_at DESC);

-- qi_allocations
CREATE INDEX ix_qi_allocations_sect_id            ON qi_allocations (sect_id);
CREATE INDEX ix_qi_allocations_allocated_at       ON qi_allocations (allocated_at DESC);
CREATE INDEX ix_qi_allocations_sect_allocated_at  ON qi_allocations (sect_id, allocated_at DESC);

-- rival_sects
CREATE INDEX ix_rival_sects_tier         ON rival_sects (tier);
CREATE INDEX ix_rival_sects_locale       ON rival_sects (preferred_locale);

-- inter_sect_relations
CREATE INDEX ix_inter_sect_relations_player      ON inter_sect_relations (player_sect_id);
CREATE INDEX ix_inter_sect_relations_rival       ON inter_sect_relations (rival_sect_id);
CREATE INDEX ix_inter_sect_relations_disposition ON inter_sect_relations (disposition);

-- rival_sect_daily_events
CREATE INDEX ix_rival_sect_daily_events_player_time ON rival_sect_daily_events (player_sect_id, occurred_at DESC);
CREATE INDEX ix_rival_sect_daily_events_rival_time  ON rival_sect_daily_events (rival_sect_id, occurred_at DESC);
CREATE INDEX ix_rival_sect_daily_events_type        ON rival_sect_daily_events (event_type, occurred_at DESC);

-- world_events
CREATE INDEX ix_world_events_event_id         ON world_events (event_id);
CREATE INDEX ix_world_events_stream_version   ON world_events (stream_id, stream_version ASC);
CREATE INDEX ix_world_events_sect_position    ON world_events (sect_id, global_position ASC);
CREATE INDEX ix_world_events_kind_time        ON world_events (kind, occurred_at DESC);
CREATE INDEX ix_world_events_actor_time       ON world_events (actor_id, occurred_at DESC);

-- event_outbox
CREATE INDEX ix_event_outbox_status_created   ON event_outbox (status, created_at ASC);
CREATE INDEX ix_event_outbox_retry            ON event_outbox (retry_count DESC);
CREATE INDEX ix_event_outbox_event_id         ON event_outbox (event_id);
CREATE INDEX ix_event_outbox_kind             ON event_outbox (kind);
CREATE INDEX ix_event_outbox_idempotency_key  ON event_outbox (idempotency_key);
CREATE INDEX ix_event_outbox_status           ON event_outbox (status);
CREATE INDEX ix_event_outbox_created_at       ON event_outbox (created_at);
CREATE INDEX ix_event_outbox_next_retry_at    ON event_outbox (next_retry_at);
CREATE INDEX ix_event_outbox_retry_scan       ON event_outbox (status, next_retry_at);
CREATE INDEX ix_event_outbox_lease_expires_at ON event_outbox (lease_expires_at);
CREATE INDEX ix_event_outbox_processing_started_at ON event_outbox (processing_started_at);
CREATE INDEX ix_event_outbox_processing_lease_scan ON event_outbox (status, lease_expires_at);

-- daily_chronicles
CREATE INDEX ix_daily_chronicles_run_id           ON daily_chronicles (run_id);
CREATE INDEX ix_daily_chronicles_sect_id          ON daily_chronicles (sect_id);
CREATE INDEX ix_daily_chronicles_simulation_date  ON daily_chronicles (simulation_date);
CREATE INDEX ix_daily_chronicles_generated_at     ON daily_chronicles (generated_at);

-- agent_journals
CREATE INDEX ix_agent_journals_chronicle_id ON agent_journals (chronicle_id);
CREATE INDEX ix_agent_journals_run_id       ON agent_journals (run_id);
CREATE INDEX ix_agent_journals_sect_id      ON agent_journals (sect_id);
CREATE INDEX ix_agent_journals_agent_id     ON agent_journals (agent_id);
CREATE INDEX ix_agent_journals_created_at   ON agent_journals (created_at);

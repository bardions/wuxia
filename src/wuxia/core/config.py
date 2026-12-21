from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class SimulationSchedulerMode(StrEnum):
    LEGACY = "legacy"
    JOB = "job"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # App
    app_env: str = "development"
    debug: bool = False
    secret_key: str
    admin_api_key: str = ""
    jwt_access_ttl_minutes: int = 15
    jwt_refresh_ttl_days: int = 14
    ai_prompt_cost_per_1k_tokens_usd: float = 0.0015
    ai_completion_cost_per_1k_tokens_usd: float = 0.0020
    ai_llm_min_priority_score: float = 55.0
    founding_cast_version: int = 2
    founding_cast_pack_key: str = "wuxia"
    voice_cards_enabled: bool = False
    simulation_scheduler_mode: SimulationSchedulerMode = SimulationSchedulerMode.LEGACY
    worker_poll_seconds: float = 2.0
    worker_lease_seconds: int = 60
    worker_completion_limit: int = 25
    worker_finalize_limit: int = 5
    worker_npc_decision_limit: int = 100
    worker_outbox_stale_seconds: int = 300
    worker_instance_id: str = "wuxia-worker"
    worker_shadow_mode: bool = False
    archive_snapshot_interval_days: int = 90
    alpha_history_layer_enabled: bool = True
    exploration_route_traversal_enabled: bool = False
    perception_detection_enabled: bool = False
    survival_retreat_enabled: bool = False
    physical_challenges_enabled: bool = False
    story_issues_enabled: bool = False
    research_focus_enabled: bool = False
    wisdom_research_effect_enabled: bool = False
    readiness_outbox_pending_backlog_age_seconds: int = 180
    readiness_outbox_lag_seconds: int = 120
    readiness_outbox_failed_messages: int = 10
    readiness_outbox_dead_letter_messages: int = 0

    # Authentication abuse protection (closed alpha defaults)
    auth_rate_limit_window_seconds: int = 60
    auth_rate_limit_register_per_ip: int = 12
    auth_rate_limit_login_per_ip: int = 20
    auth_rate_limit_login_per_account: int = 8
    auth_rate_limit_refresh_per_ip: int = 30
    auth_rate_limit_refresh_per_token: int = 12
    auth_rate_limit_logout_per_ip: int = 40
    auth_rate_limit_block_base_seconds: int = 15
    auth_rate_limit_block_max_seconds: int = 300
    auth_login_lockout_threshold: int = 5
    auth_login_lockout_base_seconds: int = 60
    auth_login_lockout_max_seconds: int = 900
    auth_login_failure_window_seconds: int = 900

    # Database
    database_url: str  # postgresql+asyncpg://...

    # Azure OpenAI — storytelling only
    azure_openai_endpoint: str
    azure_openai_api_key: str
    azure_openai_deployment: str
    azure_openai_api_version: str = "2024-02-01"
    azure_openai_timeout_seconds: float = 15.0

    # Telemetry and log analytics (disabled until live release to cut costs)
    enable_server_telemetry: bool = False
    enable_log_analytics: bool = False

    # Qi engine
    base_qi_per_activity: int = 10
    qi_decay_rate: float = 0.01


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

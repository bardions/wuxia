from enum import Enum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class SimulationSchedulerMode(str, Enum):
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
    simulation_scheduler_mode: SimulationSchedulerMode = SimulationSchedulerMode.LEGACY
    worker_poll_seconds: float = 2.0
    worker_lease_seconds: int = 60
    worker_completion_limit: int = 25
    worker_outbox_stale_seconds: int = 300
    worker_instance_id: str = "wuxia-worker"
    worker_shadow_mode: bool = False

    # Database
    database_url: str  # postgresql+asyncpg://...

    # Azure OpenAI — storytelling only
    azure_openai_endpoint: str
    azure_openai_api_key: str
    azure_openai_deployment: str
    azure_openai_api_version: str = "2024-02-01"

    # Qi engine
    base_qi_per_activity: int = 10
    qi_decay_rate: float = 0.01


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

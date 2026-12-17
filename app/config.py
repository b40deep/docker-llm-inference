"""Server-only application configuration."""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ACTIVE_MODEL_OVERRIDE: str | None = None


class Settings(BaseSettings):
    """Configuration loaded from the repository-root .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_password: str = Field(min_length=1)
    llm_endpoint_url: str = ""
    llm_api_key: str = ""
    llm_provider: str = "openai_compatible"
    llm_model: str = "demo-model"
    session_ttl_seconds: int = Field(default=28_800, gt=0)
    request_timeout_seconds: float = Field(default=30, gt=0, le=120)
    upstream_max_retries: int = Field(default=2, ge=0, le=5)
    max_upload_bytes: int = Field(default=5_242_880, gt=0, le=52_428_800)
    max_document_characters: int = Field(default=100_000, gt=0, le=1_000_000)

    @property
    def upstream_configured(self) -> bool:
        return bool(self.llm_endpoint_url.strip())

    @property
    def uses_azure_openai(self) -> bool:
        return self.llm_provider.strip().lower() in {"azure_openai", "azure_openai_v1"}

    @property
    def uses_azure_openai_v1(self) -> bool:
        return self.llm_provider.strip().lower() == "azure_openai_v1"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if ACTIVE_MODEL_OVERRIDE:
        settings.llm_model = ACTIVE_MODEL_OVERRIDE
    return settings


def set_active_model(model: str) -> None:
    global ACTIVE_MODEL_OVERRIDE
    ACTIVE_MODEL_OVERRIDE = model
    get_settings.cache_clear()


def get_active_model() -> str:
    return ACTIVE_MODEL_OVERRIDE or get_settings().llm_model

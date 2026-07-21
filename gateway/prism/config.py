"""Application configuration.

All settings are read from environment variables (or a local ``.env`` file) via
Pydantic Settings, giving us a single, typed, validated source of truth. No module
should read ``os.environ`` directly — depend on :func:`get_settings` instead.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings.

    Environment variables are prefixed with ``PRISM_`` (e.g. ``PRISM_LOG_LEVEL``).
    """

    model_config = SettingsConfigDict(
        env_prefix="PRISM_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Service -----------------------------------------------------------
    environment: Literal["development", "staging", "production"] = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_json: bool = Field(
        default=True,
        description="Emit structured JSON logs (recommended for production).",
    )

    # --- Persistence -------------------------------------------------------
    database_url: str = Field(
        default="postgresql+asyncpg://prism:prism@localhost:5432/prism",
        description="Async SQLAlchemy DSN for the request/usage ledger.",
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis DSN for caching + distributed rate limiting. "
        "If unreachable, Prism degrades gracefully to in-process backends.",
    )

    # --- Security ----------------------------------------------------------
    master_key: str = Field(
        default="",
        description="Bootstrap admin key. If unset in production the service "
        "refuses to start. Used to mint per-project virtual keys.",
    )
    require_client_key: bool = True

    # --- Caching -----------------------------------------------------------
    cache_enabled: bool = True
    cache_ttl_seconds: int = 3600
    semantic_cache_enabled: bool = False
    semantic_cache_threshold: float = Field(
        default=0.92,
        ge=0.0,
        le=1.0,
        description="Cosine similarity above which a semantic cache hit is served.",
    )

    # --- Rate limiting -----------------------------------------------------
    rate_limit_enabled: bool = True
    rate_limit_rpm: int = Field(default=600, description="Default requests/min per key.")

    # --- Routing -----------------------------------------------------------
    request_timeout_seconds: float = 60.0
    max_retries: int = 2
    fallbacks_enabled: bool = True

    # --- Provider credentials ---------------------------------------------
    # These are optional; a deployment only needs keys for providers it uses.
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    @field_validator("master_key")
    @classmethod
    def _warn_empty_master_key(cls, v: str) -> str:
        # Hard validation of environment/master-key coupling happens in
        # ``validate_runtime`` so that importing settings never raises.
        return v

    def validate_runtime(self) -> None:
        """Fail fast on unsafe production configuration.

        Called once at startup (see :func:`prism.main.create_app`) rather than at
        import time, so tests and tooling can import settings freely.
        """
        if self.environment == "production":
            if self.require_client_key and not self.master_key:
                raise RuntimeError(
                    "PRISM_MASTER_KEY must be set in production when "
                    "PRISM_REQUIRE_CLIENT_KEY is true."
                )
            if self.log_level == "DEBUG":
                raise RuntimeError("Refusing to run with DEBUG logging in production.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton (cached)."""
    return Settings()

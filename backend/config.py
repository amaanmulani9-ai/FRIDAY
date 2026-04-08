from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _BACKEND_DIR.parent
_LEGACY_BRAND = "".join(["J", "A", "R", "V", "I", "S"])


def _legacy_env(name: str) -> str:
    return f"{_LEGACY_BRAND}_{name}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Prefer backend/.env when present, then fall back to repo-root .env.
        env_file=(str(_BACKEND_DIR / ".env"), str(_ROOT_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FRIDAY API"
    environment: str = Field(
        default="development",
        alias="FRIDAY_ENV",
        validation_alias=AliasChoices("FRIDAY_ENV", _legacy_env("ENV")),
    )
    log_level: str = Field(
        default="INFO",
        alias="FRIDAY_LOG_LEVEL",
        validation_alias=AliasChoices("FRIDAY_LOG_LEVEL", _legacy_env("LOG_LEVEL")),
    )
    frontend_origin: str = Field(
        default="http://localhost:3000",
        alias="FRIDAY_FRONTEND_ORIGIN",
        validation_alias=AliasChoices("FRIDAY_FRONTEND_ORIGIN", _legacy_env("FRONTEND_ORIGIN")),
    )
    api_port: int = Field(
        default=8000,
        alias="FRIDAY_API_PORT",
        validation_alias=AliasChoices("FRIDAY_API_PORT", _legacy_env("API_PORT")),
    )
    search_region: str = Field(
        default="in-en",
        alias="FRIDAY_SEARCH_REGION",
        validation_alias=AliasChoices("FRIDAY_SEARCH_REGION", _legacy_env("SEARCH_REGION")),
    )
    search_market: str = Field(
        default="India",
        alias="FRIDAY_SEARCH_MARKET",
        validation_alias=AliasChoices("FRIDAY_SEARCH_MARKET", _legacy_env("SEARCH_MARKET")),
    )

    convex_url: str | None = Field(default=None, alias="CONVEX_URL")
    mongodb_uri: str | None = Field(default=None, alias="MONGODB_URI")
    exa_api_key: str | None = Field(default=None, alias="EXA_API_KEY")
    browser_use_api_key: str | None = Field(default=None, alias="BROWSER_USE_API_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    laminar_api_key: str | None = Field(default=None, alias="LMNR_PROJECT_API_KEY")
    anthropic_api_key: str | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    telegram_bot_token: str | None = Field(default=None, alias="TELEGRAM_BOT_TOKEN")
    hibp_api_key: str | None = Field(default=None, alias="HIBP_API_KEY")
    pimeyes_account_pool: str = Field(default="[]", alias="PIMEYES_ACCOUNT_POOL")
    supermemory_api_key: str | None = Field(default=None, alias="SUPERMEMORY_API_KEY")
    daytona_api_key: str | None = Field(default=None, alias="DAYTONA_API_KEY")
    daytona_api_url: str | None = Field(default=None, alias="DAYTONA_API_URL")
    hud_api_key: str | None = Field(default=None, alias="HUD_API_KEY")
    agentmail_api_key: str | None = Field(default=None, alias="AGENTMAIL_API_KEY")
    pimeyes_email: str | None = Field(default=None, alias="PIMEYES_EMAIL")
    pimeyes_password: str | None = Field(default=None, alias="PIMEYES_PASSWORD")
    sixtyfour_api_key: str | None = Field(default=None, alias="SIXTYFOUR_API_KEY")
    browser_use_profile_id: str | None = Field(default=None, alias="BROWSER_USE_PROFILE_ID")
    op_vault_id: str | None = Field(default=None, alias="OP_VAULT_ID")

    def service_flags(self) -> dict[str, bool]:
        return {
            "convex": bool(self.convex_url),
            "mongodb": bool(self.mongodb_uri),
            "exa": bool(self.exa_api_key),
            "browser_use": bool(self.browser_use_api_key),
            "openai": bool(self.openai_api_key),
            "gemini": bool(self.gemini_api_key),
            "anthropic": bool(self.anthropic_api_key),
            "laminar": bool(self.laminar_api_key),
            "telegram": bool(self.telegram_bot_token),
            "hibp": bool(self.hibp_api_key),
            "pimeyes_pool": self.pimeyes_account_pool not in {"", "[]"},
            "supermemory": bool(self.supermemory_api_key),
            "daytona": bool(self.daytona_api_key),
            "hud": bool(self.hud_api_key),
            "agentmail": bool(self.agentmail_api_key),
            "pimeyes": bool(self.pimeyes_email and self.pimeyes_password),
            "sixtyfour": bool(self.sixtyfour_api_key),
            "browser_use_profile": bool(self.browser_use_profile_id),
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

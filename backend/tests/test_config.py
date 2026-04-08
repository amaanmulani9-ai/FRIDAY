from __future__ import annotations

import os
from unittest.mock import patch

from config import Settings


def _legacy_env(name: str) -> str:
    legacy_brand = "".join(["J", "A", "R", "V", "I", "S"])
    return f"{legacy_brand}_{name}"


def test_settings_defaults() -> None:
    s = Settings()
    assert s.app_name == "FRIDAY API"
    assert s.environment == "development"
    assert s.log_level == "INFO"
    assert s.frontend_origin == "http://localhost:3000"
    assert s.api_port == 8000
    assert s.search_region == "in-en"
    assert s.search_market == "India"


def test_settings_accepts_legacy_brand_env_vars() -> None:
    env = {
        _legacy_env("ENV"): "staging",
        _legacy_env("LOG_LEVEL"): "DEBUG",
        _legacy_env("FRONTEND_ORIGIN"): "http://localhost:3001",
        _legacy_env("API_PORT"): "8100",
        _legacy_env("SEARCH_REGION"): "uk-en",
        _legacy_env("SEARCH_MARKET"): "United Kingdom",
    }
    with patch.dict(os.environ, env, clear=False):
        s = Settings()

    assert s.environment == "staging"
    assert s.log_level == "DEBUG"
    assert s.frontend_origin == "http://localhost:3001"
    assert s.api_port == 8100
    assert s.search_region == "uk-en"
    assert s.search_market == "United Kingdom"


def test_settings_service_flags_all_unconfigured() -> None:
    s = Settings()
    flags = s.service_flags()

    assert isinstance(flags, dict)
    for key, value in flags.items():
        assert value is False, f"{key} should be False without env vars"


def test_settings_service_flags_with_convex_url() -> None:
    with patch.dict(os.environ, {"CONVEX_URL": "https://convex.example.com"}):
        s = Settings()
    flags = s.service_flags()
    assert flags["convex"] is True
    assert flags["mongodb"] is False


def test_settings_service_flags_with_exa_key() -> None:
    with patch.dict(os.environ, {"EXA_API_KEY": "exa-test-key"}):
        s = Settings()
    flags = s.service_flags()
    assert flags["exa"] is True


def test_settings_service_flags_with_all_keys() -> None:
    env = {
        "CONVEX_URL": "https://convex.example.com",
        "MONGODB_URI": "mongodb://localhost:27017",
        "EXA_API_KEY": "exa-key",
        "BROWSER_USE_API_KEY": "bu-key",
        "OPENAI_API_KEY": "sk-key",
        "GEMINI_API_KEY": "gem-key",
        "ANTHROPIC_API_KEY": "anth-key",
        "LMNR_PROJECT_API_KEY": "lam-key",
        "TELEGRAM_BOT_TOKEN": "bot-token",
        "HIBP_API_KEY": "hibp-key",
        "PIMEYES_ACCOUNT_POOL": '[{"email": "a@b.com"}]',
        "SUPERMEMORY_API_KEY": "sm-key",
        "DAYTONA_API_KEY": "daytona-key",
        "HUD_API_KEY": "hud-key",
        "AGENTMAIL_API_KEY": "agentmail-key",
        "PIMEYES_EMAIL": "test@example.com",
        "PIMEYES_PASSWORD": "secret",
        "SIXTYFOUR_API_KEY": "64-key",
        "BROWSER_USE_PROFILE_ID": "profile-id",
    }
    with patch.dict(os.environ, env):
        s = Settings()
    flags = s.service_flags()

    for key, value in flags.items():
        assert value is True, f"{key} should be True when configured"


def test_settings_pimeyes_pool_empty_string_is_unconfigured() -> None:
    with patch.dict(os.environ, {"PIMEYES_ACCOUNT_POOL": ""}):
        s = Settings()
    flags = s.service_flags()
    assert flags["pimeyes_pool"] is False


def test_settings_pimeyes_pool_empty_list_is_unconfigured() -> None:
    s = Settings()
    flags = s.service_flags()
    assert flags["pimeyes_pool"] is False


def test_settings_pimeyes_pool_with_data_is_configured() -> None:
    with patch.dict(os.environ, {"PIMEYES_ACCOUNT_POOL": '[{"email":"test@test.com"}]'}):
        s = Settings()
    flags = s.service_flags()
    assert flags["pimeyes_pool"] is True


def test_settings_service_flags_has_all_expected_keys() -> None:
    s = Settings()
    flags = s.service_flags()
    expected_keys = {
        "convex", "mongodb", "exa", "browser_use", "openai",
        "gemini", "anthropic", "laminar", "telegram", "hibp", "pimeyes_pool",
        "supermemory", "daytona", "hud", "agentmail", "pimeyes",
        "sixtyfour", "browser_use_profile",
    }
    assert set(flags.keys()) == expected_keys

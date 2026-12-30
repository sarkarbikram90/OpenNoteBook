"""OpenNotebook — Unit tests for settings loading edge cases."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_cors_origins_accepts_comma_separated_string(monkeypatch):
    """CORS_ORIGINS as a comma-separated string (as in .env) must not crash parsing."""
    monkeypatch.setenv("CORS_ORIGINS", "https://a.example, https://b.example")
    settings = Settings()
    assert settings.cors_origins == ["https://a.example", "https://b.example"]


def test_cors_origins_defaults_to_localhost():
    settings = Settings()
    assert "http://localhost:5173" in settings.cors_origins


def test_llm_provider_default():
    assert Settings().llm_provider == "ollama"


def test_production_rejects_default_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret_key="change-me-to-a-random-64-char-string",
            minio_secret_key="strong-secret",
        )


def test_production_rejects_short_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret_key="short", minio_secret_key="strong-secret")


def test_production_accepts_strong_secrets():
    settings = Settings(
        app_env="production",
        jwt_secret_key="x" * 64,
        minio_secret_key="strong-secret",
    )
    assert settings.app_env == "production"


def test_development_allows_defaults():
    assert Settings(app_env="development").jwt_secret_key


@pytest.mark.parametrize("env", ["production", "PROD", " prod "])
def test_production_disables_sql_echo(env):
    settings = Settings(
        app_env=env, jwt_secret_key="x" * 64, storage_provider="local", debug=True
    )
    assert not settings.debug


@pytest.mark.parametrize("provider", ["minio", "s3", " MinIO "])
def test_production_rejects_builtin_storage_password(provider):
    with pytest.raises(ValidationError, match="MINIO_SECRET_KEY"):
        Settings(
            app_env="prod", jwt_secret_key="x" * 64,
            storage_provider=provider, minio_secret_key="minioadmin",
        )


def test_settings_errors_do_not_print_credentials():
    sentinel = "sensitive-input-for-test"
    with pytest.raises(ValidationError) as exc:
        Settings(app_env="prod", storage_provider="local", jwt_secret_key=sentinel)
    assert sentinel not in str(exc.value)


def test_development_can_enable_sql_echo():
    assert Settings(app_env="development", debug=True).debug

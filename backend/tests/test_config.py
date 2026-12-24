import pytest
from pydantic import ValidationError

from app.core.config import Settings

VALID_PRODUCTION_SETTINGS = {
    "app_env": "production",
    "app_debug": False,
    "secret_key": "a-strong-production-secret-key-with-more-than-32-characters",
    "secure_cookies": True,
    "frontend_url": "https://app.example.com",
}


def test_production_accepts_secure_configuration() -> None:
    settings = Settings(_env_file=None, **VALID_PRODUCTION_SETTINGS)

    assert settings.app_env == "production"
    assert settings.app_debug is False
    assert settings.secure_cookies is True


def test_production_rejects_default_secret() -> None:
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            _env_file=None,
            **{
                **VALID_PRODUCTION_SETTINGS,
                "secret_key": "documind-development-secret-change-this-value-32chars",
            },
        )


def test_production_rejects_short_secret() -> None:
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            _env_file=None,
            **{**VALID_PRODUCTION_SETTINGS, "secret_key": "too-short"},
        )


def test_production_rejects_debug_mode() -> None:
    with pytest.raises(ValidationError, match="APP_DEBUG"):
        Settings(
            _env_file=None,
            **{**VALID_PRODUCTION_SETTINGS, "app_debug": True},
        )


def test_production_rejects_insecure_cookies() -> None:
    with pytest.raises(ValidationError, match="SECURE_COOKIES"):
        Settings(
            _env_file=None,
            **{**VALID_PRODUCTION_SETTINGS, "secure_cookies": False},
        )


def test_development_allows_local_development_defaults() -> None:
    settings = Settings(
        _env_file=None,
        app_env="development",
        app_debug=True,
        secure_cookies=False,
    )

    assert settings.app_env == "development"
    assert settings.app_debug is True
    assert settings.secure_cookies is False


@pytest.mark.parametrize("frontend_url", [
    "localhost:5173",
    "ftp://localhost:5173",
    "http://localhost:5173/app",
    "http://localhost:5173?next=/app",
    "http://user:pass@localhost:5173",
    "https://app.example.com:not-a-port",
])
def test_frontend_url_must_be_an_origin(frontend_url: str) -> None:
    with pytest.raises(ValidationError, match="FRONTEND_URL"):
        Settings(_env_file=None, frontend_url=frontend_url)


def test_production_requires_https_frontend_url() -> None:
    with pytest.raises(ValidationError, match="HTTPS"):
        Settings(
            _env_file=None,
            **{**VALID_PRODUCTION_SETTINGS, "frontend_url": "http://localhost:5173"},
        )

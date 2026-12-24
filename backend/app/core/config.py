from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration loaded from environment variables."""

    app_name: str = Field(default="DocuMind AI", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_debug: bool = Field(default=True, alias="APP_DEBUG")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    secret_key: str = Field(
        default="documind-development-secret-change-this-value-32chars",
        alias="SECRET_KEY",
    )
    frontend_url: str = Field(default="http://localhost:5173", alias="FRONTEND_URL")
    backend_host: str = Field(default="0.0.0.0", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    database_url: str = Field(
        default="sqlite+aiosqlite:///./documind.db",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    chroma_host: str = Field(default="localhost", alias="CHROMA_HOST")
    chroma_port: int = Field(default=8001, alias="CHROMA_PORT")
    chroma_persist_directory: str = Field(
        default="./.chroma",
        alias="CHROMA_PERSIST_DIRECTORY",
    )
    storage_backend: str = Field(default="local", alias="STORAGE_BACKEND")
    storage_directory: str = Field(default="./storage", alias="STORAGE_DIRECTORY")
    max_upload_size_mb: int = Field(default=50, alias="MAX_UPLOAD_SIZE_MB")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(
        default="gemini-3.5-flash-lite",
        alias="GEMINI_MODEL",
    )
    access_token_minutes: int = Field(default=15, alias="ACCESS_TOKEN_MINUTES")
    refresh_token_days: int = Field(default=30, alias="REFRESH_TOKEN_DAYS")
    refresh_cookie_name: str = Field(
        default="documind_refresh",
        alias="REFRESH_COOKIE_NAME",
    )
    secure_cookies: bool = Field(default=False, alias="SECURE_COOKIES")
    allowed_file_extensions: str = Field(
        default="pdf,docx,txt,pptx,csv,xlsx,jpg,jpeg,png",
        alias="ALLOWED_FILE_EXTENSIONS",
    )
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="EMBEDDING_MODEL",
    )
    embedding_batch_size: int = Field(default=32, alias="EMBEDDING_BATCH_SIZE")
    chroma_collection_name: str = Field(
        default="documind_chunks",
        alias="CHROMA_COLLECTION_NAME",
    )
    rate_limit_per_minute: int = Field(default=120, alias="RATE_LIMIT_PER_MINUTE")

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Reject insecure settings when running in production."""

        try:
            frontend = urlsplit(self.frontend_url)
            # Accessing port validates malformed values such as :not-a-port.
            _ = frontend.port
        except ValueError:
            raise ValueError(
                "FRONTEND_URL must be a valid http:// or https:// origin."
            ) from None

        if (
            frontend.scheme.lower() not in {"http", "https"}
            or not frontend.hostname
            or frontend.path
            or frontend.query
            or frontend.fragment
            or frontend.username
            or frontend.password
        ):
            raise ValueError(
                "FRONTEND_URL must be a valid http:// or https:// origin "
                "without a path, query, fragment, or credentials."
            )

        if self.app_env.strip().lower() != "production":
            return self

        if frontend.scheme.lower() != "https":
            raise ValueError("Production FRONTEND_URL must use HTTPS.")

        secret = self.secret_key.strip()

        insecure_secrets = {
            "documind-development-secret-change-this-value-32chars",
            "replace-with-a-long-random-development-secret",
            "change-me",
            "your-secret-key",
            "your-secret",
            "secret",
        }

        if len(secret) < 32 or secret.lower() in insecure_secrets:
            raise ValueError(
                "Production requires a SECRET_KEY of at least 32 characters "
                "that is not a development placeholder."
            )

        if self.app_debug:
            raise ValueError("APP_DEBUG must be false in production.")

        if not self.secure_cookies:
            raise ValueError("SECURE_COOKIES must be true in production.")

        return self

    @property
    def allowed_extensions(self) -> set[str]:
        return {
            extension.strip().lower()
            for extension in self.allowed_file_extensions.split(",")
            if extension.strip()
        }

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

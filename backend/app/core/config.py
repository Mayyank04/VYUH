"""Environment configuration settings for VYUH Backend."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment override support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "VYUH Unified Threat Intelligence Platform"
    VERSION: str = "0.2.0"
    ENVIRONMENT: str = Field(default="development", description="Current deployment environment")
    LOG_LEVEL: str = Field(default="INFO", description="Application log level")

    # Network & Server
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Database
    DATABASE_URL: str = (
        "postgresql+asyncpg://vyuh_admin:vyuh_secure_dev_password@localhost:5432/vyuh_threat_intel"
    )

    # Session & Cookie Security
    SECRET_KEY: str = "dev-secret-key-change-in-production-vyuh-cybersecurity-platform"
    SESSION_COOKIE_NAME: str = "vyuh_session"
    SESSION_LIFETIME_SECONDS: int = 86400 * 7  # 7 days
    CSRF_COOKIE_NAME: str = "vyuh_csrf"
    SESSION_COOKIE_SAMESITE: str = "lax"

    @property
    def session_cookie_secure(self) -> bool:
        """Enforces Secure cookie flag strictly in production environments."""
        return self.ENVIRONMENT.lower() == "production"

    # Password Hashing (Argon2id default params)
    ARGON2_TIME_COST: int = 3
    ARGON2_MEMORY_COST: int = 65536  # 64 MB
    ARGON2_PARALLELISM: int = 4

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 120
    AUTH_RATE_LIMIT_PER_MINUTE: int = 15


settings = Settings()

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
    VERSION: str = "0.1.0"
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

    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production-vyuh-cybersecurity-platform"
    RATE_LIMIT_PER_MINUTE: int = 120


settings = Settings()

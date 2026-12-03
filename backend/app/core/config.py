"""Environment configuration settings for VYUH Backend."""

from pydantic import Field, model_validator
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

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        """Prevents accidental deployment in production with the default development SECRET_KEY."""
        if (
            self.ENVIRONMENT.lower() == "production"
            and self.SECRET_KEY == "dev-secret-key-change-in-production-vyuh-cybersecurity-platform"
        ):
            raise ValueError("SECRET_KEY must be overridden in production environments.")
        return self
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

    # Evidence Vault Settings (Phase 5)
    EVIDENCE_STORAGE_PATH: str = Field(
        default="data/evidence", description="Base private directory for encrypted evidence vault"
    )
    EVIDENCE_ENCRYPTION_KEY: str = Field(
        default="", description="Base64 32-byte key for AES-256-GCM encryption at rest"
    )
    EVIDENCE_MAX_FILE_SIZE_BYTES: int = Field(
        default=10 * 1024 * 1024, description="Max single file size: 10 MB"
    )
    EVIDENCE_MAX_BATCH_FILES: int = Field(
        default=5, description="Max files per upload batch"
    )
    EVIDENCE_MAX_PER_INCIDENT: int = Field(
        default=25, description="Max evidence items per incident report"
    )
    EVIDENCE_MAX_STORAGE_PER_USER_BYTES: int = Field(
        default=100 * 1024 * 1024, description="Max storage quota per citizen user: 100 MB"
    )

    # External Intelligence Integrations (Phase 9 - Disabled by default, Opt-in only)
    EXTERNAL_INTEL_ENABLED: bool = Field(
        default=False, description="Global opt-in toggle for external intelligence lookups"
    )
    URLHAUS_AUTH_KEY: str = Field(
        default="", description="abuse.ch URLhaus Community Auth-Key (optional)"
    )
    THREATFOX_AUTH_KEY: str = Field(
        default="", description="abuse.ch ThreatFox Community Auth-Key (optional)"
    )
    ABUSEIPDB_API_KEY: str = Field(
        default="", description="AbuseIPDB v2 API Key (optional, 1000 checks/day free)"
    )
    INTEL_HTTP_TIMEOUT_SECONDS: float = Field(
        default=10.0, description="Strict connect/read timeout for external intelligence calls"
    )
    INTEL_MAX_RESPONSE_BYTES: int = Field(
        default=1024 * 1024, description="Max external response payload size: 1 MB"
    )


settings = Settings()

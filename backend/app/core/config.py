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
    def validate_production_config(self) -> "Settings":
        """Enforces strict security and persistence invariants in production."""
        if self.ENVIRONMENT.lower() == "production":
            if self.SECRET_KEY == "dev-secret-key-change-in-production-vyuh-cybersecurity-platform":
                raise ValueError("SECRET_KEY must be overridden in production environments.")
            if self.DATABASE_URL.strip().lower().startswith("sqlite"):
                raise ValueError("SQLite is not permitted in production; configure PostgreSQL DATABASE_URL.")
            if "*" in self.BACKEND_CORS_ORIGINS:
                raise ValueError("Wildcard CORS origin '*' is prohibited when credentials are enabled.")
            if not self.EVIDENCE_ENCRYPTION_KEY.strip():
                raise ValueError("EVIDENCE_ENCRYPTION_KEY must be explicitly set in production.")
            if self.EVIDENCE_STORAGE_BACKEND.lower() == "s3" and not self.EVIDENCE_S3_BUCKET.strip():
                raise ValueError("EVIDENCE_S3_BUCKET is required when EVIDENCE_STORAGE_BACKEND=s3.")
        return self
    SESSION_COOKIE_NAME: str = "vyuh_session"
    SESSION_LIFETIME_SECONDS: int = 86400 * 7  # 7 days
    CSRF_COOKIE_NAME: str = "vyuh_csrf"
    SESSION_COOKIE_SAMESITE: str = "lax"
    SESSION_COOKIE_DOMAIN: str | None = None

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
    SCANNER_RATE_LIMIT_PER_MINUTE: int = 60
    UPLOAD_RATE_LIMIT_PER_MINUTE: int = 30
    TRUST_PROXY_HEADERS: bool = Field(
        default=False,
        description="Trust X-Forwarded-For only when deployed behind a trusted reverse proxy",
    )
    RATE_LIMIT_REDIS_URL: str = Field(
        default="", description="Optional Redis URL for shared multi-worker rate limiting"
    )

    # Evidence Vault Settings (Phase 5 + Production Object Storage)
    EVIDENCE_STORAGE_BACKEND: str = Field(
        default="local", description="Storage adapter: 'local' (dev/test) or 's3' (durable object storage)"
    )
    EVIDENCE_STORAGE_PATH: str = Field(
        default="data/evidence", description="Base private directory for local encrypted evidence vault"
    )
    EVIDENCE_S3_BUCKET: str = Field(default="", description="S3-compatible bucket name for durable evidence")
    EVIDENCE_S3_REGION: str = Field(default="ap-south-1", description="S3 region")
    EVIDENCE_S3_ENDPOINT_URL: str = Field(
        default="", description="Optional custom S3-compatible endpoint URL (e.g. Cloudflare R2 / MinIO)"
    )
    EVIDENCE_S3_ACCESS_KEY_ID: str = Field(default="", description="S3 access key ID")
    EVIDENCE_S3_SECRET_ACCESS_KEY: str = Field(default="", description="S3 secret access key")
    EVIDENCE_S3_PREFIX: str = Field(default="vyuh-evidence/", description="Object key prefix inside bucket")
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

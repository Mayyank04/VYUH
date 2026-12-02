"""Base Adapter Contract and Normalized Intelligence Result Types for VYUH Phase 9."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.models.enums import IntelIndicatorType, IntelProviderStatus, IntelVerdict


class ProviderLookupError(Exception):
    """Structured error raised by an external intelligence provider adapter."""

    def __init__(
        self,
        code: str,
        message: str,
        provider_id: str,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.provider_id = provider_id
        self.retryable = retryable


@dataclass(frozen=True)
class ProviderMetadata:
    """Static and runtime metadata describing an external intelligence provider."""

    provider_id: str
    provider_name: str
    api_version: str
    official_docs_url: str
    allowed_hosts: tuple[str, ...]
    supported_indicator_types: tuple[IntelIndicatorType, ...]
    requires_api_key: bool
    free_tier_summary: str
    rate_limit_summary: str
    cache_ttl_seconds: int
    privacy_disclosure: str
    attribution_notice: str
    limitations_notice: str


@dataclass
class NormalizedIntelResult:
    """Normalized external intelligence output across all VYUH adapters."""

    provider_id: str
    provider_name: str
    provider_version: str
    indicator_type: str
    canonical_indicator: str
    defanged_indicator: str
    verdict: IntelVerdict
    provider_verdict_raw: str
    confidence: float
    threat_categories: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    source_reference: str | None = None
    source_url: str | None = None
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    report_count: int | None = None
    ttl_seconds: int = 3600
    lookup_timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    provider_timestamp: datetime | None = None
    data_freshness: str = "live"
    result_status: str = "success"
    error_message: str | None = None
    attribution: str = ""
    limitations: str = ""
    raw_summary: dict[str, Any] = field(default_factory=dict)


class ExternalIntelProvider(ABC):
    """Abstract base contract that every external intelligence adapter must implement."""

    @property
    @abstractmethod
    def metadata(self) -> ProviderMetadata:
        """Returns immutable provider metadata and terms."""

    @abstractmethod
    def is_configured(self) -> bool:
        """Returns True if required API credentials are present in local environment."""

    def get_status(self, globally_enabled: bool, provider_enabled: bool) -> IntelProviderStatus:
        """Computes the operational status of this provider."""
        if not self.is_configured():
            return IntelProviderStatus.NOT_CONFIGURED
        if not globally_enabled or not provider_enabled:
            return IntelProviderStatus.DISABLED
        return IntelProviderStatus.CONFIGURED

    def supports_indicator(self, indicator_type: IntelIndicatorType) -> bool:
        """Checks whether this adapter supports the given indicator type."""
        return indicator_type in self.metadata.supported_indicator_types

    @abstractmethod
    async def lookup(
        self,
        indicator_type: IntelIndicatorType,
        canonical_indicator: str,
        defanged_indicator: str,
    ) -> NormalizedIntelResult:
        """Performs an authenticated HTTPS lookup and returns a NormalizedIntelResult."""

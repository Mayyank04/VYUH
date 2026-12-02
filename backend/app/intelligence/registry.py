"""External Intelligence Provider Registry for VYUH Phase 9."""

from app.intelligence.base import ExternalIntelProvider
from app.intelligence.providers.abuseipdb import AbuseIPDBProvider
from app.intelligence.providers.threatfox import ThreatFoxProvider
from app.intelligence.providers.urlhaus import URLhausProvider


class ProviderRegistry:
    """Central registry of allowlisted external intelligence adapters."""

    def __init__(self) -> None:
        self._providers: dict[str, ExternalIntelProvider] = {
            "urlhaus": URLhausProvider(),
            "threatfox": ThreatFoxProvider(),
            "abuseipdb": AbuseIPDBProvider(),
        }

    def list_providers(self) -> list[ExternalIntelProvider]:
        return list(self._providers.values())

    def get(self, provider_id: str) -> ExternalIntelProvider | None:
        return self._providers.get(provider_id)

    def register(self, provider: ExternalIntelProvider) -> None:
        """Allows dependency injection of mock providers in automated tests."""
        self._providers[provider.metadata.provider_id] = provider


provider_registry = ProviderRegistry()

"""AbuseIPDB v2 External Threat Intelligence Adapter."""

from datetime import UTC, datetime

import httpx

from app.core.config import settings
from app.intelligence.base import (
    ExternalIntelProvider,
    NormalizedIntelResult,
    ProviderLookupError,
    ProviderMetadata,
)
from app.intelligence.http_client import SecureIntelHttpClient
from app.models.enums import IntelIndicatorType, IntelVerdict


class AbuseIPDBProvider(ExternalIntelProvider):
    """Adapter for AbuseIPDB API v2 (/api/v2/check)."""

    API_URL = "https://api.abuseipdb.com/api/v2/check"

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        self._http_client = http_client

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_id="abuseipdb",
            provider_name="AbuseIPDB",
            api_version="v2",
            official_docs_url="https://docs.abuseipdb.com/",
            allowed_hosts=("api.abuseipdb.com",),
            supported_indicator_types=(IntelIndicatorType.IPV4, IntelIndicatorType.IPV6),
            requires_api_key=True,
            free_tier_summary="Free Individual Account: 1,000 IP check requests per day.",
            rate_limit_summary="1,000 checks/day on free plan; HTTPS + JSON only.",
            cache_ttl_seconds=21600,
            privacy_disclosure="Queried IP address is sent to AbuseIPDB and counted against your API quota.",
            attribution_notice="IP reputation data from AbuseIPDB (https://www.abuseipdb.com/).",
            limitations_notice="Shared cloud/NAT/CDN IPs may have abuse reports unrelated to a specific incident; high score is not proof of guilt.",
        )

    def is_configured(self) -> bool:
        return bool(settings.ABUSEIPDB_API_KEY.strip())

    async def lookup(
        self,
        indicator_type: IntelIndicatorType,
        canonical_indicator: str,
        defanged_indicator: str,
    ) -> NormalizedIntelResult:
        if not self.supports_indicator(indicator_type):
            raise ProviderLookupError(
                code="unsupported_indicator",
                message=f"AbuseIPDB does not support {indicator_type.value}.",
                provider_id="abuseipdb",
            )
        if not self.is_configured():
            raise ProviderLookupError(
                code="not_configured",
                message="ABUSEIPDB_API_KEY is not configured.",
                provider_id="abuseipdb",
            )

        payload = await SecureIntelHttpClient.request_json(
            provider_id="abuseipdb",
            method="GET",
            url=self.API_URL,
            headers={"Key": settings.ABUSEIPDB_API_KEY.strip()},
            params={"ipAddress": canonical_indicator, "maxAgeInDays": "90"},
            client=self._http_client,
        )

        data = payload.get("data")
        if not isinstance(data, dict):
            raise ProviderLookupError(
                code="unexpected_schema",
                message="AbuseIPDB response missing 'data' object.",
                provider_id="abuseipdb",
            )

        score = int(data.get("abuseConfidenceScore") or 0)
        total_reports = int(data.get("totalReports") or 0)
        isp = str(data.get("isp") or "")
        usage_type = str(data.get("usageType") or "")

        if score >= 75:
            verdict = IntelVerdict.MALICIOUS
        elif score >= 25 or total_reports >= 3:
            verdict = IntelVerdict.SUSPICIOUS
        elif total_reports == 0:
            verdict = IntelVerdict.BENIGN_OR_NO_THREAT_FOUND
        else:
            verdict = IntelVerdict.UNKNOWN

        last_rep_dt = None
        if data.get("lastReportedAt"):
            try:
                last_rep_dt = datetime.fromisoformat(
                    str(data["lastReportedAt"]).replace("Z", "+00:00")
                ).astimezone(UTC)
            except ValueError:
                last_rep_dt = None

        tags = [t for t in (usage_type, data.get("countryCode")) if t]
        return NormalizedIntelResult(
            provider_id=self.metadata.provider_id,
            provider_name=self.metadata.provider_name,
            provider_version=self.metadata.api_version,
            indicator_type=indicator_type.value,
            canonical_indicator=canonical_indicator,
            defanged_indicator=defanged_indicator,
            verdict=verdict,
            provider_verdict_raw=f"abuseConfidenceScore={score}%, totalReports={total_reports}",
            confidence=round(max(0.2, min(0.95, score / 100.0 if score > 0 else 0.4)), 2),
            threat_categories=["ip_abuse"] if total_reports > 0 else [],
            tags=[str(t) for t in tags],
            source_reference=canonical_indicator,
            source_url=f"https://www.abuseipdb.com/check/{canonical_indicator}",
            last_seen_at=last_rep_dt,
            report_count=total_reports,
            ttl_seconds=self.metadata.cache_ttl_seconds,
            attribution=self.metadata.attribution_notice,
            limitations=self.metadata.limitations_notice,
            raw_summary={
                "abuseConfidenceScore": score,
                "totalReports": total_reports,
                "isp": isp,
                "usageType": usage_type,
                "isWhitelisted": bool(data.get("isWhitelisted")),
            },
        )

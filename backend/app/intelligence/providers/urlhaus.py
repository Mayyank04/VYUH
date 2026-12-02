"""URLhaus (abuse.ch) External Threat Intelligence Adapter."""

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


def _parse_abuse_dt(val: str | None) -> datetime | None:
    if not val:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S UTC", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(val.strip(), fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


class URLhausProvider(ExternalIntelProvider):
    """Adapter for abuse.ch URLhaus Community API v1."""

    BASE_URL = "https://urlhaus-api.abuse.ch/v1"

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        self._http_client = http_client

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_id="urlhaus",
            provider_name="URLhaus (abuse.ch)",
            api_version="v1",
            official_docs_url="https://urlhaus-api.abuse.ch/",
            allowed_hosts=("urlhaus-api.abuse.ch",),
            supported_indicator_types=(
                IntelIndicatorType.URL,
                IntelIndicatorType.DOMAIN,
                IntelIndicatorType.MD5,
                IntelIndicatorType.SHA256,
            ),
            requires_api_key=True,
            free_tier_summary="Free Community API with Auth-Key from auth.abuse.ch (non-commercial / research).",
            rate_limit_summary="Fair-use policy (recommended <= 10 req/s; dumps refresh every 5 min).",
            cache_ttl_seconds=3600,
            privacy_disclosure="Queried URLs, domains, or file hashes are transmitted to abuse.ch and may be logged.",
            attribution_notice="Data courtesy of abuse.ch URLhaus (https://urlhaus.abuse.ch/).",
            limitations_notice="URLhaus focuses on malware distribution URLs; 'no_results' does not mean a target is safe or benign.",
        )

    def is_configured(self) -> bool:
        return bool(settings.URLHAUS_AUTH_KEY.strip())

    async def lookup(
        self,
        indicator_type: IntelIndicatorType,
        canonical_indicator: str,
        defanged_indicator: str,
    ) -> NormalizedIntelResult:
        if not self.supports_indicator(indicator_type):
            raise ProviderLookupError(
                code="unsupported_indicator",
                message=f"URLhaus does not support {indicator_type.value}.",
                provider_id="urlhaus",
            )
        if not self.is_configured():
            raise ProviderLookupError(
                code="not_configured",
                message="URLHAUS_AUTH_KEY is not configured.",
                provider_id="urlhaus",
            )

        headers = {"Auth-Key": settings.URLHAUS_AUTH_KEY.strip()}

        if indicator_type == IntelIndicatorType.URL:
            url = f"{self.BASE_URL}/url/"
            form_data = {"url": canonical_indicator}
        elif indicator_type == IntelIndicatorType.DOMAIN:
            url = f"{self.BASE_URL}/host/"
            form_data = {"host": canonical_indicator}
        elif indicator_type == IntelIndicatorType.MD5:
            url = f"{self.BASE_URL}/payload/"
            form_data = {"md5_hash": canonical_indicator}
        else:
            url = f"{self.BASE_URL}/payload/"
            form_data = {"sha256_hash": canonical_indicator}

        payload = await SecureIntelHttpClient.request_json(
            provider_id="urlhaus",
            method="POST",
            url=url,
            headers=headers,
            data=form_data,
            client=self._http_client,
        )

        q_status = str(payload.get("query_status", "")).lower()
        if q_status in ("no_results", ""):
            return NormalizedIntelResult(
                provider_id=self.metadata.provider_id,
                provider_name=self.metadata.provider_name,
                provider_version=self.metadata.api_version,
                indicator_type=indicator_type.value,
                canonical_indicator=canonical_indicator,
                defanged_indicator=defanged_indicator,
                verdict=IntelVerdict.UNKNOWN,
                provider_verdict_raw=q_status or "no_results",
                confidence=0.2,
                ttl_seconds=self.metadata.cache_ttl_seconds,
                attribution=self.metadata.attribution_notice,
                limitations=self.metadata.limitations_notice,
                raw_summary={"query_status": q_status},
            )

        if q_status != "ok":
            raise ProviderLookupError(
                code="unexpected_schema",
                message=f"URLhaus returned query_status='{q_status}'.",
                provider_id="urlhaus",
            )

        tags = [str(t) for t in (payload.get("tags") or []) if t]
        threat = str(payload.get("threat") or "")
        url_status = str(payload.get("url_status") or "").lower()
        first_seen = _parse_abuse_dt(payload.get("date_added") or payload.get("firstseen"))
        last_seen = _parse_abuse_dt(payload.get("last_online") or payload.get("lastseen"))
        ref_url = payload.get("urlhaus_reference")
        url_count = payload.get("url_count")

        verdict = IntelVerdict.MALICIOUS
        if url_status == "offline" and not tags and not threat:
            verdict = IntelVerdict.SUSPICIOUS

        categories = [threat] if threat else ["malware_distribution"]
        return NormalizedIntelResult(
            provider_id=self.metadata.provider_id,
            provider_name=self.metadata.provider_name,
            provider_version=self.metadata.api_version,
            indicator_type=indicator_type.value,
            canonical_indicator=canonical_indicator,
            defanged_indicator=defanged_indicator,
            verdict=verdict,
            provider_verdict_raw=f"ok ({url_status or threat or 'listed'})",
            confidence=0.85 if url_status == "online" else 0.70,
            threat_categories=categories,
            tags=tags[:15],
            source_reference=str(payload.get("id") or ref_url or ""),
            source_url=str(ref_url) if ref_url else None,
            first_seen_at=first_seen,
            last_seen_at=last_seen,
            report_count=int(url_count) if isinstance(url_count, int) else 1,
            ttl_seconds=self.metadata.cache_ttl_seconds,
            attribution=self.metadata.attribution_notice,
            limitations=self.metadata.limitations_notice,
            raw_summary={
                "query_status": q_status,
                "url_status": url_status,
                "threat": threat,
                "tags": tags[:10],
            },
        )

"""ThreatFox (abuse.ch) External Threat Intelligence Adapter."""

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


def _parse_tf_dt(val: str | None) -> datetime | None:
    if not val:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S UTC", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(val.strip(), fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


class ThreatFoxProvider(ExternalIntelProvider):
    """Adapter for abuse.ch ThreatFox Community API v1."""

    API_URL = "https://threatfox-api.abuse.ch/api/v1/"

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        self._http_client = http_client

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_id="threatfox",
            provider_name="ThreatFox (abuse.ch)",
            api_version="v1",
            official_docs_url="https://threatfox.abuse.ch/api/",
            allowed_hosts=("threatfox-api.abuse.ch",),
            supported_indicator_types=(
                IntelIndicatorType.URL,
                IntelIndicatorType.DOMAIN,
                IntelIndicatorType.IPV4,
                IntelIndicatorType.IPV6,
                IntelIndicatorType.MD5,
                IntelIndicatorType.SHA256,
            ),
            requires_api_key=True,
            free_tier_summary="Free Community API with Auth-Key from auth.abuse.ch (non-commercial defense/research).",
            rate_limit_summary="Fair-use policy; IOCs older than 6 months expire automatically.",
            cache_ttl_seconds=7200,
            privacy_disclosure="Queried IOCs are transmitted to abuse.ch ThreatFox and may be logged.",
            attribution_notice="Data courtesy of abuse.ch ThreatFox (https://threatfox.abuse.ch/).",
            limitations_notice="ThreatFox expires IOCs after 6 months; absence of a match is not proof of safety.",
        )

    def is_configured(self) -> bool:
        return bool(settings.THREATFOX_AUTH_KEY.strip())

    async def lookup(
        self,
        indicator_type: IntelIndicatorType,
        canonical_indicator: str,
        defanged_indicator: str,
    ) -> NormalizedIntelResult:
        if not self.supports_indicator(indicator_type):
            raise ProviderLookupError(
                code="unsupported_indicator",
                message=f"ThreatFox does not support {indicator_type.value}.",
                provider_id="threatfox",
            )
        if not self.is_configured():
            raise ProviderLookupError(
                code="not_configured",
                message="THREATFOX_AUTH_KEY is not configured.",
                provider_id="threatfox",
            )

        headers = {"Auth-Key": settings.THREATFOX_AUTH_KEY.strip()}
        if indicator_type in (IntelIndicatorType.MD5, IntelIndicatorType.SHA256):
            body = {"query": "search_hash", "hash": canonical_indicator}
        else:
            body = {"query": "search_ioc", "search_term": canonical_indicator}

        payload = await SecureIntelHttpClient.request_json(
            provider_id="threatfox",
            method="POST",
            url=self.API_URL,
            headers=headers,
            json_body=body,
            client=self._http_client,
        )

        q_status = str(payload.get("query_status", "")).lower()
        data = payload.get("data")

        if q_status == "no_result" or not data:
            return NormalizedIntelResult(
                provider_id=self.metadata.provider_id,
                provider_name=self.metadata.provider_name,
                provider_version=self.metadata.api_version,
                indicator_type=indicator_type.value,
                canonical_indicator=canonical_indicator,
                defanged_indicator=defanged_indicator,
                verdict=IntelVerdict.UNKNOWN,
                provider_verdict_raw=q_status or "no_result",
                confidence=0.2,
                ttl_seconds=self.metadata.cache_ttl_seconds,
                attribution=self.metadata.attribution_notice,
                limitations=self.metadata.limitations_notice,
                raw_summary={"query_status": q_status},
            )

        if q_status != "ok" or not isinstance(data, list):
            raise ProviderLookupError(
                code="unexpected_schema",
                message=f"ThreatFox returned unexpected status '{q_status}'.",
                provider_id="threatfox",
            )

        first = data[0]
        conf_raw = float(first.get("confidence_level") or 50)
        conf_norm = round(max(0.1, min(1.0, conf_raw / 100.0)), 2)
        verdict = IntelVerdict.MALICIOUS if conf_raw >= 50 else IntelVerdict.SUSPICIOUS

        tags: list[str] = []
        categories: list[str] = []
        for item in data[:5]:
            if item.get("threat_type"):
                categories.append(str(item["threat_type"]))
            if item.get("malware_printable"):
                tags.append(str(item["malware_printable"]))
            for t in item.get("tags") or []:
                if t:
                    tags.append(str(t))

        ioc_id = str(first.get("id") or "")
        return NormalizedIntelResult(
            provider_id=self.metadata.provider_id,
            provider_name=self.metadata.provider_name,
            provider_version=self.metadata.api_version,
            indicator_type=indicator_type.value,
            canonical_indicator=canonical_indicator,
            defanged_indicator=defanged_indicator,
            verdict=verdict,
            provider_verdict_raw=f"ok (confidence={conf_raw})",
            confidence=conf_norm,
            threat_categories=list(dict.fromkeys(categories))[:10],
            tags=list(dict.fromkeys(tags))[:15],
            source_reference=ioc_id,
            source_url=f"https://threatfox.abuse.ch/ioc/{ioc_id}/" if ioc_id else None,
            first_seen_at=_parse_tf_dt(first.get("first_seen")),
            last_seen_at=_parse_tf_dt(first.get("last_seen")),
            report_count=len(data),
            ttl_seconds=self.metadata.cache_ttl_seconds,
            attribution=self.metadata.attribution_notice,
            limitations=self.metadata.limitations_notice,
            raw_summary={
                "query_status": q_status,
                "match_count": len(data),
                "confidence_level": conf_raw,
                "malware": first.get("malware_printable"),
            },
        )

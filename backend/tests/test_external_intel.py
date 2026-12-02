"""Comprehensive Security, Privacy, Adapter, Cache & RBAC Tests for VYUH Phase 9."""


import httpx
import pytest
import sqlalchemy as sa
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.intelligence.base import ProviderLookupError
from app.intelligence.http_client import SecureIntelHttpClient
from app.intelligence.privacy import IndicatorPrivacyValidator
from app.intelligence.providers.abuseipdb import AbuseIPDBProvider
from app.intelligence.providers.threatfox import ThreatFoxProvider
from app.intelligence.providers.urlhaus import URLhausProvider
from app.intelligence.registry import provider_registry
from app.models.enums import EntityType, IntelIndicatorType, IntelVerdict, ObservationSourceType, UserRole
from app.models.threatgraph import EntityObservation, GraphEntity
from app.models.user import User
from app.services.security import hash_password
from app.services.session_service import create_user_session


async def _create_user_and_token(db: AsyncSession, email: str, role: UserRole) -> tuple[User, str]:
    user = User(
        email=email,
        normalized_email=email.lower(),
        password_hash=hash_password("TestPass123!"),
        display_name=email.split("@")[0],
        role=role.value,
    )
    db.add(user)
    await db.flush()
    _, raw_token = await create_user_session(db, user.id, ip_address="127.0.0.1", user_agent="pytest")
    await db.commit()
    return user, raw_token


def test_privacy_validator_blocks_sensitive_and_private_indicators():
    """Verify credentials, OTPs, PII, private IPs, and internal hosts are strictly blocked."""
    # Private & loopback IPs
    for ip in ("127.0.0.1", "10.0.0.5", "192.168.1.1", "172.16.0.1"):
        res = IndicatorPrivacyValidator.validate(IntelIndicatorType.IPV4, ip)
        assert not res.is_allowed

    # Internal hostnames
    for dom in ("localhost", "portal.internal", "files.corp", "printer.local"):
        res = IndicatorPrivacyValidator.validate(IntelIndicatorType.DOMAIN, dom)
        assert not res.is_allowed

    # Secrets & PII
    assert not IndicatorPrivacyValidator.validate(IntelIndicatorType.URL, "https://evil.com/?otp=123456").is_allowed or IndicatorPrivacyValidator.validate(IntelIndicatorType.URL, "https://evil.com/?otp=123456").was_transformed
    assert not IndicatorPrivacyValidator.validate(IntelIndicatorType.DOMAIN, "victim@gmail.com").is_allowed
    assert not IndicatorPrivacyValidator.validate(IntelIndicatorType.URL, "https://evil.com/user/victim@gmail.com").is_allowed
    assert not IndicatorPrivacyValidator.validate(IntelIndicatorType.DOMAIN, "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abc").is_allowed

    # URL transformation strips credentials and sensitive query params explicitly
    url_res = IndicatorPrivacyValidator.validate(
        IntelIndicatorType.URL,
        "https://alice:secretpass@phish.xyz/login?token=abc123&page=home#frag",
    )
    assert url_res.is_allowed
    assert url_res.was_transformed
    assert "alice" not in url_res.sanitized_indicator
    assert "secretpass" not in url_res.sanitized_indicator
    assert "token=" not in url_res.sanitized_indicator
    assert "page=home" in url_res.sanitized_indicator
    assert "hxxps://" in url_res.sanitized_defanged


@pytest.mark.asyncio
async def test_secure_http_client_ssrf_and_error_guards():
    """Verify HTTPS-only, host allowlist, redirect blocking, and status classification."""
    # Non-HTTPS blocked
    with pytest.raises(ProviderLookupError) as exc1:
        await SecureIntelHttpClient.request_json(
            provider_id="urlhaus",
            method="GET",
            url="http://urlhaus-api.abuse.ch/v1/",
        )
    assert exc1.value.code == "insecure_scheme"

    # Non-allowlisted host (SSRF) blocked
    with pytest.raises(ProviderLookupError) as exc2:
        await SecureIntelHttpClient.request_json(
            provider_id="urlhaus",
            method="GET",
            url="https://169.254.169.254/latest/meta-data/",
        )
    assert exc2.value.code == "host_not_allowlisted"

    # Redirect blocked
    redirect_transport = httpx.MockTransport(
        lambda req: httpx.Response(302, headers={"Location": "https://evil.com"})
    )
    async with httpx.AsyncClient(transport=redirect_transport) as mc:
        with pytest.raises(ProviderLookupError) as exc3:
            await SecureIntelHttpClient.request_json(
                provider_id="urlhaus",
                method="POST",
                url="https://urlhaus-api.abuse.ch/v1/url/",
                client=mc,
            )
        assert exc3.value.code == "redirect_blocked"

    # Rate limit 429 classified
    rl_transport = httpx.MockTransport(lambda req: httpx.Response(429, json={"error": "rate limit"}))
    async with httpx.AsyncClient(transport=rl_transport) as mc:
        with pytest.raises(ProviderLookupError) as exc4:
            await SecureIntelHttpClient.request_json(
                provider_id="abuseipdb",
                method="GET",
                url="https://api.abuseipdb.com/api/v2/check",
                client=mc,
            )
        assert exc4.value.code == "rate_limited"


@pytest.mark.asyncio
async def test_mocked_provider_adapters_normalization(monkeypatch):
    """Verify URLhaus, ThreatFox, and AbuseIPDB adapters normalize mocked responses cleanly."""
    monkeypatch.setattr(settings, "URLHAUS_AUTH_KEY", "test-uh-key")
    monkeypatch.setattr(settings, "THREATFOX_AUTH_KEY", "test-tf-key")
    monkeypatch.setattr(settings, "ABUSEIPDB_API_KEY", "test-ab-key")

    uh_transport = httpx.MockTransport(
        lambda req: httpx.Response(
            200,
            json={
                "query_status": "ok",
                "id": "999111",
                "url_status": "online",
                "threat": "malware_download",
                "tags": ["emotet", "exe"],
                "urlhaus_reference": "https://urlhaus.abuse.ch/url/999111/",
            },
        )
    )
    async with httpx.AsyncClient(transport=uh_transport) as mc:
        uh = URLhausProvider(http_client=mc)
        res = await uh.lookup(IntelIndicatorType.URL, "https://bad-host.xyz/drop.exe", "hxxps://bad-host[.]xyz/drop.exe")
        assert res.verdict == IntelVerdict.MALICIOUS
        assert "emotet" in res.tags

    tf_transport = httpx.MockTransport(
        lambda req: httpx.Response(200, json={"query_status": "no_result"})
    )
    async with httpx.AsyncClient(transport=tf_transport) as mc:
        tf = ThreatFoxProvider(http_client=mc)
        res_tf = await tf.lookup(IntelIndicatorType.DOMAIN, "bad-host.xyz", "bad-host[.]xyz")
        assert res_tf.verdict == IntelVerdict.UNKNOWN

    ab_transport = httpx.MockTransport(
        lambda req: httpx.Response(
            200,
            json={
                "data": {
                    "abuseConfidenceScore": 88,
                    "totalReports": 42,
                    "isp": "Example Hosting",
                    "usageType": "Data Center/Web Hosting",
                    "countryCode": "NL",
                    "isWhitelisted": False,
                }
            },
        )
    )
    async with httpx.AsyncClient(transport=ab_transport) as mc:
        ab = AbuseIPDBProvider(http_client=mc)
        res_ab = await ab.lookup(IntelIndicatorType.IPV4, "198.51.100.42", "198[.]51[.]100[.]42")
        assert res_ab.verdict == IntelVerdict.MALICIOUS
        assert res_ab.report_count == 42


@pytest.mark.asyncio
async def test_intel_api_consent_rbac_cache_disagreement_and_graph(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    """End-to-end test of RBAC, default-disabled, consent, disagreement, cache hit, and ThreatGraph provenance."""
    _, cit_token = await _create_user_and_token(db_session, "cit_intel@vyuh.org", UserRole.CITIZEN)
    _, ana_token = await _create_user_and_token(db_session, "ana_intel@vyuh.org", UserRole.ANALYST)

    entity = GraphEntity(
        entity_reference="VYUH-ENT-INT01",
        entity_type=EntityType.DOMAIN.value,
        canonical_value="evil-c2-panel.xyz",
        safe_display_value="evil-c2-panel[.]xyz",
        normalized_key="evil-c2-panel.xyz",
        observation_count=1,
        report_count=1,
    )
    db_session.add(entity)
    await db_session.commit()

    # 1. Citizen denied (403)
    res_cit = await client.get(
        "/api/v1/analyst/intelligence/providers",
        headers={"Authorization": f"Bearer {cit_token}"},
    )
    assert res_cit.status_code == 403

    # 2. Cannot enable unconfigured provider
    monkeypatch.setattr(settings, "URLHAUS_AUTH_KEY", "")
    tog_fail = await client.post(
        "/api/v1/analyst/intelligence/providers/urlhaus/toggle",
        json={"is_enabled": True},
        headers={"Authorization": f"Bearer {ana_token}"},
    )
    assert tog_fail.status_code == 400

    # 3. Configure keys & mock transports for URLhaus (malicious) & ThreatFox (unknown -> disagreement!)
    monkeypatch.setattr(settings, "URLHAUS_AUTH_KEY", "mock-uh")
    monkeypatch.setattr(settings, "THREATFOX_AUTH_KEY", "mock-tf")
    monkeypatch.setattr(settings, "EXTERNAL_INTEL_ENABLED", False)

    uh_mock = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                200,
                json={"query_status": "ok", "id": "555", "url_status": "online", "threat": "phishing", "tags": ["kit"]},
            )
        )
    )
    tf_mock = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, json={"query_status": "no_result"})
        )
    )
    provider_registry.register(URLhausProvider(http_client=uh_mock))
    provider_registry.register(ThreatFoxProvider(http_client=tf_mock))

    try:
        # Enable providers locally
        assert (
            await client.post(
                "/api/v1/analyst/intelligence/providers/urlhaus/toggle",
                json={"is_enabled": True},
                headers={"Authorization": f"Bearer {ana_token}"},
            )
        ).status_code == 200
        assert (
            await client.post(
                "/api/v1/analyst/intelligence/providers/threatfox/toggle",
                json={"is_enabled": True},
                headers={"Authorization": f"Bearer {ana_token}"},
            )
        ).status_code == 200

        # Globally disabled by default -> must reject lookup
        disabled_res = await client.post(
            "/api/v1/analyst/intelligence/lookup",
            json={
                "indicator_type": "domain",
                "raw_value": "evil-c2-panel.xyz",
                "provider_ids": ["urlhaus"],
                "consent_confirmed": True,
            },
            headers={"Authorization": f"Bearer {ana_token}"},
        )
        assert disabled_res.status_code == 400

        # Opt-in global enablement, but consent_confirmed=False -> must reject
        monkeypatch.setattr(settings, "EXTERNAL_INTEL_ENABLED", True)
        no_consent = await client.post(
            "/api/v1/analyst/intelligence/lookup",
            json={
                "indicator_type": "domain",
                "raw_value": "evil-c2-panel.xyz",
                "provider_ids": ["urlhaus"],
                "consent_confirmed": False,
            },
            headers={"Authorization": f"Bearer {ana_token}"},
        )
        assert no_consent.status_code == 400

        # Valid consented lookup across URLhaus & ThreatFox -> disagreement + ThreatGraph observation
        ok_res = await client.post(
            "/api/v1/analyst/intelligence/lookup",
            json={
                "indicator_type": "domain",
                "raw_value": "evil-c2-panel.xyz",
                "provider_ids": ["urlhaus", "threatfox"],
                "consent_confirmed": True,
                "entity_id": str(entity.id),
            },
            headers={"Authorization": f"Bearer {ana_token}"},
        )
        assert ok_res.status_code == 200
        data = ok_res.json()
        assert data["summary_verdict"] == "malicious"
        assert data["has_disagreement"] is True
        assert "Provider disagreement detected" in data["disagreement_explanation"]
        assert all(not r["cache_hit"] for r in data["results"])

        # ThreatGraph external observation created
        obs_cnt = (
            await db_session.execute(
                sa.select(sa.func.count(EntityObservation.id)).where(
                    EntityObservation.entity_id == entity.id,
                    EntityObservation.source_type == ObservationSourceType.EXTERNAL_INTELLIGENCE.value,
                )
            )
        ).scalar()
        assert obs_cnt == 1

        # Second identical lookup -> cache hit!
        cached_res = await client.post(
            "/api/v1/analyst/intelligence/lookup",
            json={
                "indicator_type": "domain",
                "raw_value": "evil-c2-panel.xyz",
                "provider_ids": ["urlhaus"],
                "consent_confirmed": True,
            },
            headers={"Authorization": f"Bearer {ana_token}"},
        )
        assert cached_res.status_code == 200
        assert cached_res.json()["results"][0]["cache_hit"] is True

        # Analyst review validation & persistence
        bad_rev = await client.post(
            f"/api/v1/analyst/intelligence/lookups/{data['id']}/review",
            json={"action": "dispute", "rationale": "short"},
            headers={"Authorization": f"Bearer {ana_token}"},
        )
        assert bad_rev.status_code == 400

        good_rev = await client.post(
            f"/api/v1/analyst/intelligence/lookups/{data['id']}/review",
            json={"action": "relevant", "rationale": "Confirmed active phishing C2 domain."},
            headers={"Authorization": f"Bearer {ana_token}"},
        )
        assert good_rev.status_code == 200
        assert good_rev.json()["review_action"] == "relevant"

        # Cache invalidation
        inv_res = await client.post(
            "/api/v1/analyst/intelligence/cache/invalidate",
            json={},
            headers={"Authorization": f"Bearer {ana_token}"},
        )
        assert inv_res.status_code == 200
        assert inv_res.json()["entries_removed"] >= 1
    finally:
        await uh_mock.aclose()
        await tf_mock.aclose()
        provider_registry.register(URLhausProvider())
        provider_registry.register(ThreatFoxProvider())

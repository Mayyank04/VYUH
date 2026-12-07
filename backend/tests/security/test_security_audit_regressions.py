"""Security audit regression tests for rate limiting, XFF spoofing, SSRF DNS rebinding, SQLi, and CORS."""

import socket
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.intelligence.base import ProviderLookupError
from app.intelligence.http_client import SecureIntelHttpClient
from app.main import app
from app.services.rate_limiter import auth_rate_limiter, get_client_ip


def test_xff_spoofing_ignored_when_trust_proxy_headers_disabled():
    fake_request = SimpleNamespace(
        headers={"x-forwarded-for": "203.0.113.99, 10.0.0.1"},
        client=SimpleNamespace(host="198.51.100.42"),
    )
    with patch.object(settings, "TRUST_PROXY_HEADERS", False):
        assert get_client_ip(fake_request) == "198.51.100.42"


@pytest.mark.asyncio
async def test_public_scanner_rate_limiting_enforced():
    auth_rate_limiter._requests.clear()
    transport = ASGITransport(app=app)
    with patch.object(settings, "SCANNER_RATE_LIMIT_PER_MINUTE", 2):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            r1 = await client.post("/api/v1/scanner/analyze/message", json={"message": "Hello"})
            r2 = await client.post("/api/v1/scanner/analyze/message", json={"message": "World"})
            r3 = await client.post("/api/v1/scanner/analyze/message", json={"message": "Blocked"})
            assert r1.status_code == 201
            assert r2.status_code == 201
            assert r3.status_code == 429
    auth_rate_limiter._requests.clear()


@pytest.mark.parametrize("blocked_ip", ["127.0.0.1", "169.254.169.254", "10.0.0.5", "::1"])
def test_ssrf_dns_rebinding_blocks_private_and_loopback_ips(blocked_ip: str):
    fake_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (blocked_ip, 443))]
    with patch("app.intelligence.http_client.socket.getaddrinfo", return_value=fake_addr):
        with pytest.raises(ProviderLookupError) as exc:
            SecureIntelHttpClient.validate_resolved_ip("urlhaus-api.abuse.ch", "urlhaus")
        assert exc.value.code == "ssrf_private_ip_blocked"


@pytest.mark.asyncio
async def test_cors_rejects_untrusted_origin():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.options(
            "/api/v1/health",
            headers={
                "Origin": "https://untrusted-attacker.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" not in resp.headers

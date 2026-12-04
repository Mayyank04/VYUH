"""Tests for VYUH Backend Health, Telemetry, and Security Headers."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_check_returns_200():
    """Verify that the health check endpoint returns 200 with required keys."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "vyuh-threat-backend"
        assert "version" in data
        assert "timestamp" in data


@pytest.mark.asyncio
async def test_security_headers_enforced():
    """Verify that strict security headers are injected on API responses."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")
        assert response.headers.get("x-content-type-options") == "nosniff"
        assert response.headers.get("x-frame-options") == "DENY"
        assert "default-src 'self'" in response.headers.get("content-security-policy", "")
        assert "max-age=" in response.headers.get("strict-transport-security", "")


@pytest.mark.asyncio
async def test_telemetry_endpoint():
    """Verify system telemetry and operational status."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/telemetry")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "operational"
        assert "system" in data
        assert "subsystems" in data
        assert data["subsystems"]["evidence_engine"] == "ready"


@pytest.mark.asyncio
async def test_system_info_endpoint():
    """Verify product metadata and tagline alignment."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/system/info")
        assert response.status_code == 200
        data = response.json()
        assert data["phase"] == 12
        assert "VYUH" in data["project"]
        assert "See the threat. Connect the evidence." in data["tagline"]

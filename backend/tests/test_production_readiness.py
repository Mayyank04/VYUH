"""Tests for production deployment configuration guards and S3 evidence storage adapter."""

import base64
import os
from unittest.mock import MagicMock

import pytest

from app.core.config import Settings
from app.services.evidence_storage import EvidenceStorageError, EvidenceStorageManager


def _valid_prod_kwargs() -> dict:
    return {
        "ENVIRONMENT": "production",
        "SECRET_KEY": "super-strong-random-production-secret-key-for-tests",
        "DATABASE_URL": "postgresql+asyncpg://user:pass@db.example.com:5432/vyuh",
        "BACKEND_CORS_ORIGINS": ["https://vyuh.example.com"],
        "EVIDENCE_ENCRYPTION_KEY": base64.b64encode(os.urandom(32)).decode("ascii"),
        "EVIDENCE_STORAGE_BACKEND": "s3",
        "EVIDENCE_S3_BUCKET": "vyuh-prod-evidence",
    }


def test_production_rejects_default_secret_key():
    kwargs = _valid_prod_kwargs()
    kwargs["SECRET_KEY"] = "dev-secret-key-change-in-production-vyuh-cybersecurity-platform"
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(**kwargs)


def test_production_rejects_sqlite_database():
    kwargs = _valid_prod_kwargs()
    kwargs["DATABASE_URL"] = "sqlite+aiosqlite:///vyuh_dev.db"
    with pytest.raises(ValueError, match="SQLite"):
        Settings(**kwargs)


def test_production_rejects_wildcard_cors():
    kwargs = _valid_prod_kwargs()
    kwargs["BACKEND_CORS_ORIGINS"] = ["*"]
    with pytest.raises(ValueError, match="CORS"):
        Settings(**kwargs)


def test_production_requires_explicit_evidence_key():
    kwargs = _valid_prod_kwargs()
    kwargs["EVIDENCE_ENCRYPTION_KEY"] = ""
    with pytest.raises(ValueError, match="EVIDENCE_ENCRYPTION_KEY"):
        Settings(**kwargs)


def test_production_s3_requires_bucket():
    kwargs = _valid_prod_kwargs()
    kwargs["EVIDENCE_S3_BUCKET"] = ""
    with pytest.raises(ValueError, match="EVIDENCE_S3_BUCKET"):
        Settings(**kwargs)


def test_s3_adapter_encrypts_before_upload_and_blocks_traversal():
    key_b64 = base64.b64encode(os.urandom(32)).decode("ascii")
    mgr = EvidenceStorageManager(encryption_key=key_b64, backend="s3")

    with pytest.raises(EvidenceStorageError, match="Path traversal"):
        mgr._get_safe_s3_key("../../etc/passwd")

    stored_objects: dict[str, bytes] = {}
    mock_client = MagicMock()

    def fake_put_object(**kwargs):
        stored_objects[kwargs["Key"]] = kwargs["Body"]

    def fake_get_object(**kwargs):
        body_mock = MagicMock()
        body_mock.read.return_value = stored_objects[kwargs["Key"]]
        return {"Body": body_mock}

    mock_client.put_object.side_effect = fake_put_object
    mock_client.get_object.side_effect = fake_get_object
    mgr._s3_client = lambda: mock_client  # type: ignore[method-assign]

    plaintext = b"synthetic-phishing-sms-capture-for-testing"
    rel_key = mgr.save_evidence(plaintext, "VYUH-EVD-2026-TEST99")
    assert rel_key == "vyuh/VYUH-EVD-2026-TEST99.enc"
    assert len(stored_objects) == 1
    uploaded_blob = next(iter(stored_objects.values()))
    assert plaintext not in uploaded_blob  # Must be AES-256-GCM encrypted before upload

    decrypted = mgr.read_evidence(rel_key)
    assert decrypted == plaintext


@pytest.mark.asyncio
async def test_request_id_and_structured_error_envelope():
    from httpx import ASGITransport, AsyncClient

    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401
        assert "x-request-id" in resp.headers
        body = resp.json()
        assert body["error"]["code"] == "HTTP_401"
        assert body["error"]["request_id"] == resp.headers["x-request-id"]

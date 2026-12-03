"""Phase 11 Automated Security & Regression Test Suite for VYUH."""

import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import sqlalchemy as sa
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.enums import (
    IncidentCategory,
    IncidentChannel,
    IncidentPriority,
    IncidentStatus,
    OrganizationRole,
    UserRole,
)
from app.models.incident import IncidentReport
from app.models.organization import Organization, OrganizationMembership
from app.models.response import ResponseApproval
from app.models.user import User
from app.services.evidence_storage import EvidenceDecryptionError, EvidenceStorageError, EvidenceStorageManager
from app.services.evidence_validation import EvidenceValidationError, EvidenceValidator
from app.services.security import generate_csrf_token, hash_password
from app.services.session_service import create_user_session


async def _make_user(db: AsyncSession, email: str, role: UserRole) -> tuple[User, str]:
    user = User(
        email=email,
        normalized_email=email.lower(),
        password_hash=hash_password("SecTestPass123!"),
        display_name=email.split("@")[0],
        role=role.value,
    )
    db.add(user)
    await db.flush()
    _, tok = await create_user_session(db, user.id, ip_address="127.0.0.1", user_agent="sec-test")
    await db.commit()
    return user, tok


@pytest.mark.asyncio
async def test_csrf_enforced_on_phase_6_to_10_cookie_routes(
    client: AsyncClient, db_session: AsyncSession
):
    """Regression for FINDING-01: Cookie-authenticated POSTs to Phases 6-10 must reject missing CSRF token."""
    _, ana_tok = await _make_user(db_session, "csrf_ana@vyuh.org", UserRole.ANALYST)
    csrf = generate_csrf_token()
    client.cookies.set("vyuh_session", ana_tok)
    client.cookies.set("vyuh_csrf", csrf)

    # Without X-CSRF-Token header -> 403 Forbidden across Phases 6-10
    for endpoint, body in (
        ("/api/v1/analyst/threatgraph/reconcile", {}),
        ("/api/v1/analyst/campaigns/detect", {"time_window_days": 30}),
        ("/api/v1/analyst/risk/reconcile", {}),
        ("/api/v1/analyst/intelligence/cache/invalidate", {}),
        ("/api/v1/analyst/response/cases", {"title": "X", "summary": "Y", "priority": "low", "priority_rationale": "Z", "incident_ids": []}),
    ):
        res = await client.post(endpoint, json=body)
        assert res.status_code == 403, f"Expected 403 CSRF failure on {endpoint}, got {res.status_code}"

    # With matching X-CSRF-Token header -> passes CSRF gate (not 403 CSRF)
    res_ok = await client.post(
        "/api/v1/analyst/risk/reconcile",
        json={},
        headers={"X-CSRF-Token": csrf},
    )
    assert res_ok.status_code == 200
    client.cookies.clear()


@pytest.mark.asyncio
async def test_cross_organization_bola_list_and_create_blocked(
    client: AsyncClient, db_session: AsyncSession
):
    """Regression for FINDING-02: Analysts cannot list or create cases for another organization."""
    org_a = Organization(name="Org A Sec", organization_type="enterprise")
    org_b = Organization(name="Org B Sec", organization_type="enterprise")
    db_session.add_all([org_a, org_b])
    await db_session.flush()

    u_a, tok_a = await _make_user(db_session, "sec_a@vyuh.org", UserRole.ANALYST)
    u_b, tok_b = await _make_user(db_session, "sec_b@vyuh.org", UserRole.ANALYST)
    db_session.add(OrganizationMembership(organization_id=org_a.id, user_id=u_a.id, role=OrganizationRole.ANALYST.value))
    db_session.add(OrganizationMembership(organization_id=org_b.id, user_id=u_b.id, role=OrganizationRole.ANALYST.value))

    inc = IncidentReport(
        report_reference="VYUH-2026-SEC01",
        category=IncidentCategory.PHISHING.value,
        title="Org A Secret Incident",
        description="Confidential",
        channel=IncidentChannel.EMAIL.value,
        status=IncidentStatus.SUBMITTED.value,
        priority=IncidentPriority.HIGH.value,
        report_summary="Summary",
    )
    db_session.add(inc)
    await db_session.commit()

    # Org B analyst cannot create a case scoped to Org A -> 403
    forged = await client.post(
        "/api/v1/analyst/response/cases",
        json={
            "title": "Cross-Org Injection",
            "summary": "Attempting to create case in Org A.",
            "priority": "high",
            "priority_rationale": "Test rationale",
            "incident_ids": [str(inc.id)],
            "organization_id": str(org_a.id),
        },
        headers={"Authorization": f"Bearer {tok_b}"},
    )
    assert forged.status_code == 403

    # Org A analyst creates Org A case
    created = await client.post(
        "/api/v1/analyst/response/cases",
        json={
            "title": "Org A Private Case",
            "summary": "Strictly scoped to Org A.",
            "priority": "high",
            "priority_rationale": "Internal org triage",
            "incident_ids": [str(inc.id)],
            "organization_id": str(org_a.id),
        },
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    assert created.status_code == 201
    case_id = created.json()["id"]

    # Org B analyst listing cases must NOT see Org A's case!
    list_b = await client.get(
        "/api/v1/analyst/response/cases",
        headers={"Authorization": f"Bearer {tok_b}"},
    )
    assert list_b.status_code == 200
    assert all(item["id"] != case_id for item in list_b.json()["items"])


@pytest.mark.asyncio
async def test_containment_requires_verified_evidence_and_blocks_approval_replay(
    client: AsyncClient, db_session: AsyncSession
):
    """Regression for FINDING-03 & FINDING-04: Generic task cannot satisfy containment; approvals cannot replay."""
    _, tok1 = await _make_user(db_session, "cont1@vyuh.org", UserRole.ANALYST)
    _, tok2 = await _make_user(db_session, "cont2@vyuh.org", UserRole.ANALYST)

    inc = IncidentReport(
        report_reference="VYUH-2026-SEC02",
        category=IncidentCategory.PHISHING.value,
        title="Containment Test",
        description="Test",
        channel=IncidentChannel.WEBSITE.value,
        status=IncidentStatus.UNDER_REVIEW.value,
        priority=IncidentPriority.HIGH.value,
        report_summary="Summary",
    )
    db_session.add(inc)
    await db_session.commit()

    case = (
        await client.post(
            "/api/v1/analyst/response/cases",
            json={
                "title": "Containment Guard Case",
                "summary": "Testing strict containment & approval replay.",
                "priority": "high",
                "priority_rationale": "Active phishing",
                "incident_ids": [str(inc.id)],
            },
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()
    cid = case["id"]

    for st in ("assessing", "planning", "in_progress"):
        await client.post(
            f"/api/v1/analyst/response/cases/{cid}/transition",
            json={"target_status": st, "rationale": f"Transitioning to {st}."},
            headers={"Authorization": f"Bearer {tok1}"},
        )

    # Complete a generic non-mandatory task -> MUST NOT allow 'contained'
    t = (
        await client.post(
            f"/api/v1/analyst/response/cases/{cid}/tasks",
            json={"title": "Administrative note", "description": "Generic check", "priority": "low", "is_mandatory": False},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()
    await client.post(
        f"/api/v1/analyst/response/tasks/{t['id']}/complete",
        json={"completion_notes": "Generic admin task done."},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    bad_cont = await client.post(
        f"/api/v1/analyst/response/cases/{cid}/transition",
        json={"target_status": "contained", "rationale": "Should fail without verified containment."},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert bad_cont.status_code == 400

    # Approval replay test
    appr = (
        await client.post(
            f"/api/v1/analyst/response/cases/{cid}/approvals",
            json={"action_summary": "Report domain", "rationale": "Single-use approval test."},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()
    await client.post(
        f"/api/v1/analyst/response/approvals/{appr['id']}/decide",
        json={"approve": True, "rationale": "Approved once by secondary analyst."},
        headers={"Authorization": f"Bearer {tok2}"},
    )
    first_use = await client.post(
        f"/api/v1/analyst/response/cases/{cid}/actions",
        json={
            "action_type": "domain_report",
            "description": "First use",
            "external_system": "Registrar",
            "approval_id": appr["id"],
        },
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert first_use.status_code == 201

    replay_use = await client.post(
        f"/api/v1/analyst/response/cases/{cid}/actions",
        json={
            "action_type": "domain_report",
            "description": "Replay attempt",
            "external_system": "OtherRegistrar",
            "approval_id": appr["id"],
        },
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert replay_use.status_code == 400
    assert "replay" in replay_use.json()["detail"].lower()

    # Expired approval cannot be used in record_manual_action
    appr2 = (
        await client.post(
            f"/api/v1/analyst/response/cases/{cid}/approvals",
            json={"action_summary": "Expired action", "rationale": "Testing expiry on action record."},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()
    await client.post(
        f"/api/v1/analyst/response/approvals/{appr2['id']}/decide",
        json={"approve": True, "rationale": "Approved before expiry."},
        headers={"Authorization": f"Bearer {tok2}"},
    )
    await db_session.execute(
        sa.update(ResponseApproval)
        .where(ResponseApproval.approval_reference == appr2["approval_reference"])
        .values(expires_at=datetime.now(UTC) - timedelta(minutes=5))
    )
    await db_session.commit()

    exp_use = await client.post(
        f"/api/v1/analyst/response/cases/{cid}/actions",
        json={
            "action_type": "domain_report",
            "description": "Using expired approval",
            "external_system": "Registrar",
            "approval_id": appr2["id"],
        },
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert exp_use.status_code == 400


def test_evidence_path_traversal_polyglot_and_aes_gcm_tampering():
    """Regression for FINDING-05: Sibling prefix traversal blocked, polyglot/SVG rejected, GCM tampering caught."""
    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir) / "evidence"
        sibling = Path(tmpdir) / "evidence_evil"
        sibling.mkdir(parents=True, exist_ok=True)
        mgr = EvidenceStorageManager(base_dir=str(base))

        # Sibling prefix traversal attempt
        with pytest.raises(EvidenceStorageError):
            mgr._get_safe_path("../evidence_evil/secret.enc")

        # AES-256-GCM tamper detection
        ct = bytearray(mgr.encrypt_bytes(b"sensitive evidence payload"))
        ct[-1] ^= 0xFF
        with pytest.raises(EvidenceDecryptionError):
            mgr.decrypt_bytes(bytes(ct))

    # Polyglot / disguised executable & SVG XSS rejected
    with pytest.raises(EvidenceValidationError):
        EvidenceValidator.validate_file(raw_bytes=b"MZ\x90\x00fake-pe-header", filename="evil.png")
    with pytest.raises(EvidenceValidationError):
        EvidenceValidator.validate_file(raw_bytes=b"<svg onload=alert(1)>", filename="xss.svg")


def test_production_secret_key_guard():
    """Regression for FINDING-06: Production mode must reject default development SECRET_KEY."""
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(ENVIRONMENT="production")


def test_data_minimizer_redacts_secrets_instead_of_echoing_them():
    """Regression for FINDING-07: DataMinimizer must scrub OTP, MPIN, CVV, password, card, and Aadhaar."""
    from app.services.incident_intake import DataMinimizer

    for text, secret in (
        ("Caller asked for OTP 482910 on phone", "482910"),
        ("Entered my MPIN 9912 on fake app", "9912"),
        ("Shared CVV 742 with support scammer", "742"),
        ("Password is MySecretPass99", "MySecretPass99"),
        ("Card 4532 1234 5678 9010 used", "4532 1234 5678"),
        ("Aadhaar 2345 6789 0123 uploaded", "2345 6789"),
    ):
        cleaned, was_redacted = DataMinimizer.sanitize_text(text)
        assert was_redacted is True
        assert secret not in cleaned, f"Secret '{secret}' leaked in '{cleaned}'"

"""Comprehensive test suite for Phase 4 Incident Reporting, Data Minimization, Indicators, and Analyst Triage."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.models.user import User
from app.services.incident_intake import DataMinimizer, ReferenceIdGenerator
from app.services.security import hash_password

# ---------------------------------------------------------------------------
# 1. Unit Tests: Data Minimization & Reference IDs
# ---------------------------------------------------------------------------


def test_data_minimizer_redacts_card_and_aadhaar():
    """Verifies that accidental entry of payment card numbers and Aadhaar IDs is safely redacted."""
    sample_text = (
        "I was asked to pay using card 4111-2222-3333-4444 with CVV: 123 "
        "and also sent my Aadhaar 9876 5432 1098 to the caller."
    )
    sanitized, redacted = DataMinimizer.sanitize_text(sample_text)
    assert redacted is True
    assert "4111-2222-3333-4444" not in sanitized
    assert "[REDACTED-CARD-*4444]" in sanitized
    assert "9876 5432 1098" not in sanitized
    assert "[REDACTED-AADHAAR-*1098]" in sanitized
    assert "123" not in sanitized or "[REDACTED-SECRET]" in sanitized


def test_reference_id_generation():
    """Verifies format and uniqueness of generated human incident references."""
    ref1 = ReferenceIdGenerator.generate_reference(2026)
    ref2 = ReferenceIdGenerator.generate_reference(2026)
    assert ref1.startswith("VYUH-2026-")
    assert ref2.startswith("VYUH-2026-")
    assert ref1 != ref2
    assert len(ref1) == 16


# ---------------------------------------------------------------------------
# 2. Integration Tests: Citizen Report Intake & Privacy
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_citizen_report_submission_and_indicator_extraction(client: AsyncClient, db_session: AsyncSession):
    """Verifies citizen incident intake, secret sanitization, indicator extraction, and initial timeline event."""
    # 1. Register citizen user
    citizen = User(
        email="reporter.alice@vyuh.org",
        normalized_email="reporter.alice@vyuh.org",
        password_hash=hash_password("SafePassword123!"),
        display_name="Alice Citizen",
        role=UserRole.CITIZEN.value,
    )
    db_session.add(citizen)
    await db_session.commit()
    await db_session.refresh(citizen)

    # 2. Login to obtain session & CSRF cookie
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "reporter.alice@vyuh.org", "password": "SafePassword123!"},
    )
    assert login_res.status_code == 200
    csrf_token = login_res.cookies.get("vyuh_csrf")

    # 3. Submit incident report
    report_payload = {
        "category": "sms_fraud",
        "title": "Fake SBI KYC Suspension SMS",
        "description": "Received an urgent text claiming my account will be locked. Link: hxxps://secure-sbi-update[.]top/login. Contact number +91 9876543210. Card: 4111-2222-3333-9999 was requested.",
        "ongoing": True,
        "channel": "sms",
        "affected_service": "State Bank of India",
        "suspected_sender": "+18885550199",
        "financial_loss_occurred": False,
        "contact_phone": "+919999988888",
    }
    submit_res = await client.post(
        "/api/v1/reports",
        json=report_payload,
        headers={"X-CSRF-Token": csrf_token},
    )
    assert submit_res.status_code == 201
    data = submit_res.json()

    assert data["report_reference"].startswith("VYUH-")
    assert data["status"] == "submitted"
    assert data["priority"] in ("high", "urgent")
    assert data["redaction_status"] == "redacted"
    assert "4111-2222-3333-9999" not in data["description"]
    assert "[REDACTED-CARD-*9999]" in data["description"]

    # Verify extracted indicators with provenance
    indicators = data["indicators"]
    assert len(indicators) >= 2
    types = {ind["indicator_type"] for ind in indicators}
    assert "url" in types or "phone" in types
    sources = {ind["source_field"] for ind in indicators}
    assert "description" in sources or "suspected_sender" in sources

    # Verify initial timeline event exists
    assert len(data["timeline"]) >= 1
    assert data["timeline"][0]["event_type"] == "REPORT_SUBMITTED"

    # CRITICAL PRIVACY: Notes and duplicate candidates are empty in citizen response
    assert data["notes"] == []
    assert data["duplicate_candidates"] == []


@pytest.mark.asyncio
async def test_citizen_report_ownership_and_detail(client: AsyncClient, db_session: AsyncSession):
    """Verifies that Citizen A can view/delete their report, while Citizen B is denied access."""
    # User A
    user_a = User(
        email="citizen.alice@vyuh.org",
        normalized_email="citizen.alice@vyuh.org",
        password_hash=hash_password("PassA123!"),
        display_name="Citizen Alice",
        role=UserRole.CITIZEN.value,
    )
    # User B
    user_b = User(
        email="citizen.bob@vyuh.org",
        normalized_email="citizen.bob@vyuh.org",
        password_hash=hash_password("PassB123!"),
        display_name="Citizen Bob",
        role=UserRole.CITIZEN.value,
    )
    db_session.add_all([user_a, user_b])
    await db_session.commit()

    # User A logs in and files report
    login_a = await client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.alice@vyuh.org", "password": "PassA123!"},
    )
    csrf_a = login_a.cookies.get("vyuh_csrf")

    res_a = await client.post(
        "/api/v1/reports",
        json={
            "category": "upi_payment_fraud",
            "title": "Fraudulent QR Code Scan",
            "description": "Scanned a QR code on marketplace and lost funds.",
            "channel": "payment_app",
            "financial_loss_occurred": True,
            "estimated_loss_amount": 5000,
            "currency": "INR",
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    report_id = res_a.json()["id"]

    # User A lists their reports
    my_reports = await client.get("/api/v1/reports/my")
    assert my_reports.status_code == 200
    assert any(r["id"] == report_id for r in my_reports.json()["items"])

    # User A fetches their report detail
    detail_a = await client.get(f"/api/v1/reports/my/{report_id}")
    assert detail_a.status_code == 200
    assert detail_a.json()["id"] == report_id

    # User A logs out
    await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_a})

    # User B logs in
    login_b = await client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.bob@vyuh.org", "password": "PassB123!"},
    )
    csrf_b = login_b.cookies.get("vyuh_csrf")

    # User B attempts to access User A's report detail directly (Must return 404)
    unauth_res = await client.get(f"/api/v1/reports/my/{report_id}")
    assert unauth_res.status_code == 404

    # User B checks their own list (Must be empty)
    b_reports = await client.get("/api/v1/reports/my")
    assert b_reports.status_code == 200
    assert not any(r["id"] == report_id for r in b_reports.json()["items"])

    # User B attempts to delete User A's report (Must fail)
    del_fail = await client.delete(
        f"/api/v1/reports/my/{report_id}",
        headers={"X-CSRF-Token": csrf_b},
    )
    assert del_fail.status_code == 404


# ---------------------------------------------------------------------------
# 3. Integration Tests: Analyst Triage, Workflow & Internal Notes
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_analyst_triage_queue_and_permissions(client: AsyncClient, db_session: AsyncSession):
    """Verifies that Citizens are forbidden from analyst routes, and Analysts can inspect and triage reports."""
    # 1. Create Citizen and Analyst users
    citizen = User(
        email="user.citizen@vyuh.org",
        normalized_email="user.citizen@vyuh.org",
        password_hash=hash_password("CitPass123!"),
        display_name="Plain Citizen",
        role=UserRole.CITIZEN.value,
    )
    analyst = User(
        email="analyst.carol@vyuh.org",
        normalized_email="analyst.carol@vyuh.org",
        password_hash=hash_password("AnalystPass123!"),
        display_name="Carol Analyst",
        role=UserRole.ANALYST.value,
    )
    db_session.add_all([citizen, analyst])
    await db_session.commit()

    # 2. Citizen attempts to access analyst queue -> 403 Forbidden
    login_cit = await client.post(
        "/api/v1/auth/login",
        json={"email": "user.citizen@vyuh.org", "password": "CitPass123!"},
    )
    csrf_cit = login_cit.cookies.get("vyuh_csrf")

    # Citizen submits report
    rep_res = await client.post(
        "/api/v1/reports",
        json={
            "category": "phishing",
            "title": "Phishing lure targeting Netflix billing",
            "description": "Received email with link hxxps://netflix-billing-update[.]xyz/login.",
            "channel": "email",
            "target_url": "hxxps://netflix-billing-update[.]xyz/login",
        },
        headers={"X-CSRF-Token": csrf_cit},
    )
    report_id = rep_res.json()["id"]

    # Citizen tries to access analyst queue
    forbidden_queue = await client.get("/api/v1/analyst/reports")
    assert forbidden_queue.status_code == 403

    # 3. Citizen logs out, Analyst logs in
    await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_cit})

    login_an = await client.post(
        "/api/v1/auth/login",
        json={"email": "analyst.carol@vyuh.org", "password": "AnalystPass123!"},
    )
    assert login_an.status_code == 200
    csrf_an = login_an.cookies.get("vyuh_csrf")

    # 4. Analyst views triage queue
    queue_res = await client.get("/api/v1/analyst/reports?page=1&page_size=15")
    assert queue_res.status_code == 200
    queue_data = queue_res.json()
    assert queue_data["total"] >= 1
    assert any(item["id"] == report_id for item in queue_data["items"])

    # 5. Analyst retrieves detailed view
    detail_res = await client.get(f"/api/v1/analyst/reports/{report_id}")
    assert detail_res.status_code == 200
    detail_data = detail_res.json()
    assert detail_data["id"] == report_id
    assert len(detail_data["indicators"]) >= 1

    # 6. Analyst updates status: SUBMITTED -> TRIAGE
    status_res = await client.patch(
        f"/api/v1/analyst/reports/{report_id}/status",
        json={"status": "triage", "reason": "Initial review underway by Tier 1 triage."},
        headers={"X-CSRF-Token": csrf_an},
    )
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "triage"

    # 7. Invalid transition test: TRIAGE -> RESOLVED directly is rejected
    invalid_trans = await client.patch(
        f"/api/v1/analyst/reports/{report_id}/status",
        json={"status": "resolved", "reason": "Bypassing under_review"},
        headers={"X-CSRF-Token": csrf_an},
    )
    assert invalid_trans.status_code == 400

    # 8. Analyst updates status: TRIAGE -> UNDER_REVIEW -> RESOLVED
    await client.patch(
        f"/api/v1/analyst/reports/{report_id}/status",
        json={"status": "under_review", "reason": "Escalating to investigation."},
        headers={"X-CSRF-Token": csrf_an},
    )
    res_resolved = await client.patch(
        f"/api/v1/analyst/reports/{report_id}/status",
        json={"status": "resolved", "reason": "Indicators submitted to local blocklist."},
        headers={"X-CSRF-Token": csrf_an},
    )
    assert res_resolved.status_code == 200
    assert res_resolved.json()["status"] == "resolved"

    # 9. Analyst overrides priority
    prio_res = await client.patch(
        f"/api/v1/analyst/reports/{report_id}/priority",
        json={"priority": "urgent", "reason": "Target domain confirmed active in large campaign."},
        headers={"X-CSRF-Token": csrf_an},
    )
    assert prio_res.status_code == 200
    assert prio_res.json()["priority"] == "urgent"

    # 10. Analyst adds private internal note
    note_res = await client.post(
        f"/api/v1/analyst/reports/{report_id}/notes",
        json={"note_type": "internal_triage", "content": "Confirmed domain hosted on bulletproof server."},
        headers={"X-CSRF-Token": csrf_an},
    )
    assert note_res.status_code == 201
    assert note_res.json()["content"] == "Confirmed domain hosted on bulletproof server."
    assert note_res.json()["author_name"] == "Carol Analyst"

    # 11. Analyst assigns report to self
    assign_res = await client.post(
        f"/api/v1/analyst/reports/{report_id}/assign",
        json={"analyst_id": str(analyst.id), "reason": "Primary case investigator"},
        headers={"X-CSRF-Token": csrf_an},
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["assigned_analyst_name"] == "Carol Analyst"

    # 12. Verify Private Notes Isolation: Citizen logs back in and checks report detail
    await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_an})
    await client.post(
        "/api/v1/auth/login",
        json={"email": "user.citizen@vyuh.org", "password": "CitPass123!"},
    )
    cit_view = await client.get(f"/api/v1/reports/my/{report_id}")
    assert cit_view.status_code == 200
    # Must be resolved from citizen view
    assert cit_view.json()["status"] == "resolved"
    # STRICT PRIVACY: Internal note is completely hidden from citizen!
    assert cit_view.json()["notes"] == []


# ---------------------------------------------------------------------------
# 4. Duplicate Detection Foundation Test
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_duplicate_detection_foundation(client: AsyncClient, db_session: AsyncSession):
    """Verifies that multiple reports sharing identical indicators are flagged as duplicate candidates in analyst view."""
    # 1. Create Analyst
    analyst = User(
        email="analyst.dave@vyuh.org",
        normalized_email="analyst.dave@vyuh.org",
        password_hash=hash_password("DavePass123!"),
        display_name="Dave Analyst",
        role=UserRole.ANALYST.value,
    )
    db_session.add(analyst)
    await db_session.commit()

    # 2. File Report 1 with specific target URL
    rep1 = await client.post(
        "/api/v1/reports",
        json={
            "category": "banking_fraud",
            "title": "HDFC Phishing Email",
            "description": "Scam email directing to fraudulent portal.",
            "channel": "email",
            "target_url": "hxxps://netbanking-hdfc-secure[.]top/verify",
            "affected_service": "HDFC Bank",
        },
    )
    assert rep1.status_code == 201

    # 3. File Report 2 with SAME target URL
    rep2 = await client.post(
        "/api/v1/reports",
        json={
            "category": "banking_fraud",
            "title": "Another victim reported same HDFC link",
            "description": "Received SMS with link: hxxps://netbanking-hdfc-secure[.]top/verify.",
            "channel": "sms",
            "target_url": "hxxps://netbanking-hdfc-secure[.]top/verify",
            "affected_service": "HDFC Bank",
        },
    )
    assert rep2.status_code == 201
    rep2_id = rep2.json()["id"]

    # 4. Analyst logs in and checks report 2 detail
    await client.post(
        "/api/v1/auth/login",
        json={"email": "analyst.dave@vyuh.org", "password": "DavePass123!"},
    )
    detail_res = await client.get(f"/api/v1/analyst/reports/{rep2_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()

    # Verify duplicate candidates detected
    dup_candidates = detail["duplicate_candidates"]
    assert len(dup_candidates) >= 1
    assert any(c["report_id"] == rep1.json()["id"] for c in dup_candidates)
    matched = next(c for c in dup_candidates if c["report_id"] == rep1.json()["id"])
    assert matched["shared_indicators_count"] >= 1
    assert "Same incident category" in matched["matching_signals"]

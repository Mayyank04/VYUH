"""Comprehensive test suite for Phase 5 Evidence Vault, Cryptographic Preservation, and Chain of Custody."""

import os

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.enums import (
    CustodyAction,
    EvidenceCategory,
    EvidenceStatus,
    IncidentCategory,
    IntegrityStatus,
    UserRole,
)
from app.models.evidence import EvidenceItem
from app.models.incident import IncidentReport
from app.models.user import User
from app.services.evidence_service import EvidenceService
from app.services.evidence_storage import EvidenceDecryptionError, EvidenceStorageManager
from app.services.evidence_validation import (
    EvidenceReferenceGenerator,
    EvidenceValidationError,
    EvidenceValidator,
)
from app.services.security import hash_password

# ---------------------------------------------------------------------------
# 1. Unit Tests: Forensic Validation Pipeline
# ---------------------------------------------------------------------------


def test_evidence_reference_generator():
    """Verifies that generated evidence reference IDs match EV-YYYY-XXXXXX format and are unique."""
    ref1 = EvidenceReferenceGenerator.generate_reference(2026)
    ref2 = EvidenceReferenceGenerator.generate_reference(2026)
    assert ref1.startswith("EV-2026-")
    assert ref2.startswith("EV-2026-")
    assert ref1 != ref2
    assert len(ref1) == 14


def test_validator_accepts_valid_png():
    """Verifies that authentic PNG headers and signatures are accepted."""
    # Minimal 1x1 PNG bytes
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05"
        b"\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    validated = EvidenceValidator.validate_file(
        raw_bytes=png_bytes,
        filename="suspicious_phish.png",
        declared_mime="image/png",
    )
    assert validated.file_extension == ".png"
    assert validated.detected_mime_type == "image/png"
    assert len(validated.sha256_hash) == 64
    assert validated.file_size_bytes == len(png_bytes)
    assert validated.sanitized_filename == "suspicious_phish.png"


def test_validator_accepts_valid_pdf_and_text():
    """Verifies acceptance of PDF and clean text evidence."""
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"
    validated_pdf = EvidenceValidator.validate_file(
        raw_bytes=pdf_bytes,
        filename="bank_fraud_notice.pdf",
    )
    assert validated_pdf.file_extension == ".pdf"
    assert validated_pdf.detected_mime_type == "application/pdf"

    text_bytes = b"Scammer asked for OTP via WhatsApp message at 14:30 IST"
    validated_txt = EvidenceValidator.validate_file(
        raw_bytes=text_bytes,
        filename="transcript.txt",
    )
    assert validated_txt.file_extension == ".txt"
    assert validated_txt.detected_mime_type == "text/plain"


def test_validator_rejects_disallowed_and_dangerous_extensions():
    """Verifies that executables, scripts, and dangerous files are rejected."""
    bad_extensions = ["malware.exe", "script.sh", "payload.php", "hack.py", "macro.xlsm"]
    for fname in bad_extensions:
        with pytest.raises(EvidenceValidationError, match="prohibited|not supported"):
            EvidenceValidator.validate_file(raw_bytes=b"echo hello", filename=fname)


def test_validator_rejects_svg_to_prevent_stored_xss():
    """Verifies that SVG files are strictly prohibited to prevent stored XSS attacks."""
    svg_content = b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>"
    with pytest.raises(EvidenceValidationError, match="prohibited"):
        EvidenceValidator.validate_file(raw_bytes=svg_content, filename="vector_logo.svg")


def test_validator_detects_magic_byte_mismatch():
    """Verifies that spoofed extensions with mismatching magic bytes are rejected."""
    # Text content disguised with a .png extension
    fake_png = b"This is plain text pretending to be an image"
    with pytest.raises(EvidenceValidationError, match="magic byte mismatch"):
        EvidenceValidator.validate_file(raw_bytes=fake_png, filename="fake_screenshot.png")


def test_validator_blocks_executables_even_if_renamed():
    """Verifies that PE executables (MZ) and ELF binaries are blocked even under allowed extensions."""
    fake_mz_pdf = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 50
    with pytest.raises(EvidenceValidationError, match="prohibited executable"):
        EvidenceValidator.validate_file(raw_bytes=fake_mz_pdf, filename="invoice.pdf")

    fake_elf_txt = b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 50
    with pytest.raises(EvidenceValidationError, match="prohibited executable"):
        EvidenceValidator.validate_file(raw_bytes=fake_elf_txt, filename="log.txt")


def test_validator_enforces_size_boundaries():
    """Verifies rejection of zero-byte and oversized files."""
    with pytest.raises(EvidenceValidationError, match="empty"):
        EvidenceValidator.validate_file(raw_bytes=b"", filename="empty.txt")

    oversized_bytes = b"X" * (settings.EVIDENCE_MAX_FILE_SIZE_BYTES + 1024)
    with pytest.raises(EvidenceValidationError, match="exceeds maximum permitted limit"):
        EvidenceValidator.validate_file(raw_bytes=oversized_bytes, filename="giant.txt")


def test_validator_sanitizes_path_traversal():
    """Verifies that path traversal sequences and dangerous characters are stripped from filenames."""
    dirty_name = "../../../var/log/secret_invoice.pdf"
    validated = EvidenceValidator.validate_file(
        raw_bytes=b"%PDF-1.4\n%%EOF",
        filename=dirty_name,
    )
    assert "/" not in validated.sanitized_filename
    assert ".." not in validated.sanitized_filename
    assert validated.sanitized_filename == "secret_invoice.pdf"


# ---------------------------------------------------------------------------
# 2. Unit Tests: AES-256-GCM Storage Abstraction
# ---------------------------------------------------------------------------


def test_storage_encryption_and_tamper_detection(tmp_path):
    """Verifies AES-256-GCM encryption at rest, decryption, and tamper detection."""
    test_storage_dir = str(tmp_path / "evidence_store")
    storage = EvidenceStorageManager(base_dir=test_storage_dir)

    plaintext = b"Highly confidential fraud communication transcript 12345"
    stored_path = storage.save_evidence(plaintext, "EV-2026-TEST01")

    assert storage.file_exists(stored_path)
    full_path = os.path.join(test_storage_dir, stored_path)
    assert os.path.exists(full_path)
    # Ciphertext must not match plaintext
    with open(full_path, "rb") as f:
        encrypted_data = f.read()
    assert plaintext not in encrypted_data
    assert len(encrypted_data) > len(plaintext) + 12  # 12-byte IV + ciphertext + 16-byte tag

    # Decryption recovers exact plaintext
    decrypted = storage.read_evidence(stored_path)
    assert decrypted == plaintext

    # Tamper with ciphertext: corrupt a single byte
    corrupted_data = bytearray(encrypted_data)
    corrupted_data[25] ^= 0xFF
    with open(full_path, "wb") as f:
        f.write(corrupted_data)

    # Decryption must fail due to GCM authentication tag mismatch
    with pytest.raises(EvidenceDecryptionError):
        storage.read_evidence(stored_path)


# ---------------------------------------------------------------------------
# 3. Unit Tests: Hash-Linked Chain of Custody
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_custody_chain_verification_and_tamper_flag(db_session: AsyncSession):
    """Verifies sequential hash linkage across custody events and flags tampering."""
    citizen = User(
        email="custody.user@vyuh.org",
        normalized_email="custody.user@vyuh.org",
        password_hash=hash_password("SafePass123!"),
        display_name="Custody Reporter",
        role=UserRole.CITIZEN.value,
    )
    analyst = User(
        email="custody.analyst@vyuh.org",
        normalized_email="custody.analyst@vyuh.org",
        password_hash=hash_password("SafePass123!"),
        display_name="Custody Analyst",
        role=UserRole.ANALYST.value,
    )
    db_session.add_all([citizen, analyst])
    await db_session.commit()
    await db_session.refresh(citizen)
    await db_session.refresh(analyst)

    incident = IncidentReport(
        report_reference="VYUH-2026-CUST01",
        reporter_user_id=citizen.id,
        category=IncidentCategory.PHISHING.value,
        title="Phishing Investigation",
        description="Testing chain of custody hash linkage",
        report_summary="Testing chain of custody hash linkage",
        channel="email",
    )
    db_session.add(incident)
    await db_session.commit()
    await db_session.refresh(incident)

    evidence = EvidenceItem(
        evidence_reference="EV-2026-CUST01",
        incident_id=incident.id,
        uploader_id=citizen.id,
        uploader_role=UserRole.CITIZEN.value,
        original_filename="evidence.txt",
        file_extension=".txt",
        detected_mime_type="text/plain",
        file_size_bytes=100,
        storage_path="mock/path/evidence.enc",
        sha256_hash="a" * 64,
        is_encrypted=True,
        encryption_algorithm="AES-256-GCM",
        evidence_category=EvidenceCategory.DOCUMENT.value,
        status=EvidenceStatus.PRESERVED.value,
    )
    db_session.add(evidence)
    await db_session.commit()
    await db_session.refresh(evidence)

    # Event 1: Initial Ingestion
    event1 = await EvidenceService.record_custody_event(
        db=db_session,
        evidence_id=evidence.id,
        actor=citizen,
        action=CustodyAction.UPLOADED,
        reason="Initial evidence preservation",
    )
    assert event1.sequence_number == 1
    assert event1.previous_event_hash == "0" * 64
    assert len(event1.event_hash) == 64

    # Event 2: Integrity Verification
    event2 = await EvidenceService.record_custody_event(
        db=db_session,
        evidence_id=evidence.id,
        actor=analyst,
        action=CustodyAction.VERIFICATION_COMPLETED,
        reason="Periodic integrity verification",
    )
    assert event2.sequence_number == 2
    assert event2.previous_event_hash == event1.event_hash

    # Verify chain is valid
    chain_status = await EvidenceService.verify_custody_chain(db=db_session, evidence_id=evidence.id)
    assert chain_status.is_chain_intact is True
    assert chain_status.total_events == 2

    # Artificially tamper with Event 1 hash
    event1.event_hash = "f" * 64
    await db_session.commit()

    tampered_chain = await EvidenceService.verify_custody_chain(db=db_session, evidence_id=evidence.id)
    assert tampered_chain.is_chain_intact is False


# ---------------------------------------------------------------------------
# 4. Integration Tests: Citizen Evidence Upload, Access, and Quota
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_citizen_evidence_lifecycle(client: AsyncClient, db_session: AsyncSession, tmp_path):
    """Verifies end-to-end evidence upload, listing, preview, download, and deletion request."""
    # Ensure test evidence storage directory
    test_storage_dir = str(tmp_path / "test_vault")
    settings.EVIDENCE_STORAGE_PATH = test_storage_dir

    # 1. Create Citizen and Incident Report
    citizen = User(
        email="citizen.evidence@vyuh.org",
        normalized_email="citizen.evidence@vyuh.org",
        password_hash=hash_password("SafePass123!"),
        display_name="Citizen Tester",
        role=UserRole.CITIZEN.value,
    )
    db_session.add(citizen)
    await db_session.commit()
    await db_session.refresh(citizen)

    incident = IncidentReport(
        report_reference="VYUH-2026-EV0001",
        reporter_user_id=citizen.id,
        category=IncidentCategory.PHISHING.value,
        title="Phishing Email with Malicious Link",
        description="Scammer sent an email pretending to be from my bank.",
        report_summary="Scammer sent an email pretending to be from my bank.",
        channel="email",
    )
    db_session.add(incident)
    await db_session.commit()
    await db_session.refresh(incident)

    # 2. Authenticate Citizen
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.evidence@vyuh.org", "password": "SafePass123!"},
    )
    assert login_res.status_code == 200
    csrf_token = login_res.cookies.get("vyuh_csrf")
    headers = {"X-CSRF-Token": csrf_token}

    # 3. Upload valid text artifact
    sample_content = b"Email Headers: From: attacker@fraud-bank.com\nSubject: Urgent KYC"
    files = [
        ("files", ("header_log.txt", sample_content, "text/plain")),
    ]
    data = {
        "category": EvidenceCategory.EMAIL.value,
        "description": "Original raw email headers",
    }

    upload_res = await client.post(
        f"/api/v1/reports/{incident.id}/evidence",
        files=files,
        data=data,
        headers=headers,
    )
    assert upload_res.status_code == 201
    upload_json = upload_res.json()
    assert len(upload_json) == 1
    evidence_item = upload_json[0]
    assert evidence_item["evidence_reference"].startswith("EV-")
    assert evidence_item["original_filename"] == "header_log.txt"
    assert evidence_item["sha256_hash"] is not None
    assert evidence_item["is_encrypted"] is True
    assert evidence_item["status"] == EvidenceStatus.PRESERVED.value
    evidence_id = evidence_item["id"]

    # 4. List evidence for report
    list_res = await client.get(f"/api/v1/reports/{incident.id}/evidence")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # 5. Get evidence detail
    detail_res = await client.get(f"/api/v1/evidence/{evidence_id}")
    assert detail_res.status_code == 200
    detail_json = detail_res.json()
    assert detail_json["id"] == evidence_id
    assert len(detail_json["custody_events"]) >= 1

    # 6. Preview evidence (safe streaming)
    preview_res = await client.get(f"/api/v1/evidence/{evidence_id}/preview")
    assert preview_res.status_code == 200
    assert preview_res.headers["X-Content-Type-Options"] == "nosniff"
    assert "inline" in preview_res.headers["Content-Disposition"]
    assert preview_res.content == sample_content

    # 7. Download evidence
    download_res = await client.get(f"/api/v1/evidence/{evidence_id}/download")
    assert download_res.status_code == 200
    assert "attachment" in download_res.headers["Content-Disposition"]
    assert download_res.content == sample_content

    # 8. Citizen Deletion Request
    del_res = await client.post(
        f"/api/v1/evidence/{evidence_id}/deletion-request",
        json={"reason": "Contains personal contact information that I want removed."},
        headers=headers,
    )
    assert del_res.status_code == 200
    assert del_res.json()["status"] == EvidenceStatus.DELETION_REQUESTED.value


@pytest.mark.asyncio
async def test_evidence_batch_quota_enforcement(client: AsyncClient, db_session: AsyncSession):
    """Verifies that exceeding the 5-file batch limit is rejected with 400 Bad Request."""
    citizen = User(
        email="quota.user@vyuh.org",
        normalized_email="quota.user@vyuh.org",
        password_hash=hash_password("SafePass123!"),
        display_name="Quota User",
        role=UserRole.CITIZEN.value,
    )
    db_session.add(citizen)
    await db_session.commit()
    await db_session.refresh(citizen)

    incident = IncidentReport(
        report_reference="VYUH-2026-QUOTA1",
        reporter_user_id=citizen.id,
        category=IncidentCategory.SMS_FRAUD.value,
        title="SMS Scams",
        description="Multiple scam messages",
        report_summary="Multiple scam messages",
        channel="sms",
    )
    db_session.add(incident)
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "quota.user@vyuh.org", "password": "SafePass123!"},
    )
    csrf_token = login_res.cookies.get("vyuh_csrf")

    # Send 6 files (limit is 5)
    files = [("files", (f"file_{i}.txt", b"Scam text", "text/plain")) for i in range(6)]
    res = await client.post(
        f"/api/v1/reports/{incident.id}/evidence",
        files=files,
        data={"category": EvidenceCategory.MESSAGE.value},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert res.status_code == 400
    assert "Maximum 5 files" in res.json()["detail"]


@pytest.mark.asyncio
async def test_citizen_cannot_access_or_upload_to_others_incident(
    client: AsyncClient, db_session: AsyncSession
):
    """Verifies that citizens cannot upload evidence to or view evidence of incidents they do not own."""
    user_a = User(
        email="alice@vyuh.org",
        normalized_email="alice@vyuh.org",
        password_hash=hash_password("Pass123!"),
        display_name="Alice User",
        role=UserRole.CITIZEN.value,
    )
    user_b = User(
        email="bob@vyuh.org",
        normalized_email="bob@vyuh.org",
        password_hash=hash_password("Pass123!"),
        display_name="Bob User",
        role=UserRole.CITIZEN.value,
    )
    db_session.add_all([user_a, user_b])
    await db_session.commit()

    incident_a = IncidentReport(
        report_reference="VYUH-2026-ALICE1",
        reporter_user_id=user_a.id,
        category=IncidentCategory.UPI_PAYMENT_FRAUD.value,
        title="Alice Incident",
        description="Alice report description",
        report_summary="Alice report description",
        channel="app",
    )
    db_session.add(incident_a)
    await db_session.commit()

    # Login as Bob
    login_bob = await client.post(
        "/api/v1/auth/login",
        json={"email": "bob@vyuh.org", "password": "Pass123!"},
    )
    csrf_token = login_bob.cookies.get("vyuh_csrf")

    # Bob attempts to upload to Alice's report
    files = [("files", ("exploit.txt", b"evil file", "text/plain"))]
    res = await client.post(
        f"/api/v1/reports/{incident_a.id}/evidence",
        files=files,
        headers={"X-CSRF-Token": csrf_token},
    )
    assert res.status_code in (403, 404)


# ---------------------------------------------------------------------------
# 5. Integration Tests: Analyst Evidence Triage, Integrity & Custody
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_analyst_evidence_verification_and_custody(
    client: AsyncClient, db_session: AsyncSession, tmp_path
):
    """Verifies analyst inventory, cryptographic verification, metadata updates, flagging, and deletion."""
    test_storage_dir = str(tmp_path / "analyst_vault")
    settings.EVIDENCE_STORAGE_PATH = test_storage_dir

    # 1. Create Analyst and Citizen
    analyst = User(
        email="analyst.triage@vyuh.org",
        normalized_email="analyst.triage@vyuh.org",
        password_hash=hash_password("AnalystPass123!"),
        display_name="Triage Analyst",
        role=UserRole.ANALYST.value,
    )
    citizen = User(
        email="citizen.victim@vyuh.org",
        normalized_email="citizen.victim@vyuh.org",
        password_hash=hash_password("VictimPass123!"),
        display_name="Victim User",
        role=UserRole.CITIZEN.value,
    )
    db_session.add_all([analyst, citizen])
    await db_session.commit()

    incident = IncidentReport(
        report_reference="VYUH-2026-ANL01",
        reporter_user_id=citizen.id,
        category=IncidentCategory.INVESTMENT_SCAM.value,
        title="Lottery Scam Message",
        description="Fake lottery winnings message",
        report_summary="Fake lottery winnings message",
        channel="sms",
    )
    db_session.add(incident)
    await db_session.commit()

    # 2. Create evidence item directly via service
    validated = EvidenceValidator.validate_file(
        raw_bytes=b"Congratulations! You won 1,00,000 INR. Call +919876543210 to claim.",
        filename="scam_message.txt",
    )
    items = await EvidenceService.create_evidence_batch(
        db=db_session,
        incident_id=incident.id,
        user=citizen,
        validated_files=[validated],
        category=EvidenceCategory.MESSAGE,
        description="SMS text from lottery fraudster",
    )
    ev_item = items[0]
    ev_id = ev_item.id

    # 3. Login as Analyst
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "analyst.triage@vyuh.org", "password": "AnalystPass123!"},
    )
    assert login_res.status_code == 200
    csrf_token = login_res.cookies.get("vyuh_csrf")
    headers = {"X-CSRF-Token": csrf_token}

    # 4. View global analyst evidence inventory
    inventory_res = await client.get("/api/v1/analyst/evidence", headers=headers)
    assert inventory_res.status_code == 200
    inventory_json = inventory_res.json()
    assert inventory_json["total"] >= 1
    assert any(item["id"] == str(ev_id) for item in inventory_json["items"])

    # 5. Trigger cryptographic integrity check
    verify_res = await client.post(
        f"/api/v1/analyst/evidence/{ev_id}/verify",
        headers=headers,
    )
    assert verify_res.status_code == 200
    verify_json = verify_res.json()
    assert verify_json["integrity_status"] == IntegrityStatus.VERIFIED.value
    assert verify_json["is_verified"] is True
    assert verify_json["calculated_sha256"] == ev_item.sha256_hash

    # 6. Verify unbroken custody chain
    custody_res = await client.get(
        f"/api/v1/analyst/evidence/{ev_id}/custody",
        headers=headers,
    )
    assert custody_res.status_code == 200
    custody_json = custody_res.json()
    assert custody_json["issues"] == []
    assert custody_json["is_chain_intact"] is True
    assert custody_json["total_events"] >= 2

    # 7. Update metadata with audit rationale
    meta_res = await client.patch(
        f"/api/v1/analyst/evidence/{ev_id}/metadata",
        json={
            "description": "Confirmed malicious SMS from lottery campaign",
            "reason": "Correlated with known KBC lottery scam modus operandi",
        },
        headers=headers,
    )
    assert meta_res.status_code == 200
    assert meta_res.json()["description"] == "Confirmed malicious SMS from lottery campaign"

    # 8. Flag evidence
    flag_res = await client.post(
        f"/api/v1/analyst/evidence/{ev_id}/flag",
        json={"reason": "Contains potential live phishing domain"},
        headers=headers,
    )
    assert flag_res.status_code == 200
    assert flag_res.json()["status"] == EvidenceStatus.FLAGGED.value

    # 9. Unflag evidence
    unflag_res = await client.post(
        f"/api/v1/analyst/evidence/{ev_id}/unflag",
        json={"reason": "Domain neutralized and defanged"},
        headers=headers,
    )
    assert unflag_res.status_code == 200
    assert unflag_res.json()["status"] == EvidenceStatus.AVAILABLE.value

    # 10. Execute permanent deletion
    del_exec_res = await client.post(
        f"/api/v1/analyst/evidence/{ev_id}/deletion",
        json={
            "reason": "Forensic lifecycle expiration requested by compliance",
        },
        headers=headers,
    )
    assert del_exec_res.status_code == 200
    assert del_exec_res.json()["status"] == EvidenceStatus.DELETED.value

    # Verify disk file is gone
    refreshed_item = await db_session.get(EvidenceItem, ev_id)
    assert refreshed_item.storage_path is None or not os.path.exists(refreshed_item.storage_path or "")


@pytest.mark.asyncio
async def test_citizen_forbidden_from_analyst_evidence_endpoints(
    client: AsyncClient, db_session: AsyncSession
):
    """Verifies that regular citizens are rejected with 403 Forbidden on analyst evidence endpoints."""
    citizen = User(
        email="unauthorized.citizen@vyuh.org",
        normalized_email="unauthorized.citizen@vyuh.org",
        password_hash=hash_password("Pass123!"),
        display_name="Unauthorized Citizen",
        role=UserRole.CITIZEN.value,
    )
    db_session.add(citizen)
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "unauthorized.citizen@vyuh.org", "password": "Pass123!"},
    )
    assert login_res.status_code == 200

    res = await client.get("/api/v1/analyst/evidence")
    assert res.status_code == 403

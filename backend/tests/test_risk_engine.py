"""Comprehensive Automated Tests for VYUH Phase 8: Risk Engine, Safeguards, RBAC & Stability."""

import time

import pytest
import sqlalchemy as sa
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import (
    CampaignStatus,
    EntityType,
    EntityVerificationStatus,
    IncidentCategory,
    IncidentChannel,
    IncidentPriority,
    IncidentStatus,
    IntegrityStatus,
    RiskLevel,
    UserRole,
)
from app.models.evidence import EvidenceItem
from app.models.incident import IncidentReport
from app.models.risk import RiskAssessmentHistory
from app.models.threatgraph import EntityObservation, GraphEntity
from app.models.user import User
from app.services.risk_engine import (
    CampaignRiskInput,
    EntityRiskInput,
    IncidentRiskInput,
    evaluate_campaign_risk,
    evaluate_entity_risk,
    evaluate_incident_risk,
)
from app.services.risk_rules import RiskRules
from app.services.risk_service import RiskService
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


def _base_incident_input(**overrides) -> IncidentRiskInput:
    defaults = dict(
        report_reference="VYUH-2026-TEST01",
        category=IncidentCategory.PHISHING.value,
        status=IncidentStatus.SUBMITTED.value,
        priority=IncidentPriority.NORMAL.value,
        ongoing=True,
        submitted_age_hours=2.0,
        financial_loss_occurred=False,
        estimated_loss_amount=None,
        currency="INR",
        funds_recovered=False,
        account_access_affected=False,
        personal_data_exposed=False,
        scanner_max_score=None,
        scanner_verdict=None,
        high_specificity_ioc_count=0,
        moderate_specificity_ioc_count=0,
        generic_infrastructure_ioc_count=0,
        verified_evidence_count=0,
        unverified_evidence_count=0,
        compromised_evidence_count=0,
        linked_non_generic_incident_count=0,
        confirmed_campaign_count=0,
        candidate_campaign_count=0,
        rejected_campaign_count=0,
        analyst_reviewed=False,
    )
    defaults.update(overrides)
    return IncidentRiskInput(**defaults)


def test_risk_band_boundaries():
    """Verify single-source-of-truth boundary thresholds."""
    assert RiskRules.determine_risk_band(0) == RiskLevel.INFORMATIONAL
    assert RiskRules.determine_risk_band(19) == RiskLevel.INFORMATIONAL
    assert RiskRules.determine_risk_band(20) == RiskLevel.LOW
    assert RiskRules.determine_risk_band(39) == RiskLevel.LOW
    assert RiskRules.determine_risk_band(40) == RiskLevel.MODERATE
    assert RiskRules.determine_risk_band(59) == RiskLevel.MODERATE
    assert RiskRules.determine_risk_band(60) == RiskLevel.HIGH
    assert RiskRules.determine_risk_band(79) == RiskLevel.HIGH
    assert RiskRules.determine_risk_band(80) == RiskLevel.CRITICAL
    assert RiskRules.determine_risk_band(100) == RiskLevel.CRITICAL
    # Clamping
    assert RiskRules.determine_risk_band(-10) == RiskLevel.INFORMATIONAL
    assert RiskRules.determine_risk_band(150) == RiskLevel.CRITICAL


def test_determinism_and_traceability():
    """Identical inputs must produce identical scores, fingerprints, and calculation traces."""
    inp = _base_incident_input(
        scanner_max_score=85,
        scanner_verdict="critical_risk",
        high_specificity_ioc_count=2,
        verified_evidence_count=1,
        financial_loss_occurred=True,
        estimated_loss_amount=120000.0,
    )
    r1 = evaluate_incident_risk(inp)
    r2 = evaluate_incident_risk(inp)
    assert r1.input_fingerprint == r2.input_fingerprint
    assert r1.composite_score == r2.composite_score
    assert r1.risk_band == r2.risk_band
    assert r1.calculation_trace == r2.calculation_trace
    assert 0 <= r1.composite_score <= 100


def test_uncorroborated_safeguard_cap():
    """Uncorroborated citizen claim with high reported loss must be capped at 59 (Moderate)."""
    inp = _base_incident_input(
        category=IncidentCategory.DIGITAL_ARREST.value,
        financial_loss_occurred=True,
        estimated_loss_amount=1000000.0,
        account_access_affected=True,
        personal_data_exposed=True,
        verified_evidence_count=0,
        scanner_max_score=None,
        high_specificity_ioc_count=0,
        confirmed_campaign_count=0,
    )
    res = evaluate_incident_risk(inp)
    assert res.composite_score <= 59
    assert res.risk_band in ("informational", "low", "moderate")
    assert len(res.calculation_trace["safeguards_applied"]) >= 1


def test_confidence_and_urgency_separation():
    """Closed/resolved incident has low urgency; compromised evidence reduces confidence."""
    closed_inc = _base_incident_input(
        status=IncidentStatus.CLOSED.value,
        ongoing=False,
        submitted_age_hours=240.0,
        scanner_max_score=80,
        high_specificity_ioc_count=2,
        compromised_evidence_count=1,
    )
    res = evaluate_incident_risk(closed_inc)
    assert res.urgency_level == "low"
    assert res.urgency_score <= 20
    assert any(s["signal_name"] == "compromised_evidence_integrity" for s in res.mitigating_signals)


def test_adversarial_generic_infrastructure_false_positives():
    """100 incidents sharing only gmail.com / 8.8.8.8 / bit.ly must NOT score high or critical."""
    generic_entity = EntityRiskInput(
        entity_reference="VYUH-ENT-GENERIC1",
        entity_type=EntityType.DOMAIN.value,
        safe_display_value="gmail[.]com",
        verification_status=EntityVerificationStatus.UNVERIFIED.value,
        is_generic_infrastructure=True,
        generic_rationale="Generic consumer mail provider.",
        observation_count=100,
        report_count=100,
        scanner_count=5,
        evidence_count=0,
        verified_evidence_incident_count=0,
        confirmed_campaign_count=0,
        candidate_campaign_count=0,
        rejected_campaign_count=0,
        max_linked_scanner_score=None,
        bounded_incident_count=25,
    )
    ent_res = evaluate_entity_risk(generic_entity)
    assert ent_res.composite_score <= 19
    assert ent_res.risk_band == RiskLevel.INFORMATIONAL.value
    assert "generic_infrastructure_entity_cap_19" in ent_res.calculation_trace["safeguards_applied"]

    # Incident with 10 generic IOCs and 0 non-generic links
    inc_with_generic = _base_incident_input(
        generic_infrastructure_ioc_count=10,
        linked_non_generic_incident_count=0,
    )
    inc_res = evaluate_incident_risk(inc_with_generic)
    assert inc_res.exposure_score == 0
    assert any(s["signal_name"] == "generic_infrastructure_excluded" for s in inc_res.mitigating_signals)


def test_rejected_and_candidate_campaign_safeguards():
    """Rejected campaigns must cap at Informational; candidate campaigns cannot exceed 69."""
    rejected = CampaignRiskInput(
        campaign_reference="VYUH-CMP-2026-REJ001",
        status=CampaignStatus.REJECTED.value,
        confidence_level="low",
        unique_incident_count=10,
        non_generic_pivot_count=2,
        generic_excluded_count=1,
        verified_evidence_incident_count=2,
        total_reported_loss_inr_equiv=500000.0,
        ongoing_incident_count=3,
        account_compromise_incident_count=2,
        max_member_severity=52,
        avg_member_severity=45.0,
    )
    rej_res = evaluate_campaign_risk(rejected)
    assert rej_res.composite_score <= 19
    assert rej_res.risk_band == RiskLevel.INFORMATIONAL.value

    candidate = CampaignRiskInput(
        campaign_reference="VYUH-CMP-2026-CND001",
        status=CampaignStatus.CANDIDATE.value,
        confidence_level="high",
        unique_incident_count=10,
        non_generic_pivot_count=4,
        generic_excluded_count=0,
        verified_evidence_incident_count=5,
        total_reported_loss_inr_equiv=900000.0,
        ongoing_incident_count=5,
        account_compromise_incident_count=4,
        max_member_severity=55,
        avg_member_severity=50.0,
    )
    cand_res = evaluate_campaign_risk(candidate)
    assert cand_res.composite_score <= 69


@pytest.mark.asyncio
async def test_risk_persistence_history_idempotency_and_reconciliation(db_session: AsyncSession):
    """Verify assessment persistence, no duplicate history on identical inputs, and change tracking."""
    citizen, _ = await _create_user_and_token(db_session, "cit_risk@vyuh.org", UserRole.CITIZEN)

    incident = IncidentReport(
        report_reference="VYUH-2026-RSK001",
        reporter_user_id=citizen.id,
        category=IncidentCategory.UPI_PAYMENT_FRAUD.value,
        title="Fake KYC UPI Scam",
        description="Requested UPI PIN and Rs 15000",
        channel=IncidentChannel.SMS.value,
        ongoing=True,
        financial_loss_occurred=True,
        estimated_loss_amount=15000.0,
        currency="INR",
        status=IncidentStatus.SUBMITTED.value,
        priority=IncidentPriority.HIGH.value,
        report_summary="UPI scam summary",
    )
    db_session.add(incident)
    await db_session.commit()

    # 1. Initial assessment
    a1 = await RiskService.assess_incident(db_session, incident.id, trigger_reason="initial")
    await db_session.commit()
    assert a1 is not None
    initial_score = a1.composite_score

    # 2. Identical reassessment must NOT create duplicate history
    a2 = await RiskService.assess_incident(db_session, incident.id, trigger_reason="recheck")
    await db_session.commit()
    assert a2 is not None
    hist_count = (
        await db_session.execute(
            sa.select(sa.func.count(RiskAssessmentHistory.id)).where(
                RiskAssessmentHistory.assessment_id == a1.id
            )
        )
    ).scalar()
    assert hist_count == 1

    # 3. Add verified evidence -> score must increase and record history delta
    ev = EvidenceItem(
        evidence_reference="VYUH-EVD-2026-0001",
        incident_id=incident.id,
        uploader_id=citizen.id,
        original_filename="receipt.png",
        file_extension="png",
        detected_mime_type="image/png",
        file_size_bytes=1024,
        storage_path="/tmp/receipt.enc",
        sha256_hash="a" * 64,
        integrity_status=IntegrityStatus.VERIFIED.value,
    )
    db_session.add(ev)
    await db_session.commit()

    a3 = await RiskService.assess_incident(db_session, incident.id, trigger_reason="evidence_verified")
    await db_session.commit()
    assert a3 is not None
    assert a3.composite_score > initial_score

    hist_rows = (
        await db_session.execute(
            sa.select(RiskAssessmentHistory)
            .where(RiskAssessmentHistory.assessment_id == a1.id)
            .order_by(RiskAssessmentHistory.created_at.asc())
        )
    ).scalars().all()
    assert len(hist_rows) == 2
    assert hist_rows[1].score_delta > 0

    # 4. Idempotent reconciliation
    rec = await RiskService.reconcile_all(db_session, limit=50)
    await db_session.commit()
    assert rec["incidents_evaluated"] >= 1


@pytest.mark.asyncio
async def test_risk_api_rbac_overrides_and_performance(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify RBAC (Citizen 403, Analyst 200), override/restore isolation, and M4 latency."""
    citizen, cit_token = await _create_user_and_token(db_session, "cit_rbac_r@vyuh.org", UserRole.CITIZEN)
    analyst, ana_token = await _create_user_and_token(db_session, "ana_rbac_r@vyuh.org", UserRole.ANALYST)

    incident = IncidentReport(
        report_reference="VYUH-2026-RBAC01",
        reporter_user_id=citizen.id,
        category=IncidentCategory.PHISHING.value,
        title="Phishing Portal",
        description="Suspicious login portal",
        channel=IncidentChannel.WEBSITE.value,
        status=IncidentStatus.UNDER_REVIEW.value,
        priority=IncidentPriority.HIGH.value,
        report_summary="Phishing portal summary",
    )
    db_session.add(incident)
    entity = GraphEntity(
        entity_reference="VYUH-ENT-TEST88",
        entity_type=EntityType.DOMAIN.value,
        canonical_value="evil-portal-verify.xyz",
        safe_display_value="evil-portal-verify[.]xyz",
        normalized_key="evil-portal-verify.xyz",
        observation_count=3,
        report_count=2,
        verification_status=EntityVerificationStatus.ANALYST_VERIFIED.value,
    )
    db_session.add(entity)
    await db_session.flush()
    db_session.add(
        EntityObservation(
            entity_id=entity.id,
            report_id=incident.id,
            source_type="incident_report",
            source_record_id=str(incident.id),
            source_field="target_url",
            extracted_context="https://evil-portal-verify.xyz/login",
        )
    )
    await db_session.commit()

    # Citizen must be denied (403)
    res_cit = await client.get(
        f"/api/v1/analyst/risk/incidents/{incident.id}",
        headers={"Authorization": f"Bearer {cit_token}"},
    )
    assert res_cit.status_code == 403

    res_cit_tel = await client.get(
        "/api/v1/analyst/risk/telemetry",
        headers={"Authorization": f"Bearer {cit_token}"},
    )
    assert res_cit_tel.status_code == 403

    # Analyst accesses incident risk & benchmarks latency
    t0 = time.perf_counter()
    res_ana = await client.get(
        f"/api/v1/analyst/risk/incidents/{incident.id}",
        headers={"Authorization": f"Bearer {ana_token}"},
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert res_ana.status_code == 200
    assert elapsed_ms < 500.0
    data = res_ana.json()
    engine_score = data["composite_score"]
    engine_band = data["risk_band"]

    # Entity assessment endpoint
    res_ent = await client.get(
        f"/api/v1/analyst/risk/entities/{entity.id}",
        headers={"Authorization": f"Bearer {ana_token}"},
    )
    assert res_ent.status_code == 200
    assert res_ent.json()["subject_type"] == "entity"

    # Short override rationale rejected (422)
    bad_ovr = await client.post(
        f"/api/v1/analyst/risk/incident/{incident.id}/override",
        json={"override_risk_band": "critical", "rationale": "short"},
        headers={"Authorization": f"Bearer {ana_token}"},
    )
    assert bad_ovr.status_code == 422

    # Valid override preserves engine score & band
    good_ovr = await client.post(
        f"/api/v1/analyst/risk/incident/{incident.id}/override",
        json={
            "override_risk_band": "critical",
            "rationale": "Verified active credential harvesting infrastructure targeting local bank.",
        },
        headers={"Authorization": f"Bearer {ana_token}"},
    )
    assert good_ovr.status_code == 200
    ovr_data = good_ovr.json()
    assert ovr_data["composite_score"] == engine_score
    assert ovr_data["risk_band"] == engine_band
    assert ovr_data["effective_risk_band"] == "critical"
    assert ovr_data["override_state"]["is_overridden"] is True

    # Restore engine assessment
    restore_res = await client.post(
        f"/api/v1/analyst/risk/incident/{incident.id}/restore",
        json={"rationale": "Returning to automated baseline after takedown."},
        headers={"Authorization": f"Bearer {ana_token}"},
    )
    assert restore_res.status_code == 200
    assert restore_res.json()["override_state"]["is_overridden"] is False
    assert restore_res.json()["effective_risk_band"] == engine_band

    # Telemetry check
    tel_res = await client.get(
        "/api/v1/analyst/risk/telemetry",
        headers={"Authorization": f"Bearer {ana_token}"},
    )
    assert tel_res.status_code == 200
    assert tel_res.json()["assessed_incidents"] >= 1

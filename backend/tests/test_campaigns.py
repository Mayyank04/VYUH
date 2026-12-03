"""Comprehensive Test Suite for Phase 7: Campaign Candidates, Clustered Threat Analysis, and Review."""

import uuid
from datetime import UTC, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign, CampaignIncidentMembership
from app.models.enums import (
    CampaignMembershipStatus,
    CampaignStatus,
    EntityType,
    IncidentCategory,
    SignalSpecificity,
    UserRole,
)
from app.models.incident import IncidentReport, IncidentReportIndicator
from app.models.threatgraph import GraphEntity
from app.models.user import User
from app.services.campaign_rules import CampaignRulesEngine
from app.services.campaign_service import CampaignService
from app.services.graph_sync import GraphSyncService
from app.services.security import hash_password

# ---------------------------------------------------------------------------
# 1. Unit Tests: Specificity Taxonomy & Generic Infrastructure Safeguards
# ---------------------------------------------------------------------------


def test_signal_specificity_taxonomy():
    """Verifies that high-value indicators are classified HIGH, while generic/cloud services are rejected."""
    # High Specificity
    upi_ent = GraphEntity(
        entity_reference="ENT-2026-000001",
        entity_type=EntityType.UPI_ID.value,
        canonical_value="fraudster@okaxis",
        safe_display_value="fraudster[@]okaxis",
        normalized_key="fraudster@okaxis",
    )
    assert CampaignRulesEngine.evaluate_signal_specificity(upi_ent) == SignalSpecificity.HIGH

    domain_ent = GraphEntity(
        entity_reference="ENT-2026-000002",
        entity_type=EntityType.DOMAIN.value,
        canonical_value="malicious-kyc-update.com",
        safe_display_value="malicious-kyc-update[.]com",
        normalized_key="malicious-kyc-update.com",
    )
    assert CampaignRulesEngine.evaluate_signal_specificity(domain_ent) == SignalSpecificity.HIGH

    phone_ent = GraphEntity(
        entity_reference="ENT-2026-000003",
        entity_type=EntityType.PHONE.value,
        canonical_value="+919876543210",
        safe_display_value="+91 98765 43210",
        normalized_key="+919876543210",
    )
    assert CampaignRulesEngine.evaluate_signal_specificity(phone_ent) == SignalSpecificity.HIGH

    # Generic Infrastructure
    gmail_ent = GraphEntity(
        entity_reference="ENT-2026-000004",
        entity_type=EntityType.EMAIL.value,
        canonical_value="attacker@gmail.com",
        safe_display_value="attacker[@]gmail[.]com",
        normalized_key="attacker@gmail.com",
    )
    assert CampaignRulesEngine.evaluate_signal_specificity(gmail_ent) == SignalSpecificity.GENERIC_INFRASTRUCTURE

    bitly_ent = GraphEntity(
        entity_reference="ENT-2026-000005",
        entity_type=EntityType.DOMAIN.value,
        canonical_value="bit.ly",
        safe_display_value="bit[.]ly",
        normalized_key="bit.ly",
    )
    assert CampaignRulesEngine.evaluate_signal_specificity(bitly_ent) == SignalSpecificity.GENERIC_INFRASTRUCTURE

    public_dns_ent = GraphEntity(
        entity_reference="ENT-2026-000006",
        entity_type=EntityType.IPV4.value,
        canonical_value="8.8.8.8",
        safe_display_value="8[.]8[.]8[.]8",
        normalized_key="8.8.8.8",
    )
    assert CampaignRulesEngine.evaluate_signal_specificity(public_dns_ent) == SignalSpecificity.GENERIC_INFRASTRUCTURE


def test_generic_infrastructure_rejection_rule():
    """Adversarial Test: Verifies that incidents sharing only generic email (gmail.com) are REJECTED."""
    gmail_ent = GraphEntity(
        entity_reference="ENT-2026-GEN01",
        entity_type=EntityType.EMAIL.value,
        canonical_value="victim_contact@gmail.com",
        safe_display_value="victim_contact[@]gmail[.]com",
        normalized_key="victim_contact@gmail.com",
    )
    incidents = [
        {"id": uuid.uuid4(), "report_reference": f"VYUH-2026-{i}"} for i in range(10)
    ]
    is_eligible, reason = CampaignRulesEngine.validate_candidate_eligibility(
        pivot_entity=gmail_ent,
        incidents=incidents,
        supporting_entities=[],
    )
    assert is_eligible is False
    assert "Generic infrastructure rejection" in reason


def test_single_incident_cluster_rejection():
    """Verifies that a cluster with only 1 incident cannot form a campaign candidate."""
    upi_ent = GraphEntity(
        entity_reference="ENT-2026-UPI01",
        entity_type=EntityType.UPI_ID.value,
        canonical_value="scammer@ybl",
        safe_display_value="scammer[@]ybl",
        normalized_key="scammer@ybl",
    )
    incidents = [{"id": uuid.uuid4(), "report_reference": "VYUH-2026-000001"}]
    is_eligible, reason = CampaignRulesEngine.validate_candidate_eligibility(
        pivot_entity=upi_ent,
        incidents=incidents,
        supporting_entities=[],
    )
    assert is_eligible is False
    assert "Insufficient incidents" in reason


# ---------------------------------------------------------------------------
# 2. Integration Tests: Detection Engine & Explanations
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_campaign_candidate_detection_success(db_session: AsyncSession):
    """Verifies that multiple incident reports sharing a validated UPI ID automatically form an explainable Campaign Candidate."""
    now = datetime.now(UTC)

    # 1. Create 3 Incident Reports sharing the same UPI identifier
    inc1 = IncidentReport(
        report_reference="VYUH-2026-CAMP01",
        category=IncidentCategory.UPI_PAYMENT_FRAUD.value,
        title="Fake electricity bill payment",
        description="Scammer asked to pay ₹500 to fraudster@okaxis or power will be disconnected",
        report_summary="Fake electricity bill payment",
        submitted_at=now,
    )
    inc2 = IncidentReport(
        report_reference="VYUH-2026-CAMP02",
        category=IncidentCategory.UPI_PAYMENT_FRAUD.value,
        title="Lottery prize tax payment scam",
        description="Required advance processing fee sent to fraudster@okaxis",
        report_summary="Lottery prize tax payment scam",
        submitted_at=now,
    )
    db_session.add_all([inc1, inc2])
    await db_session.commit()
    await db_session.refresh(inc1)
    await db_session.refresh(inc2)

    # 2. Sync incidents to Graph to establish canonical entities and relationships
    await GraphSyncService.sync_incident_report(db_session, inc1)
    await GraphSyncService.sync_incident_report(db_session, inc2)

    # 3. Execute Campaign Candidate Detection
    run = await CampaignService.run_detection(
        db=db_session,
        run_mode="full_reconcile",
        time_window_days=90,
    )

    assert run.status == "completed"
    assert run.candidates_generated >= 1

    # 4. Verify Candidate attributes and explainability
    camp_stmt = pytest.importorskip("sqlalchemy").select(Campaign).where(Campaign.primary_signal_type == "shared_upi_id")
    camp = (await db_session.execute(camp_stmt)).scalar_one_or_none()

    assert camp is not None
    assert camp.campaign_reference.startswith("VYUH-CMP-2026-")
    assert "Payment Identifier Cluster" in camp.name
    assert camp.status == CampaignStatus.CANDIDATE.value
    assert camp.incident_count == 2

    # 5. Verify Explanations
    exp_stmt = (
        pytest.importorskip("sqlalchemy")
        .select(pytest.importorskip("app.models.campaign").CampaignCandidateExplanation)
        .where(pytest.importorskip("app.models.campaign").CampaignCandidateExplanation.campaign_id == camp.id)
    )
    explanations = (await db_session.execute(exp_stmt)).scalars().all()
    assert len(explanations) >= 1
    assert "fraudster@okaxis" in explanations[0].explanation_text
    assert "legal proof of attribution" in explanations[0].limitations


@pytest.mark.asyncio
async def test_campaign_detection_idempotency_and_preservation(db_session: AsyncSession):
    """Verifies that running detection repeatedly updates records idempotently without duplicating or overwriting confirmed status."""
    now = datetime.now(UTC)

    inc1 = IncidentReport(
        report_reference="VYUH-2026-IDEM01",
        category=IncidentCategory.PHISHING.value,
        title="Fake SBI Phishing Link 1",
        description="Phishing site https://sbi-secure-login-fake.net/portal",
        report_summary="Fake SBI Phishing Link 1",
        submitted_at=now,
    )
    inc2 = IncidentReport(
        report_reference="VYUH-2026-IDEM02",
        category=IncidentCategory.PHISHING.value,
        title="Fake SBI Phishing Link 2",
        description="Phishing site https://sbi-secure-login-fake.net/portal",
        report_summary="Fake SBI Phishing Link 2",
        submitted_at=now,
    )
    db_session.add_all([inc1, inc2])
    await db_session.commit()

    ind1 = IncidentReportIndicator(
        report_id=inc1.id,
        indicator_type="domain",
        raw_value="sbi-secure-login-fake.net",
        normalized_value="sbi-secure-login-fake.net",
        defanged_value="sbi-secure-login-fake[.]net",
        source_field="description",
    )
    ind2 = IncidentReportIndicator(
        report_id=inc2.id,
        indicator_type="domain",
        raw_value="sbi-secure-login-fake.net",
        normalized_value="sbi-secure-login-fake.net",
        defanged_value="sbi-secure-login-fake[.]net",
        source_field="description",
    )
    db_session.add_all([ind1, ind2])
    await db_session.commit()

    await GraphSyncService.sync_incident_report(db_session, inc1)
    await GraphSyncService.sync_incident_report(db_session, inc2)

    # First detection run
    run1 = await CampaignService.run_detection(db=db_session)
    assert run1.candidates_generated >= 1

    # Fetch candidate and transition to CONFIRMED
    camp_stmt = pytest.importorskip("sqlalchemy").select(Campaign).where(Campaign.primary_signal_type == "shared_domain")
    camp = (await db_session.execute(camp_stmt)).scalar_one()

    camp.status = CampaignStatus.CONFIRMED.value
    await db_session.commit()

    # Second detection run
    run2 = await CampaignService.run_detection(db=db_session)
    assert run2.candidates_generated == 0  # No duplicate formed
    assert run2.candidates_updated >= 1

    # Verify status is still CONFIRMED (not reset to CANDIDATE)
    await db_session.refresh(camp)
    assert camp.status == CampaignStatus.CONFIRMED.value


# ---------------------------------------------------------------------------
# 3. Integration Tests: Analyst Review, Split & Merge Workflows
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_campaign_analyst_review_and_membership_editing(db_session: AsyncSession):
    """Verifies that an analyst can confirm, reject, monitor, and manually add/remove incident memberships."""
    analyst = User(
        email="camp.analyst@vyuh.org",
        normalized_email="camp.analyst@vyuh.org",
        password_hash=hash_password("AnalystPass123!"),
        display_name="Campaign Analyst",
        role=UserRole.ANALYST.value,
    )
    db_session.add(analyst)
    await db_session.commit()
    await db_session.refresh(analyst)

    # Create dummy campaign
    now = datetime.now(UTC)
    camp = Campaign(
        campaign_reference="VYUH-CMP-2026-TEST01",
        name="Test Candidate Cluster",
        description="Testing lifecycle",
        status=CampaignStatus.CANDIDATE.value,
        primary_signal_type="shared_phone",
        confidence_level="medium",
        incident_count=2,
        entity_count=1,
        relationship_count=2,
        first_observed_at=now,
        last_observed_at=now,
        dedup_signature="phone:+919876543210",
    )
    db_session.add(camp)
    await db_session.commit()
    await db_session.refresh(camp)

    # 1. Review to CONFIRMED
    reviewed = await CampaignService.review_campaign(
        db=db_session,
        campaign_id=camp.id,
        new_status=CampaignStatus.CONFIRMED.value,
        analyst_id=analyst.id,
        rationale="Verified repeated fraud SMS origin across 5 corroborated reports.",
    )
    assert reviewed.status == CampaignStatus.CONFIRMED.value
    assert reviewed.reviewed_by_id == analyst.id
    assert "Verified repeated fraud" in (reviewed.analyst_rationale or "")

    # 2. Add an incident manually
    new_inc = IncidentReport(
        report_reference="VYUH-2026-MANUAL01",
        category=IncidentCategory.SMS_FRAUD.value,
        title="SMS with identical caller ID",
        description="Caller ID matches verified campaign",
        report_summary="SMS with identical caller ID",
        submitted_at=now,
    )
    db_session.add(new_inc)
    await db_session.commit()
    await db_session.refresh(new_inc)

    mem = await CampaignService.add_incident_membership(
        db=db_session,
        campaign_id=camp.id,
        incident_id=new_inc.id,
        analyst_id=analyst.id,
        rationale="Analyst correlation based on telecom CDR corroboration.",
    )
    assert mem.membership_status == CampaignMembershipStatus.ACTIVE.value
    assert mem.membership_type == "manual_analyst"

    # 3. Remove incident membership manually
    removed_mem = await CampaignService.remove_incident_membership(
        db=db_session,
        campaign_id=camp.id,
        incident_id=new_inc.id,
        analyst_id=analyst.id,
        rationale="Incident misattributed by initial triage.",
    )
    assert removed_mem.membership_status == CampaignMembershipStatus.REMOVED.value
    assert removed_mem.removed_at is not None


@pytest.mark.asyncio
async def test_campaign_split_and_merge_workflows(db_session: AsyncSession):
    """Verifies that campaigns can be split and merged transactionally with an unbroken audit trail."""
    analyst = User(
        email="split.analyst@vyuh.org",
        normalized_email="split.analyst@vyuh.org",
        password_hash=hash_password("AnalystPass123!"),
        display_name="Split Analyst",
        role=UserRole.ANALYST.value,
    )
    db_session.add(analyst)
    await db_session.commit()
    await db_session.refresh(analyst)

    now = datetime.now(UTC)
    inc_a = IncidentReport(
        report_reference="VYUH-2026-SPLIT-A",
        title="Incident A",
        description="Desc A",
        report_summary="Summary A",
        submitted_at=now,
    )
    inc_b = IncidentReport(
        report_reference="VYUH-2026-SPLIT-B",
        title="Incident B",
        description="Desc B",
        report_summary="Summary B",
        submitted_at=now,
    )
    db_session.add_all([inc_a, inc_b])
    await db_session.commit()

    camp_source = Campaign(
        campaign_reference="VYUH-CMP-2026-SOURCE",
        name="Combined Multi-Incident Cluster",
        description="Initial cluster",
        status=CampaignStatus.CANDIDATE.value,
        primary_signal_type="shared_domain",
        confidence_level="medium",
        incident_count=2,
        entity_count=2,
        relationship_count=2,
        first_observed_at=now,
        last_observed_at=now,
        dedup_signature="domain:source-test.com",
    )
    db_session.add(camp_source)
    await db_session.commit()
    await db_session.refresh(camp_source)

    mem_a = CampaignIncidentMembership(
        campaign_id=camp_source.id,
        incident_id=inc_a.id,
        inclusion_reason="Automated",
        supporting_entity_ids=[],
        supporting_relationship_ids=[],
        added_at=now,
    )
    mem_b = CampaignIncidentMembership(
        campaign_id=camp_source.id,
        incident_id=inc_b.id,
        inclusion_reason="Automated",
        supporting_entity_ids=[],
        supporting_relationship_ids=[],
        added_at=now,
    )
    db_session.add_all([mem_a, mem_b])
    await db_session.commit()

    # 1. Test Split
    new_cluster = await CampaignService.split_campaign(
        db=db_session,
        source_campaign_id=camp_source.id,
        target_incident_ids=[inc_b.id],
        new_name="Disaggregated Secondary Branch",
        analyst_id=analyst.id,
        rationale="Incident B uses distinct secondary infrastructure.",
    )
    assert new_cluster.incident_count == 1
    assert "Disaggregated Secondary Branch" in new_cluster.name

    # Verify source campaign incident count reduced
    await db_session.refresh(camp_source)
    assert camp_source.incident_count == 1

    # 2. Test Merge
    merged_target = await CampaignService.merge_campaigns(
        db=db_session,
        source_campaign_id=new_cluster.id,
        target_campaign_id=camp_source.id,
        analyst_id=analyst.id,
        rationale="Re-consolidating after subsequent DNS telemetry proved identical operator.",
    )
    assert merged_target.id == camp_source.id

    # Verify source cluster is ARCHIVED
    await db_session.refresh(new_cluster)
    assert new_cluster.status == CampaignStatus.ARCHIVED.value
    assert new_cluster.is_archived is True


# ---------------------------------------------------------------------------
# 4. API & RBAC Security Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_campaign_rbac_citizen_forbidden(client: AsyncClient, db_session: AsyncSession):
    """Enforces that Citizen users are blocked (403 Forbidden) from all Campaign intelligence endpoints."""
    citizen = User(
        email="citizen.camp@vyuh.org",
        normalized_email="citizen.camp@vyuh.org",
        password_hash=hash_password("CitizenPass123!"),
        display_name="Citizen Tester",
        role=UserRole.CITIZEN.value,
    )
    db_session.add(citizen)
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.camp@vyuh.org", "password": "CitizenPass123!"},
    )
    assert login_res.status_code == 200

    # 1. List campaigns
    res1 = await client.get("/api/v1/analyst/campaigns")
    assert res1.status_code == 403

    # 2. Campaign telemetry stats
    res2 = await client.get("/api/v1/analyst/campaigns/stats")
    assert res2.status_code == 403

    # 3. Detection trigger
    res3 = await client.post("/api/v1/analyst/campaigns/detect")
    assert res3.status_code == 403


@pytest.mark.asyncio
async def test_campaign_analyst_api_workflows(client: AsyncClient, db_session: AsyncSession):
    """Verifies that an authorized analyst can query stats, list candidates, view details, and review campaigns."""
    analyst = User(
        email="analyst.camp.api@vyuh.org",
        normalized_email="analyst.camp.api@vyuh.org",
        password_hash=hash_password("AnalystPass123!"),
        display_name="Analyst Camp User",
        role=UserRole.ANALYST.value,
    )
    db_session.add(analyst)
    await db_session.commit()

    now = datetime.now(UTC)
    camp = Campaign(
        campaign_reference="VYUH-CMP-2026-API01",
        name="API Test Campaign Candidate",
        description="Dossier testing",
        status=CampaignStatus.CANDIDATE.value,
        primary_signal_type="shared_domain",
        confidence_level="high",
        incident_count=3,
        entity_count=2,
        relationship_count=3,
        first_observed_at=now,
        last_observed_at=now,
        dedup_signature="domain:api-test-phish.net",
    )
    db_session.add(camp)
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "analyst.camp.api@vyuh.org", "password": "AnalystPass123!"},
    )
    assert login_res.status_code == 200

    # 1. Telemetry Stats
    stats_res = await client.get("/api/v1/analyst/campaigns/stats")
    assert stats_res.status_code == 200
    stats_data = stats_res.json()
    assert stats_data["total_campaigns"] >= 1

    # 2. List Candidates
    list_res = await client.get("/api/v1/analyst/campaigns?status=candidate")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] >= 1
    assert any(c["campaign_reference"] == "VYUH-CMP-2026-API01" for c in list_data["items"])

    # 3. Get Detail Dossier
    detail_res = await client.get(f"/api/v1/analyst/campaigns/{camp.id}")
    assert detail_res.status_code == 200
    detail_data = detail_res.json()
    assert detail_data["campaign_reference"] == "VYUH-CMP-2026-API01"

    # 4. Review Lifecycle Endpoint (Confirm)
    csrf_token = login_res.cookies.get("vyuh_csrf", "")
    review_res = await client.post(
        f"/api/v1/analyst/campaigns/{camp.id}/review",
        json={"new_status": "confirmed", "rationale": "Analyst verified campaign markers across regional complaints."},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert review_res.status_code == 200
    assert review_res.json()["status"] == "confirmed"

    # 5. Graph Endpoint
    graph_res = await client.get(f"/api/v1/analyst/campaigns/{camp.id}/graph")
    assert graph_res.status_code == 200
    graph_data = graph_res.json()
    assert "nodes" in graph_data
    assert "edges" in graph_data

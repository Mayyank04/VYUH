"""Idempotent Synthetic Demonstration Environment Seeder for VYUH Phase 12.

Populates a complete, fictional end-to-end cyber-fraud investigation scenario using
reserved `.example` domains and synthetic identifiers without touching real user data.

Usage:
    backend/.venv/bin/python demo/seed_demo.py
    backend/.venv/bin/python demo/seed_demo.py --reset-demo
"""

import argparse
import asyncio
import hashlib
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.core.config import settings
from app.models.campaign import (
    Campaign,
    CampaignCandidateExplanation,
    CampaignEntityMembership,
    CampaignIncidentMembership,
)
from app.models.enums import (
    CampaignEntityRole,
    CampaignStatus,
    CustodyAction,
    EntityType,
    EntityVerificationStatus,
    EvidenceCategory,
    EvidenceStatus,
    GuidanceHandoffStatus,
    IncidentCategory,
    IncidentChannel,
    IncidentPriority,
    IncidentStatus,
    IntegrityStatus,
    ManualActionVerificationStatus,
    ObservationSourceType,
    OrganizationRole,
    ResponseApprovalStatus,
    ResponseCaseStatus,
    ResponsePriority,
    ResponseTaskStatus,
    RiskLevel,
    ScanType,
    ScanVerdict,
    SignalSpecificity,
    UserRole,
)
from app.models.evidence import EvidenceCustodyEvent, EvidenceItem
from app.models.incident import IncidentReport, IncidentReportIndicator
from app.models.organization import Organization, OrganizationMembership
from app.models.response import (
    ResponseActionRecord,
    ResponseApproval,
    ResponseCase,
    ResponseCaseIncident,
    ResponsePlaybook,
    ResponseTask,
    ResponseTimelineEvent,
    VictimGuidanceRecord,
)
from app.models.scan import Scan, ScanFinding
from app.models.threatgraph import EntityObservation, GraphEntity
from app.models.user import User
from app.services.evidence_storage import EvidenceStorageManager
from app.services.response_service import ResponseService
from app.services.risk_service import RiskService
from app.services.security import hash_password

DEMO_EMAILS = (
    "citizen.demo@vyuh.example",
    "analyst.demo@vyuh.example",
    "lead.demo@vyuh.example",
    "admin.demo@vyuh.example",
)
DEMO_INCIDENT_REFS = (
    "VYUH-2026-DEMO01",
    "VYUH-2026-DEMO02",
    "VYUH-2026-DEMO03",
)
DEMO_CAMPAIGN_REF = "VYUH-CMP-2026-DEMO01"
DEMO_CASE_REF = "VYUH-RSP-2026-DEMO01"
DEMO_ORG_NAME = "VYUH Synthetic Demo CERT"


async def reset_demo_data(db: AsyncSession) -> None:
    """Deletes ONLY synthetic demo records without touching ordinary user data."""
    await db.execute(sa.delete(ResponseCase).where(ResponseCase.case_reference == DEMO_CASE_REF))
    await db.execute(sa.delete(Campaign).where(Campaign.campaign_reference == DEMO_CAMPAIGN_REF))
    await db.execute(
        sa.delete(GraphEntity).where(
            GraphEntity.entity_reference.in_(
                ("ENT-2026-DEMO01", "ENT-2026-DEMO02", "ENT-2026-DEMO03")
            )
        )
    )
    ev_ids = (
        await db.execute(
            sa.select(EvidenceItem.id).where(EvidenceItem.evidence_reference == "VYUH-EVD-2026-DEMO01")
        )
    ).scalars().all()
    if ev_ids:
        await db.execute(
            sa.delete(EvidenceCustodyEvent).where(EvidenceCustodyEvent.evidence_id.in_(ev_ids))
        )
        await db.execute(sa.delete(EvidenceItem).where(EvidenceItem.id.in_(ev_ids)))
    await db.execute(
        sa.delete(IncidentReport).where(IncidentReport.report_reference.in_(DEMO_INCIDENT_REFS))
    )
    await db.execute(sa.delete(Organization).where(Organization.name == DEMO_ORG_NAME))
    await db.execute(sa.delete(User).where(User.normalized_email.in_(DEMO_EMAILS)))
    await db.commit()
    print("[demo] Synthetic demo records reset cleanly.")


async def seed_demo_data(db: AsyncSession) -> None:
    """Idempotently seeds the complete Phase 1-11 synthetic investigation scenario."""
    existing = (
        await db.execute(
            sa.select(IncidentReport).where(
                IncidentReport.report_reference == DEMO_INCIDENT_REFS[0]
            )
        )
    ).scalar_one_or_none()
    if existing:
        print("[demo] Synthetic demo scenario already present (idempotent skip).")
        return

    now = datetime.now(UTC)
    pwd_hash = hash_password("DemoUser123!")

    # 1. Synthetic Accounts & Organization
    org = Organization(name=DEMO_ORG_NAME, organization_type="research_cert")
    db.add(org)
    await db.flush()

    cit = User(
        email="citizen.demo@vyuh.example",
        normalized_email="citizen.demo@vyuh.example",
        password_hash=pwd_hash,
        display_name="Aarav (Demo Citizen)",
        role=UserRole.CITIZEN.value,
    )
    ana1 = User(
        email="analyst.demo@vyuh.example",
        normalized_email="analyst.demo@vyuh.example",
        password_hash=pwd_hash,
        display_name="Priya (Demo Analyst)",
        role=UserRole.ANALYST.value,
    )
    ana2 = User(
        email="lead.demo@vyuh.example",
        normalized_email="lead.demo@vyuh.example",
        password_hash=pwd_hash,
        display_name="Vikram (Demo Lead)",
        role=UserRole.ANALYST.value,
    )
    adm = User(
        email="admin.demo@vyuh.example",
        normalized_email="admin.demo@vyuh.example",
        password_hash=pwd_hash,
        display_name="Admin (Demo)",
        role=UserRole.ADMINISTRATOR.value,
    )
    db.add_all([cit, ana1, ana2, adm])
    await db.flush()

    for u, orole in (
        (ana1, OrganizationRole.ANALYST.value),
        (ana2, OrganizationRole.ADMIN.value),
        (adm, OrganizationRole.OWNER.value),
    ):
        db.add(OrganizationMembership(organization_id=org.id, user_id=u.id, role=orole))

    # 2. Static Threat Scanner Record
    demo_url = "https://verify-kyc-portal.example/kyc-login"
    scan = Scan(
        user_id=cit.id,
        scan_type=ScanType.URL.value,
        raw_input=demo_url,
        input_hash=hashlib.sha256(demo_url.encode()).hexdigest(),
        risk_score=78,
        risk_level=RiskLevel.HIGH.value,
        verdict=ScanVerdict.HIGH_RISK.value,
        confidence="high",
        summary="High risk detected (Score 78/100): deceptive KYC keyword path and impersonation pattern.",
        recommendations=[{"action": "Do not enter credentials or OTPs on this URL."}],
        scan_metadata={"demo": True},
    )
    db.add(scan)
    await db.flush()
    db.add(
        ScanFinding(
            scan_id=scan.id,
            rule_id="URL_SENSITIVE_KEYWORDS",
            category="credential_theft",
            severity=RiskLevel.HIGH.value,
            title="Deceptive KYC & Login Keywords in URL",
            description="URL path contains 'kyc' and 'login' targeting financial verification.",
            score_contribution=35,
        )
    )

    # 3. Three Connected Synthetic Incidents
    inc1 = IncidentReport(
        report_reference="VYUH-2026-DEMO01",
        reporter_user_id=cit.id,
        category=IncidentCategory.UPI_PAYMENT_FRAUD.value,
        title="Synthetic KYC Update SMS & Phishing Portal",
        description="Received SMS urging immediate KYC update via verify-kyc-portal.example and UPI transfer to demo-upi@example.",
        channel=IncidentChannel.SMS.value,
        target_url=demo_url,
        ongoing=True,
        financial_loss_occurred=True,
        estimated_loss_amount=18500.0,
        currency="INR",
        payment_method="UPI",
        status=IncidentStatus.UNDER_REVIEW.value,
        priority=IncidentPriority.HIGH.value,
        assigned_analyst_id=ana1.id,
        report_summary="Synthetic UPI KYC phishing report with financial loss.",
    )
    inc2 = IncidentReport(
        report_reference="VYUH-2026-DEMO02",
        reporter_user_id=cit.id,
        category=IncidentCategory.PHISHING.value,
        title="Synthetic Bank Alert Link Sharing Same Portal",
        description="Reported deceptive link verify-kyc-portal.example received via messaging app.",
        channel=IncidentChannel.MESSAGING_APP.value,
        target_url=demo_url,
        ongoing=True,
        financial_loss_occurred=False,
        status=IncidentStatus.TRIAGE.value,
        priority=IncidentPriority.HIGH.value,
        report_summary="Synthetic phishing link sharing primary domain pivot.",
    )
    inc3 = IncidentReport(
        report_reference="VYUH-2026-DEMO03",
        reporter_user_id=cit.id,
        category=IncidentCategory.UPI_PAYMENT_FRAUD.value,
        title="Synthetic Payment Request to Shared Demo UPI Handle",
        description="Payment request received from demo-upi@example after visiting verify-kyc-portal.example.",
        channel=IncidentChannel.PAYMENT_APP.value,
        ongoing=False,
        financial_loss_occurred=True,
        estimated_loss_amount=5000.0,
        currency="INR",
        status=IncidentStatus.UNDER_REVIEW.value,
        priority=IncidentPriority.NORMAL.value,
        report_summary="Synthetic UPI handle reuse across separate report.",
    )
    db.add_all([inc1, inc2, inc3])
    await db.flush()

    for inc in (inc1, inc2, inc3):
        db.add(
            IncidentReportIndicator(
                report_id=inc.id,
                indicator_type="domain",
                raw_value="verify-kyc-portal.example",
                normalized_value="verify-kyc-portal.example",
                defanged_value="verify-kyc-portal[.]example",
                source_field="target_url",
                confidence="high",
            )
        )

    # 4. Synthetic Encrypted Evidence Item & Custody Chain
    storage = EvidenceStorageManager()
    sample_bytes = b"VYUH SYNTHETIC DEMO EVIDENCE - NOT A REAL ARTIFACT\nObserved Domain: verify-kyc-portal[.]example\n"
    ev_ref = "VYUH-EVD-2026-DEMO01"
    ev_path = storage.save_evidence(sample_bytes, ev_ref)
    ev_sha = hashlib.sha256(sample_bytes).hexdigest()

    ev = EvidenceItem(
        evidence_reference=ev_ref,
        incident_id=inc1.id,
        uploader_id=cit.id,
        uploader_role=UserRole.CITIZEN.value,
        original_filename="demo_sms_capture.txt",
        file_extension="txt",
        detected_mime_type="text/plain",
        file_size_bytes=len(sample_bytes),
        storage_path=ev_path,
        sha256_hash=ev_sha,
        evidence_category=EvidenceCategory.DOCUMENT.value,
        description="Synthetic text capture of deceptive SMS.",
        status=EvidenceStatus.PRESERVED.value,
        integrity_status=IntegrityStatus.VERIFIED.value,
        last_verified_at=now,
    )
    db.add(ev)
    await db.flush()

    event_hash = hashlib.sha256(f"GENESIS|{ev_ref}|{ev_sha}".encode()).hexdigest()
    db.add(
        EvidenceCustodyEvent(
            evidence_id=ev.id,
            actor_id=ana1.id,
            actor_role=UserRole.ANALYST.value,
            action=CustodyAction.VERIFICATION_COMPLETED.value,
            sequence_number=1,
            previous_event_hash="GENESIS",
            event_hash=event_hash,
            reason="SHA-256 cryptographic integrity verified in local Evidence Vault.",
        )
    )

    # 5. ThreatGraph Entities & Observations
    ent_dom = GraphEntity(
        entity_reference="ENT-2026-DEMO01",
        entity_type=EntityType.DOMAIN.value,
        canonical_value="verify-kyc-portal.example",
        safe_display_value="verify-kyc-portal[.]example",
        normalized_key="verify-kyc-portal.example",
        observation_count=3,
        report_count=3,
        scanner_count=1,
        evidence_count=1,
        verification_status=EntityVerificationStatus.ANALYST_VERIFIED.value,
    )
    ent_upi = GraphEntity(
        entity_reference="ENT-2026-DEMO02",
        entity_type=EntityType.UPI_ID.value,
        canonical_value="demo-upi@example",
        safe_display_value="demo-upi@example",
        normalized_key="demo-upi@example",
        observation_count=2,
        report_count=2,
        verification_status=EntityVerificationStatus.AUTOMATED_EXTRACTION.value,
    )
    ent_gen = GraphEntity(
        entity_reference="ENT-2026-DEMO03",
        entity_type=EntityType.DOMAIN.value,
        canonical_value="gmail.com",
        safe_display_value="gmail[.]com",
        normalized_key="gmail.com",
        observation_count=3,
        report_count=3,
    )
    db.add_all([ent_dom, ent_upi, ent_gen])
    await db.flush()

    for inc in (inc1, inc2, inc3):
        db.add(
            EntityObservation(
                entity_id=ent_dom.id,
                report_id=inc.id,
                source_type=ObservationSourceType.INCIDENT_REPORT.value,
                source_record_id=inc.report_reference,
                source_field="target_url",
                extracted_context="verify-kyc-portal[.]example",
            )
        )
    for inc in (inc1, inc3):
        db.add(
            EntityObservation(
                entity_id=ent_upi.id,
                report_id=inc.id,
                source_type=ObservationSourceType.INCIDENT_REPORT.value,
                source_record_id=inc.report_reference,
                source_field="description",
                extracted_context="demo-upi@example",
            )
        )

    # 6. Campaign Candidate Cluster
    camp = Campaign(
        campaign_reference=DEMO_CAMPAIGN_REF,
        name="Synthetic KYC Portal & UPI Cluster (Demo)",
        description="Three synthetic reports sharing verify-kyc-portal[.]example and demo-upi@example.",
        status=CampaignStatus.CONFIRMED.value,
        primary_signal_type="domain",
        confidence_level="high",
        incident_count=3,
        entity_count=2,
        relationship_count=3,
        first_observed_at=now - timedelta(days=2),
        last_observed_at=now,
        reviewed_by_id=ana1.id,
        reviewed_at=now,
        analyst_rationale="Confirmed shared synthetic phishing domain and UPI handle.",
        dedup_signature="demo:verify-kyc-portal.example",
    )
    db.add(camp)
    await db.flush()

    for inc in (inc1, inc2, inc3):
        db.add(
            CampaignIncidentMembership(
                campaign_id=camp.id,
                incident_id=inc.id,
                inclusion_reason=f"Incident {inc.report_reference} links directly to shared phishing domain verify-kyc-portal[.]example.",
            )
        )
    db.add(
        CampaignEntityMembership(
            campaign_id=camp.id,
            entity_id=ent_dom.id,
            entity_role=CampaignEntityRole.PRIMARY_IDENTIFIER.value,
            is_primary_pivot=True,
            is_generic_infrastructure=False,
            inclusion_reason="Primary phishing domain shared across VYUH-2026-DEMO01, DEMO02, and DEMO03.",
        )
    )
    db.add(
        CampaignEntityMembership(
            campaign_id=camp.id,
            entity_id=ent_gen.id,
            entity_role=CampaignEntityRole.COMMUNICATION_CHANNEL.value,
            is_primary_pivot=False,
            is_generic_infrastructure=True,
            inclusion_reason="Co-occurring generic email provider observed in DEMO01 (excluded from primary pivot weight).",
        )
    )
    db.add(
        CampaignCandidateExplanation(
            campaign_id=camp.id,
            explanation_type="shared_high_specificity_pivot",
            explanation_text="Incidents VYUH-2026-DEMO01, DEMO02, and DEMO03 share non-generic domain verify-kyc-portal[.]example. Generic provider gmail[.]com was excluded.",
            signal_strength="strong",
            signal_specificity=SignalSpecificity.HIGH.value,
            rule_identifier="RULE_SHARED_DOMAIN_PIVOT_V1",
            limitations="Shared technical indicators indicate operational overlap, not legal attribution.",
        )
    )
    await db.flush()

    # 7. Deterministic Risk Assessments (Phase 8)
    await RiskService.assess_incident(db, inc1.id, trigger_reason="demo_seed")
    await RiskService.assess_entity(db, ent_dom.id, trigger_reason="demo_seed")
    await RiskService.assess_campaign(db, camp.id, trigger_reason="demo_seed")

    # 8. Human-in-the-Loop Response Case (Phase 10)
    await ResponseService.ensure_default_playbooks(db)
    pb = (
        await db.execute(
            sa.select(ResponsePlaybook).where(ResponsePlaybook.slug == "phishing-response")
        )
    ).scalar_one()
    case = await ResponseService.create_case(
        db=db,
        actor=ana1,
        title="Synthetic KYC Phishing Response Case",
        summary="Coordinating victim guidance and manual external reporting for verify-kyc-portal[.]example.",
        priority=ResponsePriority.HIGH,
        priority_rationale="Active financial loss reported across 3 linked synthetic incidents.",
        incident_ids=[inc1.id, inc2.id, inc3.id],
        playbook_id=pb.id,
        organization_id=org.id,
        objectives=["Preserve verified evidence", "Deliver 1930 victim guidance", "Record external abuse report"],
    )
    await ResponseService.transition_case(
        db, case.id, ResponseCaseStatus.ASSESSING, "Initial triage and risk assessment reviewed.", ana1
    )
    await ResponseService.transition_case(
        db, case.id, ResponseCaseStatus.PLANNING, "Phishing playbook steps initialized.", ana1
    )
    await ResponseService.transition_case(
        db, case.id, ResponseCaseStatus.IN_PROGRESS, "Executing victim guidance and registrar report.", ana1
    )
    t1 = await ResponseService.create_task(
        db,
        case.id,
        ana1,
        "Deliver 1930 & cybercrime.gov.in victim guidance",
        "Prepare non-judgmental financial fraud guidance for citizen.",
        ResponsePriority.HIGH,
        is_mandatory=True,
    )
    await ResponseService.complete_task(db, t1.id, "Guidance prepared and handed off.", None, ana1)

    appr = await ResponseService.request_approval(
        db,
        case.id,
        "Submit manual abuse report for verify-kyc-portal[.]example",
        "Confirmed phishing infrastructure across 3 synthetic reports.",
        ana1,
    )
    await ResponseService.decide_approval(
        db, appr.id, True, "Approved by secondary lead analyst after evidence review.", ana2
    )
    act = await ResponseService.record_manual_action(
        db,
        case.id,
        ana1,
        "domain_reported_to_registrar",
        "Submitted manual abuse notice to synthetic registrar portal.",
        "ExampleRegistrar",
        "Ticket #DEMO-REG-404 submitted.",
        approval_id=appr.id,
        evidence_reference=ev_ref,
    )
    await ResponseService.verify_manual_action(
        db,
        act.id,
        ManualActionVerificationStatus.VERIFIED,
        "Registrar confirmed sinkhole/suspension in demo scenario.",
        ev_ref,
        ana2,
    )
    guid = await ResponseService.prepare_victim_guidance(
        db, case.id, "upi_payment_fraud", "en", "Share helpline 1930 immediately.", ana1, inc1.id
    )
    await ResponseService.update_guidance_handoff(db, guid.id, GuidanceHandoffStatus.HANDED_OFF, ana1)

    await db.commit()
    print("[demo] Complete Phase 1-11 synthetic demo scenario seeded successfully!")


async def main() -> None:
    parser = argparse.ArgumentParser(description="VYUH Synthetic Demo Seeder")
    parser.add_argument("--reset-demo", action="store_true", help="Remove only synthetic demo records")
    args = parser.parse_args()

    db_url = settings.DATABASE_URL
    if "postgresql" in db_url and not Path("backend/vyuh_dev.db").exists():
        pass
    # Default to local SQLite dev DB if running locally without Postgres
    local_sqlite = REPO_ROOT / "backend" / "vyuh_dev.db"
    if "localhost:5432" in db_url and local_sqlite.exists():
        db_url = f"sqlite+aiosqlite:///{local_sqlite}"

    engine = create_async_engine(db_url, echo=False)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with SessionLocal() as db:
        if args.reset_demo:
            await reset_demo_data(db)
        else:
            await seed_demo_data(db)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

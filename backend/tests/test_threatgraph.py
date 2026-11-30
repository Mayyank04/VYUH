"""Comprehensive Test Suite for Phase 6 ThreatGraph: Normalization, Relationships, Traversal, Sync, and RBAC."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import (
    EntityStatus,
    EntityType,
    EntityVerificationStatus,
    GraphRelationshipType,
    IncidentCategory,
    UserRole,
)
from app.models.incident import IncidentReport, IncidentReportIndicator
from app.models.scan import Scan, ScanIndicator
from app.models.threatgraph import GraphRelationship
from app.models.user import User
from app.services.entity_normalization import (
    EntityNormalizer,
    EntityReferenceGenerator,
)
from app.services.graph_service import GraphService
from app.services.graph_sync import GraphSyncService
from app.services.security import hash_password

# ---------------------------------------------------------------------------
# 1. Unit Tests: Normalization and Canonical Entity Resolution
# ---------------------------------------------------------------------------


def test_reference_generators():
    """Verifies that entity and relationship references match opaque formats."""
    ent_ref = EntityReferenceGenerator.generate_entity_reference(2026)
    rel_ref = EntityReferenceGenerator.generate_relationship_reference(2026)
    assert ent_ref.startswith("ENT-2026-")
    assert rel_ref.startswith("REL-2026-")
    assert len(ent_ref) == 15
    assert len(rel_ref) == 15


def test_domain_normalization():
    """Verifies domain normalization: case-folding, punycode/IDN, trailing dot strip, defanging."""
    res1 = EntityNormalizer.normalize_domain("Phishing-Bank[.]com.")
    assert res1 is not None
    assert res1.canonical_value == "phishing-bank.com"
    assert res1.normalized_key == "phishing-bank.com"
    assert res1.safe_display_value == "phishing-bank[.]com"

    # IDN / Punycode handling
    res_idn = EntityNormalizer.normalize_domain("xn--fsqu00a.xn--0zwm56d")
    assert res_idn is not None
    assert res_idn.normalized_key == "xn--fsqu00a.xn--0zwm56d"


def test_ip_normalization():
    """Verifies IPv4 and IPv6 parsing, canonical formatting, and invalid rejection."""
    v4 = EntityNormalizer.normalize_ip("192[.]168[.]1[.]100")
    assert v4 is not None
    assert v4.canonical_value == "192.168.1.100"
    assert v4.entity_type == EntityType.IPV4
    assert v4.safe_display_value == "192[.]168[.]1[.]100"

    v6 = EntityNormalizer.normalize_ip("2001:0db8:0000:0000:0000:ff00:0042:8329")
    assert v6 is not None
    assert v6.canonical_value == "2001:db8::ff00:42:8329"
    assert v6.entity_type == EntityType.IPV6

    # Rejection of invalid IP
    assert EntityNormalizer.normalize_ip("999.999.999.999") is None
    assert EntityNormalizer.normalize_ip("not-an-ip") is None


def test_url_normalization():
    """Verifies URL canonicalization: scheme, host lowercasing, path normalization, query sorting, tracking strip."""
    dirty_url = "HXXP://Fraud-Alert.com:80/login//verify?utm_source=spam&id=9876&token=xyz&fbclid=123"
    res = EntityNormalizer.normalize_url(dirty_url)
    assert res is not None
    assert res.entity_type == EntityType.URL
    # Default port 80 stripped for http
    assert "fraud-alert.com/login/verify" in res.canonical_value
    # Tracking parameters stripped, legitimate parameters sorted deterministically
    assert "id=9876&token=xyz" in res.canonical_value
    assert "utm_source" not in res.canonical_value
    assert "fbclid" not in res.canonical_value
    assert res.safe_display_value.startswith("hxxp://")


def test_email_normalization():
    """Verifies email normalization with provider case rules and defanging."""
    res = EntityNormalizer.normalize_email("Scammer.Alert[at]GMAIL.COM")
    assert res is not None
    assert res.entity_type == EntityType.EMAIL
    assert res.canonical_value == "scammer.alert@gmail.com"
    assert "[at]" in res.safe_display_value


def test_phone_normalization():
    """Verifies Indian mobile and international phone normalization while preserving ambiguity."""
    in_phone = EntityNormalizer.normalize_phone("9876543210")
    assert in_phone is not None
    assert in_phone.canonical_value == "+919876543210"

    in_phone_with_prefix = EntityNormalizer.normalize_phone("+91 98765-43210")
    assert in_phone_with_prefix is not None
    assert in_phone_with_prefix.canonical_value == "+919876543210"

    intl = EntityNormalizer.normalize_phone("+44 20 7946 0958")
    assert intl is not None
    assert intl.canonical_value == "+442079460958"


def test_upi_and_crypto_normalization():
    """Verifies UPI handles and cryptocurrency address validation."""
    upi = EntityNormalizer.normalize_upi("fraudster.pay@okhdfcbank")
    assert upi is not None
    assert upi.canonical_value == "fraudster.pay@okhdfcbank"

    # Email shouldn't be misclassified as UPI
    assert EntityNormalizer.normalize_upi("user@gmail.com") is None

    eth = EntityNormalizer.normalize_crypto("0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed")
    assert eth is not None
    assert eth.canonical_value == "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed".lower()

    btc = EntityNormalizer.normalize_crypto("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
    assert btc is not None


def test_sensitive_data_exclusion():
    """Ensures OTPs, credit cards, PINs, and Aadhaar numbers are rejected from entity ingestion."""
    # 16-digit credit card
    assert EntityNormalizer.normalize_domain("4111111111111111.example.com") is None
    assert EntityNormalizer.normalize_phone("4111 2222 3333 4444") is None

    # Aadhaar number
    assert EntityNormalizer.normalize_phone("2345 6789 0123") is None

    # OTP / PIN
    assert EntityNormalizer.is_prohibited_sensitive_data("Your OTP is 123456") is True
    assert EntityNormalizer.is_prohibited_sensitive_data("Password: SecretPassword123") is True


# ---------------------------------------------------------------------------
# 2. Integration Tests: Graph Engine, Traversal, Path, and Merge
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_entity_resolution_and_deduplication(db_session: AsyncSession):
    """Verifies that duplicate entity observations resolve to the same canonical entity."""
    e1 = await GraphService.get_or_create_entity(
        db=db_session,
        entity_type=EntityType.DOMAIN,
        raw_value="MALICIOUS-PHISH.COM",
    )
    assert e1 is not None
    assert e1.canonical_value == "malicious-phish.com"
    first_ref = e1.entity_reference

    # Request same domain with defanged syntax and trailing dot
    e2 = await GraphService.get_or_create_entity(
        db=db_session,
        entity_type=EntityType.DOMAIN,
        raw_value="malicious-phish[.]com.",
    )
    assert e2 is not None
    assert e2.id == e1.id
    assert e2.entity_reference == first_ref


@pytest.mark.asyncio
async def test_graph_relationships_and_neighborhood(db_session: AsyncSession):
    """Verifies edge creation, bounded BFS neighborhood traversal, and node serialization."""
    d1 = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.DOMAIN, raw_value="target-domain.com")
    ip1 = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.IPV4, raw_value="198.51.100.25")
    u1 = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.URL, raw_value="https://target-domain.com/login")
    assert d1 and ip1 and u1

    # Create relationships: URL uses Domain, Domain uses IP
    rel1 = await GraphService.create_or_update_relationship(
        db=db_session,
        source_entity=u1,
        target_entity=d1,
        relationship_type=GraphRelationshipType.USES_DOMAIN,
        confidence="high",
    )
    rel2 = await GraphService.create_or_update_relationship(
        db=db_session,
        source_entity=d1,
        target_entity=ip1,
        relationship_type=GraphRelationshipType.USES_IP,
        confidence="medium",
    )
    assert rel1.relationship_reference.startswith("REL-")
    assert rel2.relationship_reference.startswith("REL-")

    # Traversal from URL with depth 1 should see URL and Domain
    canvas_d1 = await GraphService.get_neighborhood(db=db_session, center_entity_id=u1.id, depth=1)
    node_ids = {n.id for n in canvas_d1.nodes}
    assert str(u1.id) in node_ids
    assert str(d1.id) in node_ids
    assert str(ip1.id) not in node_ids
    assert len(canvas_d1.edges) == 1

    # Traversal from URL with depth 2 should see URL, Domain, and IP
    canvas_d2 = await GraphService.get_neighborhood(db=db_session, center_entity_id=u1.id, depth=2)
    node_ids_d2 = {n.id for n in canvas_d2.nodes}
    assert str(u1.id) in node_ids_d2
    assert str(d1.id) in node_ids_d2
    assert str(ip1.id) in node_ids_d2
    assert len(canvas_d2.edges) == 2


@pytest.mark.asyncio
async def test_shortest_path_and_common_neighbors(db_session: AsyncSession):
    """Verifies explainable pathfinding and shared observable discovery."""
    inc1 = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.INCIDENT, raw_value="VYUH-2026-000101")
    shared_phone = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.PHONE, raw_value="+919876543210")
    inc2 = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.INCIDENT, raw_value="VYUH-2026-000102")
    assert inc1 and shared_phone and inc2

    await GraphService.create_or_update_relationship(
        db=db_session,
        source_entity=inc1,
        target_entity=shared_phone,
        relationship_type=GraphRelationshipType.CONTACTS_PHONE,
    )
    await GraphService.create_or_update_relationship(
        db=db_session,
        source_entity=inc2,
        target_entity=shared_phone,
        relationship_type=GraphRelationshipType.CONTACTS_PHONE,
    )

    # Shortest path between inc1 and inc2
    path_res = await GraphService.find_shortest_path(db=db_session, source_id=inc1.id, target_id=inc2.id, max_depth=3)
    assert path_res is not None
    assert path_res["path_length"] == 2
    assert "VYUH-2026-000101" in path_res["explanation"]
    assert "+919876543210" in path_res["explanation"]

    # Common neighbors
    common_res = await GraphService.find_common_neighbors(db=db_session, entity_a_id=inc1.id, entity_b_id=inc2.id)
    assert common_res is not None
    assert common_res["common_count"] == 1
    assert common_res["common_nodes"][0].label == "+919876543210"


@pytest.mark.asyncio
async def test_entity_merge_safeguards(db_session: AsyncSession):
    """Verifies that entity merging is transactional, redirects edges, and records audit history."""
    analyst = User(
        email="analyst.merge@vyuh.org",
        normalized_email="analyst.merge@vyuh.org",
        password_hash=hash_password("Pass123!"),
        display_name="Analyst Lead",
        role=UserRole.ANALYST.value,
    )
    db_session.add(analyst)
    await db_session.commit()
    await db_session.refresh(analyst)

    # Create two duplicate domain entities
    domain_a = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.DOMAIN, raw_value="bad-login.com")
    domain_b = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.DOMAIN, raw_value="bad-login-mirror.com")
    ip_target = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.IPV4, raw_value="198.51.100.99")
    assert domain_a and domain_b and ip_target

    # domain_a uses ip_target
    await GraphService.create_or_update_relationship(
        db=db_session,
        source_entity=domain_a,
        target_entity=ip_target,
        relationship_type=GraphRelationshipType.USES_IP,
    )

    # Perform merge: domain_a merged into domain_b
    surviving = await GraphService.merge_entities(
        db=db_session,
        source_entity_id=domain_a.id,
        target_entity_id=domain_b.id,
        performed_by=analyst,
        rationale="Investigative confirmation: bad-login.com is an alias mirror of bad-login-mirror.com.",
    )
    assert surviving.id == domain_b.id
    assert surviving.status == EntityStatus.ACTIVE.value

    # Verify domain_a is merged
    await db_session.refresh(domain_a)
    assert domain_a.status == EntityStatus.MERGED.value
    assert domain_a.merged_into_id == domain_b.id

    # Verify edge has been redirected to domain_b
    rel_stmt = (
        pytest.importorskip("sqlalchemy").select(GraphRelationship).where(GraphRelationship.source_entity_id == domain_b.id)
    )
    res = await db_session.execute(rel_stmt)
    rels = res.scalars().all()
    assert len(rels) == 1
    assert rels[0].target_entity_id == ip_target.id

    # Incompatible merge rejection (Domain cannot merge with IP)
    with pytest.raises(ValueError, match="Incompatible entity types"):
        await GraphService.merge_entities(
            db=db_session,
            source_entity_id=ip_target.id,
            target_entity_id=domain_b.id,
            performed_by=analyst,
            rationale="Invalid attempt",
        )


# ---------------------------------------------------------------------------
# 3. Integration Tests: Data Synchronization Pipeline
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_incident_and_scanner_graph_synchronization(db_session: AsyncSession):
    """Verifies that incident reports and scans automatically populate ThreatGraph nodes and relationships."""
    # 1. Create Report with indicators
    incident = IncidentReport(
        report_reference="VYUH-2026-SYNC01",
        category=IncidentCategory.PHISHING.value,
        title="Fake Banking Phishing SMS",
        description="Received SMS from fake bank warning about KYC update: https://kyc-update-bank.in/verify",
        report_summary="Received SMS from fake bank warning about KYC update",
        affected_service="State Bank of India",
        channel="sms",
    )
    db_session.add(incident)
    await db_session.commit()
    await db_session.refresh(incident)

    ind1 = IncidentReportIndicator(
        report_id=incident.id,
        indicator_type="url",
        raw_value="https://kyc-update-bank.in/verify",
        normalized_value="https://kyc-update-bank.in/verify",
        defanged_value="hxxps://kyc-update-bank[.]in/verify",
        source_field="description",
    )
    db_session.add(ind1)
    await db_session.commit()

    # 2. Sync Incident
    synced_entities = await GraphSyncService.sync_incident_report(db_session, incident)
    assert len(synced_entities) >= 3  # Incident, URL, Domain, Brand

    types = {e.entity_type for e in synced_entities}
    assert EntityType.INCIDENT.value in types
    assert EntityType.URL.value in types
    assert EntityType.DOMAIN.value in types
    assert EntityType.ORGANIZATION_BRAND.value in types

    # 3. Verify relationships created
    # Incident -> OBSERVED_IN_REPORT -> URL
    inc_ent = next(e for e in synced_entities if e.entity_type == EntityType.INCIDENT.value)
    url_ent = next(e for e in synced_entities if e.entity_type == EntityType.URL.value)

    rel_stmt = (
        pytest.importorskip("sqlalchemy")
        .select(GraphRelationship)
        .where(
            GraphRelationship.source_entity_id == inc_ent.id,
            GraphRelationship.target_entity_id == url_ent.id,
        )
    )
    rel = (await db_session.execute(rel_stmt)).scalar_one_or_none()
    assert rel is not None
    assert rel.relationship_type == GraphRelationshipType.OBSERVED_IN_REPORT.value

    # 4. Sync Scan
    scan = Scan(
        raw_input="https://malicious-scanner-test.org",
        input_hash="hash123",
        summary="Suspicious domain detected",
    )
    db_session.add(scan)
    await db_session.commit()
    await db_session.refresh(scan)

    s_ind = ScanIndicator(
        scan_id=scan.id,
        indicator_type="domain",
        raw_value="malicious-scanner-test.org",
        normalized_value="malicious-scanner-test.org",
        defanged_value="malicious-scanner-test[.]org",
    )
    db_session.add(s_ind)
    await db_session.commit()

    synced_scan_entities = await GraphSyncService.sync_scanner_result(db_session, scan)
    assert len(synced_scan_entities) == 1
    assert synced_scan_entities[0].canonical_value == "malicious-scanner-test.org"


# ---------------------------------------------------------------------------
# 4. API & RBAC Security Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_threatgraph_rbac_citizen_denied(client: AsyncClient, db_session: AsyncSession):
    """Enforces that citizen users are strictly blocked (403 Forbidden) from global ThreatGraph endpoints."""
    citizen = User(
        email="citizen.graph@vyuh.org",
        normalized_email="citizen.graph@vyuh.org",
        password_hash=hash_password("SafePass123!"),
        display_name="Citizen Tester",
        role=UserRole.CITIZEN.value,
    )
    db_session.add(citizen)
    await db_session.commit()

    # Authenticate as citizen
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.graph@vyuh.org", "password": "SafePass123!"},
    )
    assert login_res.status_code == 200

    # 1. Canvas endpoint
    res1 = await client.get("/api/v1/analyst/threatgraph")
    assert res1.status_code == 403

    # 2. Stats endpoint
    res2 = await client.get("/api/v1/analyst/threatgraph/stats")
    assert res2.status_code == 403

    # 3. Entities search endpoint
    res3 = await client.get("/api/v1/analyst/threatgraph/entities")
    assert res3.status_code == 403

    # 4. Paths endpoint
    res4 = await client.get("/api/v1/analyst/threatgraph/paths?source_id=test&target_id=test")
    assert res4.status_code == 403

    # 5. Reconcile endpoint
    res5 = await client.post("/api/v1/analyst/threatgraph/reconcile")
    assert res5.status_code == 403


@pytest.mark.asyncio
async def test_threatgraph_analyst_workflow_and_export(client: AsyncClient, db_session: AsyncSession):
    """Verifies that authorized analysts can view canvas, query dossier, verify entities, and export sanitized intelligence."""
    analyst = User(
        email="analyst.ops@vyuh.org",
        normalized_email="analyst.ops@vyuh.org",
        password_hash=hash_password("AnalystPass123!"),
        display_name="Threat Hunter",
        role=UserRole.ANALYST.value,
    )
    db_session.add(analyst)
    await db_session.commit()

    # Pre-populate sample entities
    ent1 = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.DOMAIN, raw_value="fraud-center.net")
    ent2 = await GraphService.get_or_create_entity(db=db_session, entity_type=EntityType.IPV4, raw_value="203.0.113.50")
    assert ent1 and ent2

    await GraphService.create_or_update_relationship(
        db=db_session,
        source_entity=ent1,
        target_entity=ent2,
        relationship_type=GraphRelationshipType.USES_IP,
        confidence="high",
        confidence_explanation="DNS A-record resolution verified",
    )
    await db_session.commit()

    # Authenticate as Analyst
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "analyst.ops@vyuh.org", "password": "AnalystPass123!"},
    )
    assert login_res.status_code == 200
    csrf_token = login_res.cookies.get("vyuh_csrf")
    headers = {"X-CSRF-Token": csrf_token}

    # 1. Fetch Canvas
    canvas_res = await client.get("/api/v1/analyst/threatgraph", headers=headers)
    assert canvas_res.status_code == 200
    canvas_json = canvas_res.json()
    assert len(canvas_json["nodes"]) >= 2
    assert len(canvas_json["edges"]) >= 1

    # 2. Fetch Stats
    stats_res = await client.get("/api/v1/analyst/threatgraph/stats", headers=headers)
    assert stats_res.status_code == 200
    stats_json = stats_res.json()
    assert stats_json["total_entities"] >= 2
    assert stats_json["total_relationships"] >= 1

    # 3. Entity Detail & Verification
    detail_res = await client.get(f"/api/v1/analyst/threatgraph/entities/{ent1.entity_reference}", headers=headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["canonical_value"] == "fraud-center.net"

    verify_res = await client.post(
        f"/api/v1/analyst/threatgraph/entities/{ent1.id}/verify",
        json={"verification_status": EntityVerificationStatus.ANALYST_VERIFIED.value, "analyst_notes": "Confirmed malicious C2"},
        headers=headers,
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["verification_status"] == EntityVerificationStatus.ANALYST_VERIFIED.value

    # 4. JSON Export
    export_json_res = await client.get("/api/v1/analyst/threatgraph/export?format=json", headers=headers)
    assert export_json_res.status_code == 200
    export_data = export_json_res.json()
    assert "disclaimer" in export_data
    assert len(export_data["nodes"]) >= 2

    # 5. CSV Export
    export_csv_res = await client.get("/api/v1/analyst/threatgraph/export?format=csv", headers=headers)
    assert export_csv_res.status_code == 200
    assert "Reference,Entity Type,Defanged Indicator" in export_csv_res.text

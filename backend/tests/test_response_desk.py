"""Comprehensive Tests for VYUH Phase 10: Response Desk, Playbooks, Tasks, Approvals, Actions & Guidance."""

from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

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


@pytest.mark.asyncio
async def test_response_desk_full_lifecycle_approvals_actions_and_guidance(
    client: AsyncClient, db_session: AsyncSession
):
    """Tests case creation, lifecycle guards, tasks, circular deps, no self-approval, actions & guidance."""
    cit, cit_tok = await _create_user_and_token(db_session, "cit_rsp@vyuh.org", UserRole.CITIZEN)
    ana1, tok1 = await _create_user_and_token(db_session, "ana1_rsp@vyuh.org", UserRole.ANALYST)
    ana2, tok2 = await _create_user_and_token(db_session, "ana2_rsp@vyuh.org", UserRole.ANALYST)
    _, admin_tok = await _create_user_and_token(db_session, "adm_rsp@vyuh.org", UserRole.ADMINISTRATOR)

    inc = IncidentReport(
        report_reference="VYUH-2026-RSP001",
        reporter_user_id=cit.id,
        category=IncidentCategory.UPI_PAYMENT_FRAUD.value,
        title="UPI Phishing Fraud",
        description="Fraudulent payment link",
        channel=IncidentChannel.SMS.value,
        status=IncidentStatus.UNDER_REVIEW.value,
        priority=IncidentPriority.HIGH.value,
        report_summary="UPI phishing summary",
    )
    db_session.add(inc)
    await db_session.commit()

    # 1. Citizen denied (403)
    assert (
        await client.get(
            "/api/v1/analyst/response/overview",
            headers={"Authorization": f"Bearer {cit_tok}"},
        )
    ).status_code == 403

    # 2. Playbook RBAC: Analyst cannot create playbook (403); Admin can create & publish
    pb_payload = {
        "slug": "custom-upi-playbook",
        "title": "Custom UPI Playbook",
        "category": "upi_payment_fraud",
        "description": "Custom test playbook",
        "steps": [{"key": "s1", "title": "Verify UPI reference", "mandatory": True}],
    }
    assert (
        await client.post(
            "/api/v1/analyst/response/playbooks",
            json=pb_payload,
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).status_code == 403

    pb_res = await client.post(
        "/api/v1/analyst/response/playbooks",
        json=pb_payload,
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert pb_res.status_code == 201
    pb_id = pb_res.json()["id"]
    pub_res = await client.post(
        f"/api/v1/analyst/response/playbooks/{pb_id}/publish",
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert pub_res.status_code == 200
    assert pub_res.json()["status"] == "published"

    # 3. Create Response Case
    case_res = await client.post(
        "/api/v1/analyst/response/cases",
        json={
            "title": "UPI Fraud Coordination Case",
            "summary": "Coordinating victim guidance and registrar abuse report.",
            "priority": "high",
            "priority_rationale": "Active financial fraud reported.",
            "incident_ids": [str(inc.id)],
            "playbook_id": pb_id,
        },
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert case_res.status_code == 201
    case_id = case_res.json()["id"]

    # Duplicate incident link rejected
    dup_lnk = await client.post(
        f"/api/v1/analyst/response/cases/{case_id}/incidents",
        json={"incident_id": str(inc.id), "rationale": "Duplicate check"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert dup_lnk.status_code == 400

    # 4. Lifecycle transitions & invalid transition rejection
    bad_trans = await client.post(
        f"/api/v1/analyst/response/cases/{case_id}/transition",
        json={"target_status": "resolved", "rationale": "Skipping steps is invalid"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert bad_trans.status_code == 400

    for st in ("assessing", "planning", "in_progress"):
        tr = await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/transition",
            json={"target_status": st, "rationale": f"Advancing workflow to {st}."},
            headers={"Authorization": f"Bearer {tok1}"},
        )
        assert tr.status_code == 200

    # Cannot mark contained without verified action or completed task
    bad_cont = await client.post(
        f"/api/v1/analyst/response/cases/{case_id}/transition",
        json={"target_status": "contained", "rationale": "Trying to contain prematurely"},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert bad_cont.status_code == 400

    # 5. Tasks & circular dependency rejection
    t1 = (
        await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/tasks",
            json={"title": "Task A", "description": "First step", "priority": "high", "is_mandatory": True},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()
    t2 = (
        await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/tasks",
            json={
                "title": "Task B",
                "description": "Depends on Task A",
                "priority": "high",
                "depends_on_task_id": t1["id"],
                "requires_approval": True,
                "requires_evidence": True,
            },
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()

    # Circular dependency A -> B -> A rejected
    circ = await client.post(
        f"/api/v1/analyst/response/tasks/{t1['id']}/dependency",
        json={"depends_on_task_id": t2["id"]},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert circ.status_code == 400

    # Complete Task A
    assert (
        await client.post(
            f"/api/v1/analyst/response/tasks/{t1['id']}/complete",
            json={"completion_notes": "First task verified and complete."},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).status_code == 200

    # Task B blocked without approval
    assert (
        await client.post(
            f"/api/v1/analyst/response/tasks/{t2['id']}/complete",
            json={"completion_notes": "Trying without approval", "evidence_reference": "VYUH-EVD-1"},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).status_code == 400

    # 6. Approval workflow & self-approval rejection
    appr = (
        await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/approvals",
            json={
                "action_summary": "Submit manual domain abuse report to registrar",
                "rationale": "Confirmed phishing domain targeting UPI users.",
                "task_id": t2["id"],
            },
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()

    # Self-approval rejected!
    self_appr = await client.post(
        f"/api/v1/analyst/response/approvals/{appr['id']}/decide",
        json={"approve": True, "rationale": "Approving my own request should fail."},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert self_appr.status_code == 400

    # Secondary analyst (ana2) approves
    dec = await client.post(
        f"/api/v1/analyst/response/approvals/{appr['id']}/decide",
        json={"approve": True, "rationale": "Reviewed evidence and confirmed abuse report."},
        headers={"Authorization": f"Bearer {tok2}"},
    )
    assert dec.status_code == 200
    assert dec.json()["status"] == "approved"

    # Now Task B can complete with evidence_reference
    assert (
        await client.post(
            f"/api/v1/analyst/response/tasks/{t2['id']}/complete",
            json={"completion_notes": "Submitted registrar report manually.", "evidence_reference": "VYUH-EVD-1"},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).status_code == 200

    # 7. Manual external action & verification
    act = (
        await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/actions",
            json={
                "action_type": "domain_reported_to_registrar",
                "description": "Submitted abuse ticket to registrar web portal.",
                "external_system": "ExampleRegistrar",
                "outcome_notes": "Ticket #REG-9912 created.",
                "approval_id": appr["id"],
            },
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()
    assert act["verification_status"] == "pending_verification"

    ver = await client.post(
        f"/api/v1/analyst/response/actions/{act['id']}/verify",
        json={"verification_status": "verified", "verification_notes": "Registrar confirmed domain suspension."},
        headers={"Authorization": f"Bearer {tok2}"},
    )
    assert ver.status_code == 200
    assert ver.json()["verification_status"] == "verified"

    # 8. Victim guidance (official 1930 & cybercrime.gov.in)
    guid = (
        await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/guidance",
            json={"category": "upi_payment_fraud"},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).json()
    assert any("1930" in r["title"] or "cybercrime.gov.in" in r["url"] for r in guid["official_resources"])
    assert (
        await client.post(
            f"/api/v1/analyst/response/guidance/{guid['id']}/handoff",
            json={"handoff_status": "handed_off"},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).status_code == 200

    # 9. Contained -> Resolved -> Closed -> Reopened
    assert (
        await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/transition",
            json={"target_status": "contained", "rationale": "Registrar suspension verified."},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).status_code == 200
    assert (
        await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/transition",
            json={
                "target_status": "resolved",
                "rationale": "All mandatory tasks and guidance completed.",
                "outcome_summary": "Domain suspended externally and victim guided to 1930.",
            },
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).status_code == 200
    assert (
        await client.post(
            f"/api/v1/analyst/response/cases/{case_id}/transition",
            json={"target_status": "closed", "rationale": "Case documentation finalized."},
            headers={"Authorization": f"Bearer {tok1}"},
        )
    ).status_code == 200
    reopen = await client.post(
        f"/api/v1/analyst/response/cases/{case_id}/transition",
        json={"target_status": "reopened", "rationale": "New related indicator reported."},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert reopen.status_code == 200
    assert len(reopen.json()["reopen_history"]) == 1


@pytest.mark.asyncio
async def test_organization_isolation_and_expired_approval(
    client: AsyncClient, db_session: AsyncSession
):
    """Verify cross-organization access is denied and expired approvals cannot authorize."""
    org1 = Organization(name="Org Alpha", organization_type="enterprise")
    org2 = Organization(name="Org Beta", organization_type="enterprise")
    db_session.add_all([org1, org2])
    await db_session.flush()

    a1, tok1 = await _create_user_and_token(db_session, "org1_ana@vyuh.org", UserRole.ANALYST)
    a2, tok2 = await _create_user_and_token(db_session, "org2_ana@vyuh.org", UserRole.ANALYST)
    db_session.add(OrganizationMembership(organization_id=org1.id, user_id=a1.id, role=OrganizationRole.ANALYST.value))
    db_session.add(OrganizationMembership(organization_id=org2.id, user_id=a2.id, role=OrganizationRole.ANALYST.value))

    inc = IncidentReport(
        report_reference="VYUH-2026-ORG01",
        category=IncidentCategory.PHISHING.value,
        title="Org1 Incident",
        description="Org1 internal phishing",
        channel=IncidentChannel.EMAIL.value,
        status=IncidentStatus.SUBMITTED.value,
        priority=IncidentPriority.NORMAL.value,
        report_summary="Org1 summary",
    )
    db_session.add(inc)
    await db_session.commit()

    case_res = await client.post(
        "/api/v1/analyst/response/cases",
        json={
            "title": "Org1 Confidential Case",
            "summary": "Scoped to Org Alpha.",
            "priority": "moderate",
            "priority_rationale": "Org1 internal triage.",
            "incident_ids": [str(inc.id)],
            "organization_id": str(org1.id),
        },
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert case_res.status_code == 201
    case_id = case_res.json()["id"]

    # Org2 analyst must be denied (403)
    cross_org = await client.get(
        f"/api/v1/analyst/response/cases/{case_id}",
        headers={"Authorization": f"Bearer {tok2}"},
    )
    assert cross_org.status_code == 403

    # Expired approval cannot be decided
    appr_res = await client.post(
        f"/api/v1/analyst/response/cases/{case_id}/approvals",
        json={"action_summary": "External action", "rationale": "Testing expiration guard."},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    appr_id = appr_res.json()["id"]
    await db_session.execute(
        sa.update(ResponseApproval)
        .where(ResponseApproval.approval_reference == appr_res.json()["approval_reference"])
        .values(expires_at=datetime.now(UTC) - timedelta(hours=1))
    )
    await db_session.commit()

    dec_exp = await client.post(
        f"/api/v1/analyst/response/approvals/{appr_id}/decide",
        json={"approve": True, "rationale": "Trying to approve expired request."},
        headers={"Authorization": f"Bearer {tok1}"},
    )
    assert dec_exp.status_code == 400

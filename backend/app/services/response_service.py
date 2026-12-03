"""Response Desk & Human-in-the-Loop Coordination Service for VYUH Phase 10."""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import (
    GuidanceHandoffStatus,
    ManualActionVerificationStatus,
    OrganizationStatus,
    PlaybookStatus,
    ResponseApprovalStatus,
    ResponseCaseStatus,
    ResponsePriority,
    ResponseTaskStatus,
    UserRole,
)
from app.models.incident import IncidentReport
from app.models.intelligence import IntelligenceLookup
from app.models.organization import OrganizationMembership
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
from app.models.risk import RiskAssessment
from app.models.user import User
from app.services.audit_service import record_audit_event
from app.services.response_playbooks import DEFAULT_PLAYBOOKS, get_guidance_template

VALID_CASE_TRANSITIONS: dict[str, set[str]] = {
    ResponseCaseStatus.OPEN.value: {ResponseCaseStatus.ASSESSING.value},
    ResponseCaseStatus.ASSESSING.value: {ResponseCaseStatus.PLANNING.value},
    ResponseCaseStatus.PLANNING.value: {
        ResponseCaseStatus.AWAITING_APPROVAL.value,
        ResponseCaseStatus.IN_PROGRESS.value,
    },
    ResponseCaseStatus.AWAITING_APPROVAL.value: {
        ResponseCaseStatus.IN_PROGRESS.value,
        ResponseCaseStatus.PLANNING.value,
    },
    ResponseCaseStatus.IN_PROGRESS.value: {
        ResponseCaseStatus.MONITORING.value,
        ResponseCaseStatus.CONTAINED.value,
    },
    ResponseCaseStatus.MONITORING.value: {ResponseCaseStatus.CONTAINED.value},
    ResponseCaseStatus.CONTAINED.value: {ResponseCaseStatus.RESOLVED.value},
    ResponseCaseStatus.RESOLVED.value: {ResponseCaseStatus.CLOSED.value},
    ResponseCaseStatus.CLOSED.value: {ResponseCaseStatus.REOPENED.value},
    ResponseCaseStatus.REOPENED.value: {
        ResponseCaseStatus.ASSESSING.value,
        ResponseCaseStatus.PLANNING.value,
        ResponseCaseStatus.IN_PROGRESS.value,
    },
}


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _gen_ref(prefix: str) -> str:
    return f"VYUH-{prefix}-{datetime.now(UTC).year}-{uuid.uuid4().hex[:6].upper()}"


class ResponseService:
    """Orchestrates human-controlled response cases, playbooks, tasks, approvals, actions, and guidance."""

    @staticmethod
    async def ensure_default_playbooks(db: AsyncSession) -> None:
        """Idempotently seeds built-in published playbooks if none exist."""
        count = int((await db.execute(sa.select(sa.func.count(ResponsePlaybook.id)))).scalar() or 0)
        if count > 0:
            return
        now = datetime.now(UTC)
        for pb in DEFAULT_PLAYBOOKS:
            db.add(
                ResponsePlaybook(
                    slug=pb["slug"],
                    version=1,
                    title=pb["title"],
                    category=pb["category"],
                    description=pb["description"],
                    status=PlaybookStatus.PUBLISHED.value,
                    steps=pb["steps"],
                    published_at=now,
                )
            )
        await db.flush()

    @staticmethod
    async def get_user_organization_ids(
        db: AsyncSession, user: User
    ) -> list[uuid.UUID] | None:
        """Returns active organization IDs for non-admin users, or None (unrestricted) for admins."""
        if user.role == UserRole.ADMINISTRATOR.value:
            return None
        rows = (
            await db.execute(
                sa.select(OrganizationMembership.organization_id).where(
                    OrganizationMembership.user_id == user.id,
                    OrganizationMembership.status == OrganizationStatus.ACTIVE.value,
                )
            )
        ).all()
        return [r[0] for r in rows]

    @staticmethod
    async def _assert_case_access(
        db: AsyncSession, case: ResponseCase, user: User
    ) -> None:
        """Enforces organization isolation for non-administrator analysts."""
        if user.role == UserRole.ADMINISTRATOR.value:
            return
        if case.organization_id is None:
            return
        mem = (
            await db.execute(
                sa.select(OrganizationMembership).where(
                    OrganizationMembership.organization_id == case.organization_id,
                    OrganizationMembership.user_id == user.id,
                    OrganizationMembership.status == OrganizationStatus.ACTIVE.value,
                )
            )
        ).scalar_one_or_none()
        if not mem:
            raise PermissionError("Access denied: user does not belong to this case's organization.")

    @staticmethod
    async def _record_timeline(
        db: AsyncSession,
        case_id: uuid.UUID,
        actor_id: uuid.UUID | None,
        event_type: str,
        description: str,
        rationale: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        db.add(
            ResponseTimelineEvent(
                case_id=case_id,
                actor_id=actor_id,
                event_type=event_type,
                description=description,
                rationale=rationale,
                metadata_json=metadata or {},
            )
        )

    @classmethod
    async def create_case(
        cls,
        db: AsyncSession,
        actor: User,
        title: str,
        summary: str,
        priority: ResponsePriority,
        priority_rationale: str,
        incident_ids: list[uuid.UUID],
        playbook_id: uuid.UUID | None = None,
        organization_id: uuid.UUID | None = None,
        objectives: list[str] | None = None,
    ) -> ResponseCase:
        """Creates a ResponseCase linked to one or more incidents and optional published playbook snapshot."""
        await cls.ensure_default_playbooks(db)

        if organization_id is not None and actor.role != UserRole.ADMINISTRATOR.value:
            allowed_orgs = await cls.get_user_organization_ids(db, actor)
            if allowed_orgs is not None and organization_id not in allowed_orgs:
                raise PermissionError(
                    "Access denied: cannot create a response case for an organization you do not belong to."
                )

        pb_snapshot = None
        if playbook_id:
            pb = (
                await db.execute(sa.select(ResponsePlaybook).where(ResponsePlaybook.id == playbook_id))
            ).scalar_one_or_none()
            if not pb:
                raise ValueError("Selected playbook not found.")
            if pb.status != PlaybookStatus.PUBLISHED.value:
                raise ValueError("Only published playbooks can be attached to a response case.")
            pb_snapshot = {
                "id": str(pb.id),
                "slug": pb.slug,
                "version": pb.version,
                "title": pb.title,
                "category": pb.category,
                "steps": pb.steps,
            }

        case = ResponseCase(
            case_reference=_gen_ref("RSP"),
            title=title.strip(),
            summary=summary.strip(),
            status=ResponseCaseStatus.OPEN.value,
            priority=priority.value,
            priority_rationale=priority_rationale.strip(),
            assigned_analyst_id=actor.id,
            organization_id=organization_id,
            playbook_id=playbook_id,
            playbook_version_snapshot=pb_snapshot,
            objectives=objectives or [],
            created_by_id=actor.id,
        )
        db.add(case)
        await db.flush()

        for iid in dict.fromkeys(incident_ids):
            inc = (
                await db.execute(
                    sa.select(IncidentReport).where(
                        IncidentReport.id == iid, IncidentReport.deleted_at.is_(None)
                    )
                )
            ).scalar_one_or_none()
            if not inc:
                raise ValueError(f"Incident {iid} not found.")
            db.add(
                ResponseCaseIncident(
                    case_id=case.id,
                    incident_id=inc.id,
                    link_rationale="Initial case intake",
                    linked_by_id=actor.id,
                )
            )

        await cls._record_timeline(
            db,
            case.id,
            actor.id,
            "CASE_CREATED",
            f"Response case {case.case_reference} created.",
            rationale=priority_rationale,
            metadata={"incident_count": len(dict.fromkeys(incident_ids))},
        )
        await record_audit_event(
            db=db,
            event_type="response_case_created",
            outcome="success",
            actor_id=actor.id,
            target_id=case.case_reference,
            details={"priority": priority.value},
        )
        await db.flush()
        return await cls.get_case_detail(db, case.id, actor)

    @classmethod
    async def get_case_detail(
        cls, db: AsyncSession, case_id: uuid.UUID, actor: User
    ) -> ResponseCase:
        stmt = (
            sa.select(ResponseCase)
            .where(ResponseCase.id == case_id)
            .options(
                selectinload(ResponseCase.incident_links).selectinload(ResponseCaseIncident.incident),
                selectinload(ResponseCase.tasks),
                selectinload(ResponseCase.approvals),
                selectinload(ResponseCase.actions),
                selectinload(ResponseCase.guidance_records),
                selectinload(ResponseCase.timeline_events),
            )
            .execution_options(populate_existing=True)
        )
        case = (await db.execute(stmt)).scalar_one_or_none()
        if not case:
            raise ValueError("Response case not found.")
        await cls._assert_case_access(db, case, actor)
        return case

    @classmethod
    async def link_incident(
        cls,
        db: AsyncSession,
        case_id: uuid.UUID,
        incident_id: uuid.UUID,
        rationale: str,
        actor: User,
    ) -> ResponseCase:
        if len(rationale.strip()) < 5:
            raise ValueError("Linking an incident requires a rationale.")
        case = await cls.get_case_detail(db, case_id, actor)

        existing = (
            await db.execute(
                sa.select(ResponseCaseIncident).where(
                    ResponseCaseIncident.case_id == case.id,
                    ResponseCaseIncident.incident_id == incident_id,
                )
            )
        ).scalar_one_or_none()
        if existing:
            raise ValueError("Incident is already linked to this response case.")

        inc = (
            await db.execute(
                sa.select(IncidentReport).where(
                    IncidentReport.id == incident_id, IncidentReport.deleted_at.is_(None)
                )
            )
        ).scalar_one_or_none()
        if not inc:
            raise ValueError("Incident not found.")

        db.add(
            ResponseCaseIncident(
                case_id=case.id,
                incident_id=inc.id,
                link_rationale=rationale.strip(),
                linked_by_id=actor.id,
            )
        )
        await cls._record_timeline(
            db, case.id, actor.id, "INCIDENT_LINKED", f"Linked {inc.report_reference}.", rationale
        )
        await record_audit_event(
            db=db,
            event_type="response_incident_linked",
            outcome="success",
            actor_id=actor.id,
            target_id=case.case_reference,
            details={"incident_reference": inc.report_reference, "rationale": rationale.strip()},
        )
        await db.flush()
        return await cls.get_case_detail(db, case.id, actor)

    @classmethod
    async def unlink_incident(
        cls,
        db: AsyncSession,
        case_id: uuid.UUID,
        incident_id: uuid.UUID,
        rationale: str,
        actor: User,
    ) -> ResponseCase:
        if len(rationale.strip()) < 10:
            raise ValueError("Unlinking an incident requires a rationale (>= 10 chars).")
        case = await cls.get_case_detail(db, case_id, actor)
        link = (
            await db.execute(
                sa.select(ResponseCaseIncident).where(
                    ResponseCaseIncident.case_id == case.id,
                    ResponseCaseIncident.incident_id == incident_id,
                )
            )
        ).scalar_one_or_none()
        if not link:
            raise ValueError("Incident link not found.")
        await db.delete(link)
        await cls._record_timeline(
            db, case.id, actor.id, "INCIDENT_UNLINKED", f"Unlinked incident {incident_id}.", rationale
        )
        await db.flush()
        return await cls.get_case_detail(db, case.id, actor)

    @classmethod
    async def transition_case(
        cls,
        db: AsyncSession,
        case_id: uuid.UUID,
        target_status: ResponseCaseStatus,
        rationale: str,
        actor: User,
        outcome_summary: str | None = None,
    ) -> ResponseCase:
        if len(rationale.strip()) < 10:
            raise ValueError("Status transition requires a rationale (>= 10 characters).")
        case = await cls.get_case_detail(db, case_id, actor)

        allowed = VALID_CASE_TRANSITIONS.get(case.status, set())
        if target_status.value not in allowed:
            raise ValueError(
                f"Invalid lifecycle transition from '{case.status}' to '{target_status.value}'."
            )

        # Containment guard: must have a verified manual action OR completed mandatory evidence-backed task
        if target_status == ResponseCaseStatus.CONTAINED:
            has_verified_action = any(
                a.verification_status == ManualActionVerificationStatus.VERIFIED.value
                for a in case.actions
            )
            has_verified_containment_task = any(
                t.status == ResponseTaskStatus.COMPLETED.value
                and t.is_mandatory
                and bool(t.evidence_reference)
                for t in case.tasks
            )
            if not (has_verified_action or has_verified_containment_task):
                raise ValueError(
                    "Cannot mark case as 'contained' without a verified manual action or an evidence-backed mandatory containment task."
                )

        # Resolution guard: requires outcome_summary and zero incomplete mandatory tasks
        if target_status == ResponseCaseStatus.RESOLVED:
            if not (outcome_summary and len(outcome_summary.strip()) >= 10) and not case.outcome_summary:
                raise ValueError("Resolving a case requires a documented outcome summary (>= 10 chars).")
            incomplete_mandatory = [
                t.title
                for t in case.tasks
                if t.is_mandatory
                and t.status not in (ResponseTaskStatus.COMPLETED.value, ResponseTaskStatus.CANCELLED.value)
            ]
            if incomplete_mandatory:
                raise ValueError(
                    f"Cannot resolve case: mandatory task(s) incomplete: {', '.join(incomplete_mandatory)}"
                )
            if outcome_summary:
                case.outcome_summary = outcome_summary.strip()

        now = datetime.now(UTC)
        if target_status == ResponseCaseStatus.CLOSED:
            case.closure_rationale = rationale.strip()
            case.closed_at = now
            case.closed_by_id = actor.id

        if target_status == ResponseCaseStatus.REOPENED:
            history = list(case.reopen_history or [])
            history.append({
                "previous_closed_at": case.closed_at.isoformat() if case.closed_at else None,
                "previous_closure_rationale": case.closure_rationale,
                "reopened_at": now.isoformat(),
                "reopened_by_id": str(actor.id),
                "reopen_rationale": rationale.strip(),
            })
            case.reopen_history = history

        prev = case.status
        case.status = target_status.value
        case.updated_at = now

        await cls._record_timeline(
            db,
            case.id,
            actor.id,
            "CASE_STATUS_CHANGED",
            f"Status transitioned from {prev} to {target_status.value}.",
            rationale=rationale.strip(),
        )
        await record_audit_event(
            db=db,
            event_type="response_case_transitioned",
            outcome="success",
            actor_id=actor.id,
            target_id=case.case_reference,
            details={"from": prev, "to": target_status.value, "rationale": rationale.strip()},
        )
        await db.flush()
        return await cls.get_case_detail(db, case.id, actor)

    @classmethod
    async def toggle_playbook_step(
        cls, db: AsyncSession, case_id: uuid.UUID, step_key: str, completed: bool, actor: User
    ) -> ResponseCase:
        case = await cls.get_case_detail(db, case_id, actor)
        steps = set(case.completed_playbook_steps or [])
        if completed:
            steps.add(step_key)
        else:
            steps.discard(step_key)
        case.completed_playbook_steps = sorted(steps)
        await cls._record_timeline(
            db,
            case.id,
            actor.id,
            "PLAYBOOK_STEP_UPDATED",
            f"Playbook step '{step_key}' marked {'completed' if completed else 'incomplete'}.",
        )
        await db.flush()
        return await cls.get_case_detail(db, case.id, actor)

    @classmethod
    async def create_task(
        cls,
        db: AsyncSession,
        case_id: uuid.UUID,
        actor: User,
        title: str,
        description: str,
        priority: ResponsePriority,
        assigned_to_id: uuid.UUID | None = None,
        due_at: datetime | None = None,
        is_mandatory: bool = False,
        depends_on_task_id: uuid.UUID | None = None,
        requires_approval: bool = False,
        requires_evidence: bool = False,
    ) -> ResponseTask:
        case = await cls.get_case_detail(db, case_id, actor)
        if depends_on_task_id:
            dep = (
                await db.execute(
                    sa.select(ResponseTask).where(
                        ResponseTask.id == depends_on_task_id, ResponseTask.case_id == case.id
                    )
                )
            ).scalar_one_or_none()
            if not dep:
                raise ValueError("Dependency task not found in this case.")

        task = ResponseTask(
            task_reference=_gen_ref("TSK"),
            case_id=case.id,
            title=title.strip(),
            description=description.strip(),
            status=(
                ResponseTaskStatus.BLOCKED.value
                if depends_on_task_id
                else ResponseTaskStatus.PENDING.value
            ),
            priority=priority.value,
            assigned_to_id=assigned_to_id or actor.id,
            due_at=due_at,
            is_mandatory=is_mandatory,
            depends_on_task_id=depends_on_task_id,
            requires_approval=requires_approval,
            requires_evidence=requires_evidence,
            created_by_id=actor.id,
        )
        db.add(task)
        await cls._record_timeline(
            db, case.id, actor.id, "TASK_CREATED", f"Created task {task.task_reference}: {task.title}"
        )
        await db.flush()
        return task

    @classmethod
    async def add_task_dependency(
        cls, db: AsyncSession, task_id: uuid.UUID, depends_on_id: uuid.UUID, actor: User
    ) -> ResponseTask:
        if task_id == depends_on_id:
            raise ValueError("A task cannot depend on itself (circular dependency).")
        task = (
            await db.execute(sa.select(ResponseTask).where(ResponseTask.id == task_id))
        ).scalar_one_or_none()
        if not task:
            raise ValueError("Task not found.")
        await cls.get_case_detail(db, task.case_id, actor)

        # Cycle detection
        cursor_id: uuid.UUID | None = depends_on_id
        visited: set[uuid.UUID] = {task_id}
        while cursor_id is not None:
            if cursor_id in visited:
                raise ValueError("Circular task dependency detected and rejected.")
            visited.add(cursor_id)
            row = (
                await db.execute(
                    sa.select(ResponseTask.depends_on_task_id).where(ResponseTask.id == cursor_id)
                )
            ).scalar_one_or_none()
            cursor_id = row

        task.depends_on_task_id = depends_on_id
        await db.flush()
        return task

    @classmethod
    async def complete_task(
        cls,
        db: AsyncSession,
        task_id: uuid.UUID,
        completion_notes: str,
        evidence_reference: str | None,
        actor: User,
    ) -> ResponseTask:
        if len(completion_notes.strip()) < 5:
            raise ValueError("Completing a task requires completion notes.")
        task = (
            await db.execute(sa.select(ResponseTask).where(ResponseTask.id == task_id))
        ).scalar_one_or_none()
        if not task:
            raise ValueError("Task not found.")
        await cls.get_case_detail(db, task.case_id, actor)

        if task.depends_on_task_id:
            dep = (
                await db.execute(
                    sa.select(ResponseTask).where(ResponseTask.id == task.depends_on_task_id)
                )
            ).scalar_one_or_none()
            if dep and dep.status != ResponseTaskStatus.COMPLETED.value:
                raise ValueError(
                    f"Task is blocked until dependency '{dep.task_reference}' is completed."
                )

        if task.requires_evidence and not (evidence_reference and evidence_reference.strip()):
            raise ValueError("This task requires an evidence reference before completion.")

        if task.requires_approval:
            now = datetime.now(UTC)
            appr = (
                await db.execute(
                    sa.select(ResponseApproval).where(
                        ResponseApproval.task_id == task.id,
                        ResponseApproval.status == ResponseApprovalStatus.APPROVED.value,
                    )
                )
            ).scalar_one_or_none()
            if not appr:
                raise ValueError("This task requires an approved ResponseApproval before completion.")
            exp = _ensure_utc(appr.expires_at)
            if exp and exp < now:
                appr.status = ResponseApprovalStatus.EXPIRED.value
                await db.flush()
                raise ValueError("Associated approval has expired.")

        task.status = ResponseTaskStatus.COMPLETED.value
        task.completion_notes = completion_notes.strip()
        task.evidence_reference = evidence_reference.strip() if evidence_reference else None
        task.completed_by_id = actor.id
        task.completed_at = datetime.now(UTC)

        await cls._record_timeline(
            db,
            task.case_id,
            actor.id,
            "TASK_COMPLETED",
            f"Completed task {task.task_reference}: {task.title}",
            rationale=completion_notes.strip(),
        )
        await db.flush()
        return task

    @classmethod
    async def request_approval(
        cls,
        db: AsyncSession,
        case_id: uuid.UUID,
        action_summary: str,
        rationale: str,
        actor: User,
        task_id: uuid.UUID | None = None,
        expires_hours: int = 24,
    ) -> ResponseApproval:
        if len(rationale.strip()) < 10:
            raise ValueError("Approval request requires a rationale (>= 10 characters).")
        case = await cls.get_case_detail(db, case_id, actor)
        fp = hashlib.sha256(f"{case.id}:{task_id}:{action_summary.strip()}".encode()).hexdigest()
        now = datetime.now(UTC)

        appr = ResponseApproval(
            approval_reference=_gen_ref("APR"),
            case_id=case.id,
            task_id=task_id,
            action_summary=action_summary.strip(),
            action_fingerprint=fp,
            requested_by_id=actor.id,
            status=ResponseApprovalStatus.PENDING.value,
            request_rationale=rationale.strip(),
            expires_at=now + timedelta(hours=expires_hours),
        )
        db.add(appr)
        await cls._record_timeline(
            db,
            case.id,
            actor.id,
            "APPROVAL_REQUESTED",
            f"Requested approval {appr.approval_reference} for: {action_summary.strip()}",
            rationale=rationale.strip(),
        )
        await record_audit_event(
            db=db,
            event_type="response_approval_requested",
            outcome="success",
            actor_id=actor.id,
            target_id=appr.approval_reference,
            details={"case_reference": case.case_reference},
        )
        await db.flush()
        return appr

    @classmethod
    async def decide_approval(
        cls,
        db: AsyncSession,
        approval_id: uuid.UUID,
        approve: bool,
        rationale: str,
        approver: User,
    ) -> ResponseApproval:
        if len(rationale.strip()) < 10:
            raise ValueError("Approval or rejection requires a rationale (>= 10 characters).")
        appr = (
            await db.execute(sa.select(ResponseApproval).where(ResponseApproval.id == approval_id))
        ).scalar_one_or_none()
        if not appr:
            raise ValueError("Approval record not found.")
        await cls.get_case_detail(db, appr.case_id, approver)

        if appr.requested_by_id == approver.id:
            raise ValueError(
                "Self-approval is prohibited: requester cannot approve their own consequential action."
            )
        if appr.status != ResponseApprovalStatus.PENDING.value:
            raise ValueError(f"Approval is already in '{appr.status}' state.")

        now = datetime.now(UTC)
        exp = _ensure_utc(appr.expires_at)
        if exp and exp < now:
            appr.status = ResponseApprovalStatus.EXPIRED.value
            await db.flush()
            raise ValueError("Cannot decide: approval request has expired.")

        appr.approver_id = approver.id
        appr.decision_rationale = rationale.strip()
        appr.decided_at = now
        appr.status = (
            ResponseApprovalStatus.APPROVED.value
            if approve
            else ResponseApprovalStatus.REJECTED.value
        )

        await cls._record_timeline(
            db,
            appr.case_id,
            approver.id,
            "APPROVAL_DECIDED",
            f"Approval {appr.approval_reference} {appr.status}.",
            rationale=rationale.strip(),
        )
        await record_audit_event(
            db=db,
            event_type=f"response_approval_{appr.status}",
            outcome="success",
            actor_id=approver.id,
            target_id=appr.approval_reference,
            details={"rationale": rationale.strip()},
        )
        await db.flush()
        return appr

    @classmethod
    async def record_manual_action(
        cls,
        db: AsyncSession,
        case_id: uuid.UUID,
        actor: User,
        action_type: str,
        description: str,
        external_system: str,
        outcome_notes: str,
        task_id: uuid.UUID | None = None,
        approval_id: uuid.UUID | None = None,
        external_reference_number: str | None = None,
        evidence_reference: str | None = None,
    ) -> ResponseActionRecord:
        """Records an external action performed manually by a human (never auto-verified)."""
        case = await cls.get_case_detail(db, case_id, actor)
        if approval_id:
            appr = (
                await db.execute(
                    sa.select(ResponseApproval).where(
                        ResponseApproval.id == approval_id, ResponseApproval.case_id == case.id
                    )
                )
            ).scalar_one_or_none()
            if not appr or appr.status != ResponseApprovalStatus.APPROVED.value:
                raise ValueError("Referenced approval is missing or not in 'approved' state.")
            now = datetime.now(UTC)
            exp = _ensure_utc(appr.expires_at)
            if exp and exp < now:
                appr.status = ResponseApprovalStatus.EXPIRED.value
                await db.flush()
                raise ValueError("Referenced approval has expired and cannot authorize an action.")
            replayed = (
                await db.execute(
                    sa.select(ResponseActionRecord.id).where(
                        ResponseActionRecord.approval_id == approval_id
                    )
                )
            ).scalar_one_or_none()
            if replayed:
                raise ValueError(
                    "Approval replay rejected: this approval has already been consumed by a recorded action."
                )

        rec = ResponseActionRecord(
            action_reference=_gen_ref("ACT"),
            case_id=case.id,
            task_id=task_id,
            approval_id=approval_id,
            action_type=action_type.strip(),
            description=description.strip(),
            external_system=external_system.strip(),
            execution_method="manual_external_execution",
            executed_by_id=actor.id,
            external_reference_number=external_reference_number,
            outcome_notes=outcome_notes.strip(),
            verification_status=ManualActionVerificationStatus.PENDING_VERIFICATION.value,
            evidence_reference=evidence_reference,
        )
        db.add(rec)
        await cls._record_timeline(
            db,
            case.id,
            actor.id,
            "MANUAL_ACTION_RECORDED",
            f"Recorded manual external action {rec.action_reference} ({action_type}) on {external_system}.",
            rationale=outcome_notes.strip(),
        )
        await record_audit_event(
            db=db,
            event_type="response_manual_action_recorded",
            outcome="success",
            actor_id=actor.id,
            target_id=rec.action_reference,
            details={"external_system": external_system},
        )
        await db.flush()
        return rec

    @classmethod
    async def verify_manual_action(
        cls,
        db: AsyncSession,
        action_id: uuid.UUID,
        verification_status: ManualActionVerificationStatus,
        verification_notes: str,
        evidence_reference: str | None,
        verifier: User,
    ) -> ResponseActionRecord:
        if verification_status == ManualActionVerificationStatus.VERIFIED and not (
            len(verification_notes.strip()) >= 10 or (evidence_reference and evidence_reference.strip())
        ):
            raise ValueError(
                "Marking an action 'verified' requires verification notes (>= 10 chars) or an evidence reference."
            )
        rec = (
            await db.execute(
                sa.select(ResponseActionRecord).where(ResponseActionRecord.id == action_id)
            )
        ).scalar_one_or_none()
        if not rec:
            raise ValueError("Manual action record not found.")
        await cls.get_case_detail(db, rec.case_id, verifier)

        rec.verification_status = verification_status.value
        rec.verification_notes = verification_notes.strip()
        if evidence_reference:
            rec.evidence_reference = evidence_reference.strip()
        rec.verified_by_id = verifier.id
        rec.verified_at = datetime.now(UTC)

        await cls._record_timeline(
            db,
            rec.case_id,
            verifier.id,
            "MANUAL_ACTION_VERIFIED",
            f"Action {rec.action_reference} verification set to '{verification_status.value}'.",
            rationale=verification_notes.strip(),
        )
        await record_audit_event(
            db=db,
            event_type="response_action_verified",
            outcome="success",
            actor_id=verifier.id,
            target_id=rec.action_reference,
            details={"verification_status": verification_status.value},
        )
        await db.flush()
        return rec

    @classmethod
    async def prepare_victim_guidance(
        cls,
        db: AsyncSession,
        case_id: uuid.UUID,
        category: str,
        language: str,
        custom_notes: str | None,
        actor: User,
        incident_id: uuid.UUID | None = None,
    ) -> VictimGuidanceRecord:
        case = await cls.get_case_detail(db, case_id, actor)
        tpl = get_guidance_template(category)
        rec = VictimGuidanceRecord(
            case_id=case.id,
            incident_id=incident_id,
            category=category,
            language=language,
            template_version="v1.0",
            guidance_title=tpl["title"],
            guidance_steps=tpl["steps"],
            official_resources=tpl["resources"],
            custom_notes=custom_notes.strip() if custom_notes else None,
            handoff_status=GuidanceHandoffStatus.PREPARED.value,
            prepared_by_id=actor.id,
        )
        db.add(rec)
        await cls._record_timeline(
            db,
            case.id,
            actor.id,
            "VICTIM_GUIDANCE_PREPARED",
            f"Prepared victim protection guidance ({tpl['title']}).",
        )
        await db.flush()
        return rec

    @classmethod
    async def update_guidance_handoff(
        cls,
        db: AsyncSession,
        guidance_id: uuid.UUID,
        handoff_status: GuidanceHandoffStatus,
        actor: User,
    ) -> VictimGuidanceRecord:
        rec = (
            await db.execute(
                sa.select(VictimGuidanceRecord).where(VictimGuidanceRecord.id == guidance_id)
            )
        ).scalar_one_or_none()
        if not rec:
            raise ValueError("Victim guidance record not found.")
        await cls.get_case_detail(db, rec.case_id, actor)
        rec.handoff_status = handoff_status.value
        if handoff_status in (
            GuidanceHandoffStatus.HANDED_OFF,
            GuidanceHandoffStatus.ACKNOWLEDGED,
        ):
            rec.handed_off_at = datetime.now(UTC)

        await cls._record_timeline(
            db,
            rec.case_id,
            actor.id,
            "VICTIM_GUIDANCE_HANDOFF",
            f"Victim guidance handoff status updated to '{handoff_status.value}'.",
        )
        await db.flush()
        return rec

    @classmethod
    async def get_case_intelligence_context(
        cls, db: AsyncSession, case: ResponseCase
    ) -> dict[str, Any]:
        """Aggregates read-only Risk Assessments & External Intel references for linked incidents."""
        inc_ids = [lnk.incident_id for lnk in case.incident_links]
        if not inc_ids:
            return {"risk_assessments": [], "intelligence_lookups": []}

        risks = (
            await db.execute(
                sa.select(RiskAssessment).where(
                    RiskAssessment.subject_type == "incident",
                    RiskAssessment.subject_id.in_(inc_ids),
                )
            )
        ).scalars().all()

        intel = (
            await db.execute(
                sa.select(IntelligenceLookup)
                .where(IntelligenceLookup.incident_id.in_(inc_ids))
                .order_by(sa.desc(IntelligenceLookup.created_at))
                .limit(20)
            )
        ).scalars().all()

        return {
            "risk_assessments": [
                {
                    "subject_reference": r.subject_reference,
                    "composite_score": r.composite_score,
                    "risk_band": r.risk_band,
                    "effective_risk_band": (
                        r.override_risk_band if (r.is_overridden and r.override_risk_band) else r.risk_band
                    ),
                    "urgency_level": r.urgency_level,
                }
                for r in risks
            ],
            "intelligence_lookups": [
                {
                    "lookup_reference": lk.lookup_reference,
                    "defanged_indicator": lk.defanged_indicator,
                    "summary_verdict": lk.summary_verdict,
                    "has_disagreement": lk.has_disagreement,
                }
                for lk in intel
            ],
        }

    @classmethod
    async def get_dashboard_overview(cls, db: AsyncSession) -> dict[str, Any]:
        """Computes authentic database-backed Response Desk telemetry."""
        await cls.ensure_default_playbooks(db)
        cases = (await db.execute(sa.select(ResponseCase))).scalars().all()
        tasks = (await db.execute(sa.select(ResponseTask))).scalars().all()
        approvals = (await db.execute(sa.select(ResponseApproval))).scalars().all()
        actions = (await db.execute(sa.select(ResponseActionRecord))).scalars().all()

        now = datetime.now(UTC)
        open_states = {
            ResponseCaseStatus.OPEN.value,
            ResponseCaseStatus.ASSESSING.value,
            ResponseCaseStatus.PLANNING.value,
            ResponseCaseStatus.AWAITING_APPROVAL.value,
            ResponseCaseStatus.IN_PROGRESS.value,
            ResponseCaseStatus.MONITORING.value,
            ResponseCaseStatus.REOPENED.value,
        }
        return {
            "open_cases": sum(1 for c in cases if c.status in open_states),
            "critical_priority_cases": sum(
                1 for c in cases if c.status in open_states and c.priority == ResponsePriority.CRITICAL.value
            ),
            "awaiting_approval_count": sum(
                1 for a in approvals if a.status == ResponseApprovalStatus.PENDING.value
            ),
            "in_progress_tasks": sum(
                1 for t in tasks if t.status == ResponseTaskStatus.IN_PROGRESS.value
            ),
            "blocked_tasks": sum(
                1 for t in tasks if t.status == ResponseTaskStatus.BLOCKED.value
            ),
            "overdue_tasks": sum(
                1
                for t in tasks
                if t.due_at
                and _ensure_utc(t.due_at) < now
                and t.status not in (ResponseTaskStatus.COMPLETED.value, ResponseTaskStatus.CANCELLED.value)
            ),
            "pending_verification_actions": sum(
                1
                for a in actions
                if a.verification_status == ManualActionVerificationStatus.PENDING_VERIFICATION.value
            ),
            "resolved_or_closed_cases": sum(
                1
                for c in cases
                if c.status in (ResponseCaseStatus.RESOLVED.value, ResponseCaseStatus.CLOSED.value)
            ),
            "unassigned_cases": sum(
                1 for c in cases if c.status in open_states and c.assigned_analyst_id is None
            ),
        }

"""Analyst Response Desk & Remediation Coordination API Router (Phase 10)."""

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import require_administrator, require_analyst, verify_csrf_protection
from app.db.session import get_db
from app.models.enums import PlaybookStatus, ResponseApprovalStatus
from app.models.response import (
    ResponseCase,
    ResponsePlaybook,
)
from app.models.user import User
from app.schemas.response import (
    ActionVerifyRequest,
    ApprovalDecisionPayload,
    ApprovalRequestPayload,
    CaseTransitionRequest,
    GuidanceHandoffRequest,
    LinkedIncidentItem,
    LinkIncidentRequest,
    ManualActionCreateRequest,
    PlaybookCreateRequest,
    PlaybookResponse,
    PlaybookStepToggleRequest,
    ResponseActionResponse,
    ResponseApprovalResponse,
    ResponseCaseCreateRequest,
    ResponseCaseDetailResponse,
    ResponseCaseListResponse,
    ResponseCaseSummary,
    ResponseDashboardOverview,
    ResponseTaskResponse,
    TaskCompleteRequest,
    TaskCreateRequest,
    TaskDependencyRequest,
    UnlinkIncidentRequest,
    VictimGuidancePrepareRequest,
    VictimGuidanceResponse,
)
from app.services.response_service import ResponseService

router = APIRouter(
    prefix="/analyst/response",
    tags=["Analyst Response Desk"],
    dependencies=[Depends(verify_csrf_protection)],
)


async def _serialize_case_detail(
    db: AsyncSession, case: ResponseCase
) -> ResponseCaseDetailResponse:
    intel_ctx = await ResponseService.get_case_intelligence_context(db, case)
    linked = [
        LinkedIncidentItem(
            incident_id=lnk.incident_id,
            report_reference=lnk.incident.report_reference,
            category=lnk.incident.category,
            title=lnk.incident.title,
            status=lnk.incident.status,
            link_rationale=lnk.link_rationale,
            linked_at=lnk.linked_at,
        )
        for lnk in case.incident_links
        if lnk.incident is not None
    ]
    return ResponseCaseDetailResponse(
        id=case.id,
        case_reference=case.case_reference,
        title=case.title,
        summary=case.summary,
        status=case.status,
        priority=case.priority,
        priority_rationale=case.priority_rationale,
        assigned_analyst_id=case.assigned_analyst_id,
        organization_id=case.organization_id,
        playbook_id=case.playbook_id,
        playbook_version_snapshot=case.playbook_version_snapshot,
        completed_playbook_steps=case.completed_playbook_steps or [],
        objectives=case.objectives or [],
        outcome_summary=case.outcome_summary,
        closure_rationale=case.closure_rationale,
        closed_at=case.closed_at,
        reopen_history=case.reopen_history or [],
        created_at=case.created_at,
        updated_at=case.updated_at,
        linked_incidents=linked,
        tasks=[ResponseTaskResponse.model_validate(t) for t in case.tasks],
        approvals=[ResponseApprovalResponse.model_validate(a) for a in case.approvals],
        actions=[ResponseActionResponse.model_validate(ac) for ac in case.actions],
        guidance_records=[VictimGuidanceResponse.model_validate(g) for g in case.guidance_records],
        timeline_events=case.timeline_events,
        intelligence_context=intel_ctx,
    )


@router.get("/overview", response_model=ResponseDashboardOverview)
async def get_response_overview(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Returns database-backed operational metrics for the Response Desk."""
    data = await ResponseService.get_dashboard_overview(db)
    await db.commit()
    return ResponseDashboardOverview(**data)


@router.get("/playbooks", response_model=list[PlaybookResponse])
async def list_playbooks(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Lists versioned human-in-the-loop playbooks."""
    await ResponseService.ensure_default_playbooks(db)
    await db.commit()
    rows = (
        await db.execute(
            sa.select(ResponsePlaybook).order_by(
                ResponsePlaybook.slug.asc(), sa.desc(ResponsePlaybook.version)
            )
        )
    ).scalars().all()
    return [PlaybookResponse.model_validate(r) for r in rows]


@router.post("/playbooks", response_model=PlaybookResponse, status_code=status.HTTP_201_CREATED)
async def create_playbook_draft(
    payload: PlaybookCreateRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_administrator),
):
    """Creates a new versioned draft playbook (Administrator only)."""
    max_ver = (
        await db.execute(
            sa.select(sa.func.max(ResponsePlaybook.version)).where(
                ResponsePlaybook.slug == payload.slug.strip()
            )
        )
    ).scalar() or 0
    pb = ResponsePlaybook(
        slug=payload.slug.strip(),
        version=int(max_ver) + 1,
        title=payload.title.strip(),
        category=payload.category.strip(),
        description=payload.description.strip(),
        status=PlaybookStatus.DRAFT.value,
        steps=payload.steps,
        created_by_id=admin_user.id,
    )
    db.add(pb)
    await db.commit()
    await db.refresh(pb)
    return PlaybookResponse.model_validate(pb)


@router.post("/playbooks/{playbook_id}/publish", response_model=PlaybookResponse)
async def publish_playbook(
    playbook_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_administrator),
):
    """Publishes a draft playbook version (becomes immutable once published)."""
    pb = (
        await db.execute(sa.select(ResponsePlaybook).where(ResponsePlaybook.id == playbook_id))
    ).scalar_one_or_none()
    if not pb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Playbook not found.")
    if pb.status != PlaybookStatus.DRAFT.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only draft playbooks can be published; published versions are immutable.",
        )
    pb.status = PlaybookStatus.PUBLISHED.value
    pb.published_at = datetime.now(UTC)
    await db.commit()
    return PlaybookResponse.model_validate(pb)


@router.get("/cases", response_model=ResponseCaseListResponse)
async def list_response_cases(
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Lists response cases scoped to the analyst's authorized organizations."""
    filters = []
    org_ids = await ResponseService.get_user_organization_ids(db, current_user)
    if org_ids is not None:
        filters.append(
            sa.or_(
                ResponseCase.organization_id.is_(None),
                ResponseCase.organization_id.in_(org_ids),
            )
        )
    if status_filter:
        filters.append(ResponseCase.status == status_filter)
    if priority:
        filters.append(ResponseCase.priority == priority)

    total = int(
        (await db.execute(sa.select(sa.func.count(ResponseCase.id)).where(*filters))).scalar() or 0
    )
    stmt = (
        sa.select(ResponseCase)
        .where(*filters)
        .options(
            selectinload(ResponseCase.incident_links),
            selectinload(ResponseCase.tasks),
            selectinload(ResponseCase.approvals),
        )
        .order_by(sa.desc(ResponseCase.updated_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()
    items = [
        ResponseCaseSummary(
            id=c.id,
            case_reference=c.case_reference,
            title=c.title,
            status=c.status,
            priority=c.priority,
            assigned_analyst_id=c.assigned_analyst_id,
            incident_count=len(c.incident_links),
            task_count=len(c.tasks),
            pending_approvals_count=sum(
                1 for a in c.approvals if a.status == ResponseApprovalStatus.PENDING.value
            ),
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in rows
    ]
    return ResponseCaseListResponse(items=items, total=total, page=page, page_size=page_size)


@router.post("/cases", response_model=ResponseCaseDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_response_case(
    payload: ResponseCaseCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Creates a new human-coordinated response case."""
    try:
        case = await ResponseService.create_case(
            db=db,
            actor=current_user,
            title=payload.title,
            summary=payload.summary,
            priority=payload.priority,
            priority_rationale=payload.priority_rationale,
            incident_ids=payload.incident_ids,
            playbook_id=payload.playbook_id,
            organization_id=payload.organization_id,
            objectives=payload.objectives,
        )
        await db.commit()
        return await _serialize_case_detail(db, case)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/cases/{case_id}", response_model=ResponseCaseDetailResponse)
async def get_response_case(
    case_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Retrieves full response case dossier."""
    try:
        case = await ResponseService.get_case_detail(db, case_id, current_user)
        return await _serialize_case_detail(db, case)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/cases/{case_id}/transition", response_model=ResponseCaseDetailResponse)
async def transition_response_case(
    case_id: uuid.UUID,
    payload: CaseTransitionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Executes a governed lifecycle transition on a response case."""
    try:
        case = await ResponseService.transition_case(
            db=db,
            case_id=case_id,
            target_status=payload.target_status,
            rationale=payload.rationale,
            actor=current_user,
            outcome_summary=payload.outcome_summary,
        )
        await db.commit()
        return await _serialize_case_detail(db, case)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/cases/{case_id}/incidents", response_model=ResponseCaseDetailResponse)
async def link_incident_to_case(
    case_id: uuid.UUID,
    payload: LinkIncidentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        case = await ResponseService.link_incident(
            db, case_id, payload.incident_id, payload.rationale, current_user
        )
        await db.commit()
        return await _serialize_case_detail(db, case)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/cases/{case_id}/incidents/{incident_id}", response_model=ResponseCaseDetailResponse)
async def unlink_incident_from_case(
    case_id: uuid.UUID,
    incident_id: uuid.UUID,
    payload: UnlinkIncidentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        case = await ResponseService.unlink_incident(
            db, case_id, incident_id, payload.rationale, current_user
        )
        await db.commit()
        return await _serialize_case_detail(db, case)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/cases/{case_id}/playbook-steps", response_model=ResponseCaseDetailResponse)
async def toggle_case_playbook_step(
    case_id: uuid.UUID,
    payload: PlaybookStepToggleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        case = await ResponseService.toggle_playbook_step(
            db, case_id, payload.step_key, payload.completed, current_user
        )
        await db.commit()
        return await _serialize_case_detail(db, case)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/cases/{case_id}/tasks", response_model=ResponseTaskResponse, status_code=status.HTTP_201_CREATED)
async def create_case_task(
    case_id: uuid.UUID,
    payload: TaskCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        task = await ResponseService.create_task(
            db=db,
            case_id=case_id,
            actor=current_user,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            assigned_to_id=payload.assigned_to_id,
            due_at=payload.due_at,
            is_mandatory=payload.is_mandatory,
            depends_on_task_id=payload.depends_on_task_id,
            requires_approval=payload.requires_approval,
            requires_evidence=payload.requires_evidence,
        )
        await db.commit()
        return ResponseTaskResponse.model_validate(task)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/tasks/{task_id}/dependency", response_model=ResponseTaskResponse)
async def add_task_dependency(
    task_id: uuid.UUID,
    payload: TaskDependencyRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        task = await ResponseService.add_task_dependency(
            db, task_id, payload.depends_on_task_id, current_user
        )
        await db.commit()
        return ResponseTaskResponse.model_validate(task)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/tasks/{task_id}/complete", response_model=ResponseTaskResponse)
async def complete_case_task(
    task_id: uuid.UUID,
    payload: TaskCompleteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        task = await ResponseService.complete_task(
            db, task_id, payload.completion_notes, payload.evidence_reference, current_user
        )
        await db.commit()
        return ResponseTaskResponse.model_validate(task)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/cases/{case_id}/approvals", response_model=ResponseApprovalResponse, status_code=status.HTTP_201_CREATED)
async def request_case_approval(
    case_id: uuid.UUID,
    payload: ApprovalRequestPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        appr = await ResponseService.request_approval(
            db=db,
            case_id=case_id,
            action_summary=payload.action_summary,
            rationale=payload.rationale,
            actor=current_user,
            task_id=payload.task_id,
            expires_hours=payload.expires_hours,
        )
        await db.commit()
        return ResponseApprovalResponse.model_validate(appr)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/approvals/{approval_id}/decide", response_model=ResponseApprovalResponse)
async def decide_case_approval(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        appr = await ResponseService.decide_approval(
            db=db,
            approval_id=approval_id,
            approve=payload.approve,
            rationale=payload.rationale,
            approver=current_user,
        )
        await db.commit()
        return ResponseApprovalResponse.model_validate(appr)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/cases/{case_id}/actions", response_model=ResponseActionResponse, status_code=status.HTTP_201_CREATED)
async def record_case_manual_action(
    case_id: uuid.UUID,
    payload: ManualActionCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        rec = await ResponseService.record_manual_action(
            db=db,
            case_id=case_id,
            actor=current_user,
            action_type=payload.action_type,
            description=payload.description,
            external_system=payload.external_system,
            outcome_notes=payload.outcome_notes,
            task_id=payload.task_id,
            approval_id=payload.approval_id,
            external_reference_number=payload.external_reference_number,
            evidence_reference=payload.evidence_reference,
        )
        await db.commit()
        return ResponseActionResponse.model_validate(rec)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/actions/{action_id}/verify", response_model=ResponseActionResponse)
async def verify_case_manual_action(
    action_id: uuid.UUID,
    payload: ActionVerifyRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        rec = await ResponseService.verify_manual_action(
            db=db,
            action_id=action_id,
            verification_status=payload.verification_status,
            verification_notes=payload.verification_notes,
            evidence_reference=payload.evidence_reference,
            verifier=current_user,
        )
        await db.commit()
        return ResponseActionResponse.model_validate(rec)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/cases/{case_id}/guidance", response_model=VictimGuidanceResponse, status_code=status.HTTP_201_CREATED)
async def prepare_case_victim_guidance(
    case_id: uuid.UUID,
    payload: VictimGuidancePrepareRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        rec = await ResponseService.prepare_victim_guidance(
            db=db,
            case_id=case_id,
            category=payload.category,
            language=payload.language,
            custom_notes=payload.custom_notes,
            actor=current_user,
            incident_id=payload.incident_id,
        )
        await db.commit()
        return VictimGuidanceResponse.model_validate(rec)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/guidance/{guidance_id}/handoff", response_model=VictimGuidanceResponse)
async def update_victim_guidance_handoff(
    guidance_id: uuid.UUID,
    payload: GuidanceHandoffRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    try:
        rec = await ResponseService.update_guidance_handoff(
            db=db,
            guidance_id=guidance_id,
            handoff_status=payload.handoff_status,
            actor=current_user,
        )
        await db.commit()
        return VictimGuidanceResponse.model_validate(rec)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

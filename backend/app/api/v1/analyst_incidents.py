"""FastAPI endpoints for Cybersecurity Analyst Incident Triage, Workflow, Notes, and Assignment."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_analyst, verify_csrf_protection
from app.db.session import get_db
from app.models.user import User
from app.schemas.incident import (
    IncidentAssignRequest,
    IncidentNoteCreateRequest,
    IncidentNoteResponse,
    IncidentPriorityUpdateRequest,
    IncidentReportDetailResponse,
    IncidentReportListResponse,
    IncidentStatusUpdateRequest,
)
from app.services.incident_service import IncidentService

router = APIRouter(prefix="/analyst/reports", tags=["Analyst Incident Triage"])
incident_service = IncidentService()


@router.get(
    "",
    response_model=IncidentReportListResponse,
    summary="List triage queue for cybersecurity analysts",
)
async def list_analyst_queue(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=15, ge=1, le=50, description="Items per page"),
    status: str | None = Query(default=None, description="Filter by status"),
    priority: str | None = Query(default=None, description="Filter by priority tier"),
    category: str | None = Query(default=None, description="Filter by category"),
    search: str | None = Query(default=None, description="Search reference, title, or service"),
    db: AsyncSession = Depends(get_db),
    _current_analyst: User = Depends(require_analyst),
) -> IncidentReportListResponse:
    """Returns the prioritized investigation queue with filters for authorized analysts."""
    items, total = await incident_service.get_analyst_queue(
        page=page,
        page_size=page_size,
        status_filter=status,
        priority_filter=priority,
        category_filter=category,
        search_query=search,
        db=db,
    )
    return IncidentReportListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{report_id}",
    response_model=IncidentReportDetailResponse,
    summary="Get full incident report for analyst review",
)
async def get_analyst_report_detail(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _current_analyst: User = Depends(require_analyst),
) -> IncidentReportDetailResponse:
    """Retrieves comprehensive report data including internal notes, timeline, and duplicate candidates."""
    detail = await incident_service.get_analyst_report_by_id(report_id=report_id, db=db)
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident report not found.",
        )
    return detail


@router.patch(
    "/{report_id}/status",
    response_model=IncidentReportDetailResponse,
    summary="Update report lifecycle status",
)
async def update_report_status(
    report_id: uuid.UUID,
    payload: IncidentStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
    _csrf: None = Depends(verify_csrf_protection),
) -> IncidentReportDetailResponse:
    """Transitions report through governed lifecycle states (SUBMITTED -> TRIAGE -> UNDER_REVIEW, etc.)."""
    try:
        report = await incident_service.update_status(
            report_id=report_id,
            new_status=payload.status,
            reason=payload.reason,
            actor=current_analyst,
            db=db,
        )
        detail = await incident_service.get_analyst_report_by_id(report_id=report.id, db=db)
        return detail  # type: ignore[return-value]
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.patch(
    "/{report_id}/priority",
    response_model=IncidentReportDetailResponse,
    summary="Override incident priority tier",
)
async def update_report_priority(
    report_id: uuid.UUID,
    payload: IncidentPriorityUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
    _csrf: None = Depends(verify_csrf_protection),
) -> IncidentReportDetailResponse:
    """Overrides report priority tier with mandatory audit reason."""
    try:
        report = await incident_service.update_priority(
            report_id=report_id,
            new_priority=payload.priority,
            reason=payload.reason,
            actor=current_analyst,
            db=db,
        )
        detail = await incident_service.get_analyst_report_by_id(report_id=report.id, db=db)
        return detail  # type: ignore[return-value]
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/{report_id}/notes",
    response_model=IncidentNoteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an internal analyst note",
)
async def add_analyst_note(
    report_id: uuid.UUID,
    payload: IncidentNoteCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
    _csrf: None = Depends(verify_csrf_protection),
) -> IncidentNoteResponse:
    """Appends an internal note visible only to authorized analysts and administrators."""
    try:
        note = await incident_service.add_note(
            report_id=report_id,
            note_type=payload.note_type,
            content=payload.content,
            author=current_analyst,
            db=db,
        )
        return IncidentNoteResponse(
            id=note.id,
            note_type=note.note_type,  # type: ignore[arg-type]
            content=note.content,
            author_id=current_analyst.id,
            author_name=current_analyst.display_name,
            created_at=note.created_at,
            updated_at=note.updated_at,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/{report_id}/assign",
    response_model=IncidentReportDetailResponse,
    summary="Assign incident report to an analyst",
)
async def assign_report(
    report_id: uuid.UUID,
    payload: IncidentAssignRequest,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
    _csrf: None = Depends(verify_csrf_protection),
) -> IncidentReportDetailResponse:
    """Assigns or reassigns an incident report to an analyst."""
    try:
        report = await incident_service.assign_analyst(
            report_id=report_id,
            analyst_id=payload.analyst_id,
            reason=payload.reason,
            assigned_by=current_analyst,
            db=db,
        )
        detail = await incident_service.get_analyst_report_by_id(report_id=report.id, db=db)
        return detail  # type: ignore[return-value]
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

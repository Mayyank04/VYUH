"""Analyst API Router for Phase 7 Campaign Candidates, Clustered Threat Analysis, and Review."""

import uuid
from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_db, require_analyst, verify_csrf_protection
from app.models.campaign import (
    Campaign,
    CampaignDetectionRun,
    CampaignEntityMembership,
    CampaignIncidentMembership,
)
from app.models.user import User
from app.schemas.campaign import (
    CampaignCandidateExplanationResponse,
    CampaignDetailResponse,
    CampaignDetectionRunResponse,
    CampaignDetectRequest,
    CampaignEntityMembershipResponse,
    CampaignIncidentMembershipResponse,
    CampaignListResponse,
    CampaignMembershipRequest,
    CampaignMergeRequest,
    CampaignReviewRequest,
    CampaignSplitRequest,
    CampaignStatsResponse,
    CampaignSummaryResponse,
)
from app.services.campaign_service import CampaignService

router = APIRouter(
    prefix="/analyst/campaigns",
    tags=["Analyst Campaigns"],
    dependencies=[Depends(require_analyst), Depends(verify_csrf_protection)],
)


@router.get("/stats", response_model=CampaignStatsResponse)
async def get_campaign_telemetry(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Returns authentic, real-time campaign candidate metrics and detection run status."""
    return await CampaignService.get_telemetry_stats(db)


@router.get("", response_model=CampaignListResponse)
async def list_campaign_candidates(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    signal_type: str | None = Query(default=None),
    q: str | None = Query(default=None),
) -> Any:
    """Lists and filters campaign candidates with pagination."""
    query = sa.select(Campaign)

    if status_filter and status_filter != "all":
        query = query.where(Campaign.status == status_filter)
    if signal_type and signal_type != "all":
        query = query.where(Campaign.primary_signal_type == signal_type)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.where(
            sa.or_(
                Campaign.name.ilike(term),
                Campaign.campaign_reference.ilike(term),
                Campaign.description.ilike(term),
            )
        )

    # Count total matching
    count_stmt = sa.select(sa.func.count()).select_from(query.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    # Apply ordering and pagination
    query = query.order_by(sa.desc(Campaign.last_observed_at)).offset((page - 1) * page_size).limit(page_size)
    res = await db.execute(query)
    campaigns = res.scalars().all()

    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return {
        "items": [CampaignSummaryResponse.model_validate(c) for c in campaigns],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/detection-runs", response_model=list[CampaignDetectionRunResponse])
async def list_detection_runs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(default=20, ge=1, le=50),
) -> Any:
    """Returns chronological audit logs of campaign detection executions."""
    stmt = sa.select(CampaignDetectionRun).order_by(sa.desc(CampaignDetectionRun.started_at)).limit(limit)
    res = await db.execute(stmt)
    runs = res.scalars().all()
    return [CampaignDetectionRunResponse.model_validate(r) for r in runs]


@router.get("/{campaign_id_or_ref}", response_model=CampaignDetailResponse)
async def get_campaign_detail(
    campaign_id_or_ref: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieves full campaign dossier including all incident memberships, entity memberships, and explanations."""
    query = sa.select(Campaign).options(
        selectinload(Campaign.incident_memberships).selectinload(CampaignIncidentMembership.incident),
        selectinload(Campaign.entity_memberships).selectinload(CampaignEntityMembership.entity),
        selectinload(Campaign.explanations),
    )

    try:
        camp_uuid = uuid.UUID(campaign_id_or_ref)
        query = query.where(Campaign.id == camp_uuid)
    except ValueError:
        query = query.where(Campaign.campaign_reference == campaign_id_or_ref)

    res = await db.execute(query)
    campaign = res.scalar_one_or_none()

    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Campaign candidate '{campaign_id_or_ref}' not found.",
        )

    # Format incident memberships
    inc_memberships = []
    for m in campaign.incident_memberships:
        inc_memberships.append(
            CampaignIncidentMembershipResponse(
                id=m.id,
                campaign_id=m.campaign_id,
                incident_id=m.incident_id,
                incident_reference=m.incident.report_reference if m.incident else None,
                category=m.incident.category if m.incident else None,
                title=m.incident.title if m.incident else None,
                membership_status=m.membership_status,
                membership_type=m.membership_type,
                inclusion_reason=m.inclusion_reason,
                supporting_entity_ids=m.supporting_entity_ids,
                supporting_relationship_ids=m.supporting_relationship_ids,
                added_at=m.added_at,
                removed_at=m.removed_at,
                analyst_rationale=m.analyst_rationale,
            )
        )

    # Format entity memberships
    ent_memberships = []
    for e in campaign.entity_memberships:
        ent_memberships.append(
            CampaignEntityMembershipResponse(
                id=e.id,
                campaign_id=e.campaign_id,
                entity_id=e.entity_id,
                entity_reference=e.entity.entity_reference if e.entity else None,
                entity_type=e.entity.entity_type if e.entity else None,
                canonical_value=e.entity.canonical_value if e.entity else None,
                safe_display_value=e.entity.safe_display_value if e.entity else None,
                entity_role=e.entity_role,
                is_primary_pivot=e.is_primary_pivot,
                is_generic_infrastructure=e.is_generic_infrastructure,
                membership_type=e.membership_type,
                inclusion_reason=e.inclusion_reason,
                supporting_incident_ids=e.supporting_incident_ids,
                added_at=e.added_at,
            )
        )

    # Format explanations
    explanations = [
        CampaignCandidateExplanationResponse.model_validate(exp) for exp in campaign.explanations
    ]

    base_summary = CampaignSummaryResponse.model_validate(campaign)
    return CampaignDetailResponse(
        **base_summary.model_dump(),
        incident_memberships=inc_memberships,
        entity_memberships=ent_memberships,
        explanations=explanations,
    )


@router.get("/{campaign_id}/graph")
async def get_campaign_graph_visualization(
    campaign_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Returns interactive SVG graph layout for the specified campaign cluster."""
    try:
        return await CampaignService.get_campaign_graph(db, campaign_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.post("/detect", response_model=CampaignDetectionRunResponse)
async def trigger_campaign_detection(
    payload: CampaignDetectRequest = CampaignDetectRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Manually triggers a deterministic campaign candidate detection run."""
    run = await CampaignService.run_detection(
        db=db,
        run_mode=payload.run_mode,
        initiator_id=current_user.id,
        time_window_days=payload.time_window_days,
    )
    return CampaignDetectionRunResponse.model_validate(run)


@router.post("/{campaign_id}/review", response_model=CampaignSummaryResponse)
async def review_campaign_lifecycle(
    campaign_id: uuid.UUID,
    payload: CampaignReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Transitions campaign status (confirm, reject, monitor, etc.) with mandatory analyst rationale."""
    try:
        updated = await CampaignService.review_campaign(
            db=db,
            campaign_id=campaign_id,
            new_status=payload.new_status,
            analyst_id=current_user.id,
            rationale=payload.rationale,
        )
        return CampaignSummaryResponse.model_validate(updated)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.post("/{campaign_id}/incidents", response_model=CampaignIncidentMembershipResponse)
async def add_incident_membership(
    campaign_id: uuid.UUID,
    payload: CampaignMembershipRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Manually links an incident report to a campaign cluster."""
    try:
        mem = await CampaignService.add_incident_membership(
            db=db,
            campaign_id=campaign_id,
            incident_id=payload.incident_id,
            analyst_id=current_user.id,
            rationale=payload.rationale,
        )
        return CampaignIncidentMembershipResponse.model_validate(mem)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.delete("/{campaign_id}/incidents/{incident_id}", response_model=CampaignIncidentMembershipResponse)
async def remove_incident_membership(
    campaign_id: uuid.UUID,
    incident_id: uuid.UUID,
    rationale: str = Query(..., min_length=4),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Disassociates an incident report from a campaign cluster with mandatory rationale."""
    try:
        mem = await CampaignService.remove_incident_membership(
            db=db,
            campaign_id=campaign_id,
            incident_id=incident_id,
            analyst_id=current_user.id,
            rationale=rationale,
        )
        return CampaignIncidentMembershipResponse.model_validate(mem)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post("/split", response_model=CampaignSummaryResponse)
async def split_campaign_cluster(
    payload: CampaignSplitRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Splits selected incidents into a new candidate cluster."""
    try:
        new_camp = await CampaignService.split_campaign(
            db=db,
            source_campaign_id=payload.source_campaign_id,
            target_incident_ids=payload.target_incident_ids,
            new_name=payload.new_name,
            analyst_id=current_user.id,
            rationale=payload.rationale,
        )
        return CampaignSummaryResponse.model_validate(new_camp)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post("/merge", response_model=CampaignSummaryResponse)
async def merge_campaign_clusters(
    payload: CampaignMergeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Merges a source campaign into a surviving target campaign cluster."""
    try:
        merged = await CampaignService.merge_campaigns(
            db=db,
            source_campaign_id=payload.source_campaign_id,
            target_campaign_id=payload.target_campaign_id,
            analyst_id=current_user.id,
            rationale=payload.rationale,
        )
        return CampaignSummaryResponse.model_validate(merged)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

"""Analyst Risk Engine & Composite Scoring API Router for VYUH Phase 8."""

import uuid

import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_analyst, verify_csrf_protection
from app.db.session import get_db
from app.models.enums import RiskSubjectType
from app.models.risk import RiskAssessment, RiskAssessmentHistory, RiskOverride
from app.models.user import User
from app.schemas.risk import (
    RiskAssessmentListItem,
    RiskAssessmentListResponse,
    RiskAssessmentResponse,
    RiskHistoryItem,
    RiskMethodologyResponse,
    RiskOverrideEntry,
    RiskOverrideInfo,
    RiskOverrideRequest,
    RiskReassessRequest,
    RiskReconcileResponse,
    RiskRestoreOrDisputeRequest,
    RiskTelemetryResponse,
)
from app.services.audit_service import record_audit_event
from app.services.rate_limiter import auth_rate_limiter, get_client_ip
from app.services.risk_rules import (
    DIMENSION_WEIGHTS,
    ENGINE_VERSION,
    MANDATORY_LIMITATIONS_TEXT,
    RISK_BAND_THRESHOLDS,
)
from app.services.risk_service import RiskService

router = APIRouter(
    prefix="/analyst/risk",
    tags=["Analyst Risk Engine"],
    dependencies=[Depends(verify_csrf_protection)],
)


def _to_assessment_response(a: RiskAssessment) -> RiskAssessmentResponse:
    effective_band = a.override_risk_band if (a.is_overridden and a.override_risk_band) else a.risk_band
    return RiskAssessmentResponse(
        id=a.id,
        assessment_reference=a.assessment_reference,
        subject_type=a.subject_type,
        subject_id=a.subject_id,
        subject_reference=a.subject_reference,
        engine_version=a.engine_version,
        input_fingerprint=a.input_fingerprint,
        threat_severity_score=a.threat_severity_score,
        exposure_score=a.exposure_score,
        impact_score=a.impact_score,
        corroboration_score=a.corroboration_score,
        composite_score=a.composite_score,
        risk_band=a.risk_band,
        effective_risk_band=effective_band,
        confidence_score=a.confidence_score,
        confidence_level=a.confidence_level,
        urgency_score=a.urgency_score,
        urgency_level=a.urgency_level,
        summary=a.summary,
        limitations_text=a.limitations_text,
        contributing_signals=a.contributing_signals or [],
        mitigating_signals=a.mitigating_signals or [],
        missing_information=a.missing_information or [],
        calculation_trace=a.calculation_trace or {},
        is_stale=a.is_stale,
        stale_reason=a.stale_reason,
        override_state=RiskOverrideInfo(
            is_overridden=a.is_overridden,
            is_disputed=a.is_disputed,
            override_risk_band=a.override_risk_band,
            override_reason=a.override_reason,
            override_by_id=a.override_by_id,
            override_at=a.override_at,
        ),
        assessed_at=a.assessed_at,
        updated_at=a.updated_at,
    )


def _validate_subject_type(subject_type: str) -> str:
    if subject_type not in {t.value for t in RiskSubjectType}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid subject_type '{subject_type}'. Must be incident, entity, or campaign.",
        )
    return subject_type


@router.get("/telemetry", response_model=RiskTelemetryResponse)
async def get_risk_telemetry(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Returns authentic operational risk engine telemetry."""
    return await RiskService.get_telemetry(db)


@router.get("/methodology", response_model=RiskMethodologyResponse)
async def get_risk_methodology(
    _: User = Depends(require_analyst),
):
    """Returns transparent deterministic scoring methodology and safeguards."""
    return RiskMethodologyResponse(
        engine_version=ENGINE_VERSION,
        weights=DIMENSION_WEIGHTS,
        risk_bands=[
            {"band": level.value, "min_score": threshold}
            for threshold, level in RISK_BAND_THRESHOLDS
        ],
        safeguards=[
            "Uncorroborated incidents without verified evidence, strong scanner signal, or high-specificity IOC are capped at 59 (Moderate).",
            "Generic shared infrastructure (public email, URL shorteners, public DNS/CDN, messaging roots) contributes 0 to exposure and entities are capped at 19 (Informational).",
            "Analyst-rejected campaigns contribute 0 to member incidents and are capped at 19 (Informational).",
            "Candidate campaigns are capped at +5 exposure and cannot elevate an incident to Critical.",
            "Analyst overrides never mutate the underlying engine score or calculation trace.",
        ],
        limitations=MANDATORY_LIMITATIONS_TEXT,
    )


@router.get("/assessments", response_model=RiskAssessmentListResponse)
async def list_risk_assessments(
    subject_type: str | None = Query(default=None),
    risk_band: str | None = Query(default=None),
    urgency_level: str | None = Query(default=None),
    is_stale: bool | None = Query(default=None),
    is_overridden: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Lists persisted risk assessments with filtering and pagination."""
    filters = []
    if subject_type:
        _validate_subject_type(subject_type)
        filters.append(RiskAssessment.subject_type == subject_type)
    if risk_band:
        filters.append(RiskAssessment.risk_band == risk_band)
    if urgency_level:
        filters.append(RiskAssessment.urgency_level == urgency_level)
    if is_stale is not None:
        filters.append(RiskAssessment.is_stale == is_stale)
    if is_overridden is not None:
        filters.append(RiskAssessment.is_overridden == is_overridden)

    total = int(
        (await db.execute(sa.select(sa.func.count(RiskAssessment.id)).where(*filters))).scalar() or 0
    )
    stmt = (
        sa.select(RiskAssessment)
        .where(*filters)
        .order_by(sa.desc(RiskAssessment.composite_score), sa.desc(RiskAssessment.assessed_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()
    items = [
        RiskAssessmentListItem(
            id=a.id,
            assessment_reference=a.assessment_reference,
            subject_type=a.subject_type,
            subject_id=a.subject_id,
            subject_reference=a.subject_reference,
            composite_score=a.composite_score,
            risk_band=a.risk_band,
            effective_risk_band=(
                a.override_risk_band if (a.is_overridden and a.override_risk_band) else a.risk_band
            ),
            urgency_level=a.urgency_level,
            urgency_score=a.urgency_score,
            confidence_level=a.confidence_level,
            confidence_score=a.confidence_score,
            is_stale=a.is_stale,
            is_overridden=a.is_overridden,
            is_disputed=a.is_disputed,
            assessed_at=a.assessed_at,
        )
        for a in rows
    ]
    return RiskAssessmentListResponse(items=items, total=total, page=page, page_size=page_size)


@router.post("/reconcile", response_model=RiskReconcileResponse)
async def reconcile_risk_assessments(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Runs idempotent bounded reconciliation across incidents, entities, and campaigns."""
    await auth_rate_limiter.check_rate_limit(
        f"risk_reconcile:{get_client_ip(request)}", max_requests=10, window_seconds=60
    )
    summary = await RiskService.reconcile_all(db, limit=200)
    await record_audit_event(
        db=db,
        event_type="risk_reconciliation_executed",
        outcome="success",
        actor_id=current_user.id,
        details=summary,
    )
    await db.commit()
    return RiskReconcileResponse(**summary)


@router.get("/incidents/{incident_id}", response_model=RiskAssessmentResponse)
async def get_incident_risk(
    incident_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Retrieves (or evaluates on demand) the RiskAssessment for an IncidentReport."""
    stmt = sa.select(RiskAssessment).where(
        RiskAssessment.subject_type == RiskSubjectType.INCIDENT.value,
        RiskAssessment.subject_id == incident_id,
    )
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing and not existing.is_stale:
        return _to_assessment_response(existing)

    assessed = await RiskService.assess_incident(db, incident_id, trigger_reason="on_demand_lookup")
    if not assessed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    await db.commit()
    return _to_assessment_response(assessed)


@router.post("/incidents/{incident_id}/reassess", response_model=RiskAssessmentResponse)
async def reassess_incident_risk(
    incident_id: uuid.UUID,
    request: Request,
    payload: RiskReassessRequest | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Manually triggers deterministic reassessment for an IncidentReport."""
    await auth_rate_limiter.check_rate_limit(
        f"risk_reassess:{get_client_ip(request)}", max_requests=30, window_seconds=60
    )
    req = payload or RiskReassessRequest()
    assessed = await RiskService.assess_incident(
        db, incident_id, trigger_reason=req.reason, force=req.force
    )
    if not assessed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    await record_audit_event(
        db=db,
        event_type="risk_incident_reassessed",
        outcome="success",
        actor_id=current_user.id,
        target_id=str(incident_id),
        details={"score": assessed.composite_score, "band": assessed.risk_band},
    )
    await db.commit()
    return _to_assessment_response(assessed)


@router.get("/entities/{entity_id}", response_model=RiskAssessmentResponse)
async def get_entity_risk(
    entity_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Retrieves (or evaluates on demand) the RiskAssessment for a ThreatGraph GraphEntity."""
    stmt = sa.select(RiskAssessment).where(
        RiskAssessment.subject_type == RiskSubjectType.ENTITY.value,
        RiskAssessment.subject_id == entity_id,
    )
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing and not existing.is_stale:
        return _to_assessment_response(existing)

    assessed = await RiskService.assess_entity(db, entity_id, trigger_reason="on_demand_lookup")
    if not assessed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entity not found.")
    await db.commit()
    return _to_assessment_response(assessed)


@router.post("/entities/{entity_id}/reassess", response_model=RiskAssessmentResponse)
async def reassess_entity_risk(
    entity_id: uuid.UUID,
    request: Request,
    payload: RiskReassessRequest | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Manually triggers deterministic reassessment for a GraphEntity."""
    await auth_rate_limiter.check_rate_limit(
        f"risk_reassess:{get_client_ip(request)}", max_requests=30, window_seconds=60
    )
    req = payload or RiskReassessRequest()
    assessed = await RiskService.assess_entity(
        db, entity_id, trigger_reason=req.reason, force=req.force
    )
    if not assessed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entity not found.")
    await record_audit_event(
        db=db,
        event_type="risk_entity_reassessed",
        outcome="success",
        actor_id=current_user.id,
        target_id=str(entity_id),
        details={"score": assessed.composite_score, "band": assessed.risk_band},
    )
    await db.commit()
    return _to_assessment_response(assessed)


@router.get("/campaigns/{campaign_id}", response_model=RiskAssessmentResponse)
async def get_campaign_risk(
    campaign_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Retrieves (or evaluates on demand) the RiskAssessment for a Campaign."""
    stmt = sa.select(RiskAssessment).where(
        RiskAssessment.subject_type == RiskSubjectType.CAMPAIGN.value,
        RiskAssessment.subject_id == campaign_id,
    )
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing and not existing.is_stale:
        return _to_assessment_response(existing)

    assessed = await RiskService.assess_campaign(db, campaign_id, trigger_reason="on_demand_lookup")
    if not assessed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    await db.commit()
    return _to_assessment_response(assessed)


@router.post("/campaigns/{campaign_id}/reassess", response_model=RiskAssessmentResponse)
async def reassess_campaign_risk(
    campaign_id: uuid.UUID,
    request: Request,
    payload: RiskReassessRequest | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Manually triggers deterministic reassessment for a Campaign."""
    await auth_rate_limiter.check_rate_limit(
        f"risk_reassess:{get_client_ip(request)}", max_requests=30, window_seconds=60
    )
    req = payload or RiskReassessRequest()
    assessed = await RiskService.assess_campaign(
        db, campaign_id, trigger_reason=req.reason, force=req.force
    )
    if not assessed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    await record_audit_event(
        db=db,
        event_type="risk_campaign_reassessed",
        outcome="success",
        actor_id=current_user.id,
        target_id=str(campaign_id),
        details={"score": assessed.composite_score, "band": assessed.risk_band},
    )
    await db.commit()
    return _to_assessment_response(assessed)


@router.get("/{subject_type}/{subject_id}/history", response_model=list[RiskHistoryItem])
async def get_risk_history(
    subject_type: str,
    subject_id: uuid.UUID,
    limit: int = Query(default=25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Returns immutable risk assessment history entries for a subject."""
    _validate_subject_type(subject_type)
    stmt = (
        sa.select(RiskAssessmentHistory)
        .where(
            RiskAssessmentHistory.subject_type == subject_type,
            RiskAssessmentHistory.subject_id == subject_id,
        )
        .order_by(sa.desc(RiskAssessmentHistory.created_at))
        .limit(limit)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [RiskHistoryItem.model_validate(r) for r in rows]


@router.post("/{subject_type}/{subject_id}/override", response_model=RiskAssessmentResponse)
async def override_risk_assessment(
    subject_type: str,
    subject_id: uuid.UUID,
    payload: RiskOverrideRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Overrides the effective risk band with mandatory rationale, preserving engine score."""
    _validate_subject_type(subject_type)
    try:
        updated = await RiskService.apply_override(
            db=db,
            subject_type=subject_type,
            subject_id=subject_id,
            override_band=payload.override_risk_band.value,
            rationale=payload.rationale,
            analyst=current_user,
        )
        await db.commit()
        return _to_assessment_response(updated)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{subject_type}/{subject_id}/restore", response_model=RiskAssessmentResponse)
async def restore_risk_assessment(
    subject_type: str,
    subject_id: uuid.UUID,
    payload: RiskRestoreOrDisputeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Restores the engine-generated risk band and logs the restoration."""
    _validate_subject_type(subject_type)
    try:
        updated = await RiskService.restore_override(
            db=db,
            subject_type=subject_type,
            subject_id=subject_id,
            rationale=payload.rationale,
            analyst=current_user,
        )
        await db.commit()
        return _to_assessment_response(updated)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{subject_type}/{subject_id}/dispute", response_model=RiskAssessmentResponse)
async def dispute_risk_assessment(
    subject_type: str,
    subject_id: uuid.UUID,
    payload: RiskRestoreOrDisputeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Flags an assessment as disputed for secondary review."""
    _validate_subject_type(subject_type)
    try:
        updated = await RiskService.dispute_assessment(
            db=db,
            subject_type=subject_type,
            subject_id=subject_id,
            rationale=payload.rationale,
            analyst=current_user,
        )
        await db.commit()
        return _to_assessment_response(updated)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{subject_type}/{subject_id}/overrides", response_model=list[RiskOverrideEntry])
async def get_risk_overrides(
    subject_type: str,
    subject_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Returns the immutable analyst override/restoration ledger for a subject."""
    _validate_subject_type(subject_type)
    stmt = (
        sa.select(RiskOverride)
        .join(RiskAssessment, RiskAssessment.id == RiskOverride.assessment_id)
        .where(
            RiskAssessment.subject_type == subject_type,
            RiskAssessment.subject_id == subject_id,
        )
        .order_by(sa.desc(RiskOverride.created_at))
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [RiskOverrideEntry.model_validate(r) for r in rows]

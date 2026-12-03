"""Analyst External Threat Intelligence API Router for VYUH Phase 9."""

import uuid

import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import require_analyst, verify_csrf_protection
from app.db.session import get_db
from app.intelligence.service import IntelligenceService
from app.models.intelligence import IntelligenceLookup
from app.models.user import User
from app.schemas.intelligence import (
    IntelCacheInvalidateRequest,
    IntelLookupListResponse,
    IntelLookupRequest,
    IntelLookupResponse,
    IntelReviewRequest,
    IntelTelemetryResponse,
    PrivacyPreviewRequest,
    PrivacyPreviewResponse,
    ProviderStatusResponse,
    ProviderToggleRequest,
)
from app.services.rate_limiter import auth_rate_limiter, get_client_ip

router = APIRouter(
    prefix="/analyst/intelligence",
    tags=["Analyst External Intelligence"],
    dependencies=[Depends(verify_csrf_protection)],
)


@router.get("/telemetry", response_model=IntelTelemetryResponse)
async def get_intel_telemetry(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Returns authentic external intelligence telemetry."""
    return await IntelligenceService.get_telemetry(db)


@router.get("/providers", response_model=list[ProviderStatusResponse])
async def list_intel_providers(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Lists all registered external providers and their configuration/enablement state (no secrets)."""
    return await IntelligenceService.list_provider_statuses(db)


@router.post("/providers/{provider_id}/toggle", response_model=ProviderStatusResponse)
async def toggle_intel_provider(
    provider_id: str,
    payload: ProviderToggleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Enables or disables a configured provider locally."""
    try:
        updated = await IntelligenceService.set_provider_enabled(
            db=db, provider_id=provider_id, enabled=payload.is_enabled, analyst=current_user
        )
        await db.commit()
        return updated
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/preview", response_model=PrivacyPreviewResponse)
async def preview_indicator_privacy(
    payload: PrivacyPreviewRequest,
    _: User = Depends(require_analyst),
):
    """Runs local-only privacy validation and safe URL transformation preview (no external calls)."""
    res = IntelligenceService.preview_privacy(payload.indicator_type, payload.raw_value)
    return PrivacyPreviewResponse(
        is_allowed=res.is_allowed,
        indicator_type=res.indicator_type.value,
        original_defanged=res.original_defanged,
        sanitized_indicator=res.sanitized_indicator,
        sanitized_defanged=res.sanitized_defanged,
        was_transformed=res.was_transformed,
        rejection_reason=res.rejection_reason,
        warnings=res.warnings,
        transformation_notes=res.transformation_notes,
    )


@router.post("/lookup", response_model=IntelLookupResponse)
async def execute_intel_lookup(
    payload: IntelLookupRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Executes an explicit, consented, privacy-validated external intelligence lookup."""
    await auth_rate_limiter.check_rate_limit(
        f"intel_lookup:{get_client_ip(request)}", max_requests=20, window_seconds=60
    )
    try:
        lookup = await IntelligenceService.execute_lookup(
            db=db,
            analyst=current_user,
            indicator_type=payload.indicator_type,
            raw_value=payload.raw_value,
            provider_ids=payload.provider_ids,
            consent_confirmed=payload.consent_confirmed,
            confirmed_sanitized_indicator=payload.confirmed_sanitized_indicator,
            incident_id=payload.incident_id,
            entity_id=payload.entity_id,
            campaign_id=payload.campaign_id,
            bypass_cache=payload.bypass_cache,
        )
        await db.commit()
        return IntelLookupResponse.model_validate(lookup)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/lookups", response_model=IntelLookupListResponse)
async def list_intel_lookups(
    indicator_type: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Lists past external intelligence lookups with pagination."""
    filters = []
    if indicator_type:
        filters.append(IntelligenceLookup.indicator_type == indicator_type)

    total = int(
        (await db.execute(sa.select(sa.func.count(IntelligenceLookup.id)).where(*filters))).scalar()
        or 0
    )
    stmt = (
        sa.select(IntelligenceLookup)
        .where(*filters)
        .options(selectinload(IntelligenceLookup.results))
        .order_by(sa.desc(IntelligenceLookup.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return IntelLookupListResponse(
        items=[IntelLookupResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/lookups/{lookup_id}", response_model=IntelLookupResponse)
async def get_intel_lookup_detail(
    lookup_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_analyst),
):
    """Retrieves a single external intelligence lookup dossier."""
    stmt = (
        sa.select(IntelligenceLookup)
        .where(IntelligenceLookup.id == lookup_id)
        .options(selectinload(IntelligenceLookup.results))
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lookup not found.")
    return IntelLookupResponse.model_validate(row)


@router.post("/lookups/{lookup_id}/review", response_model=IntelLookupResponse)
async def review_intel_lookup(
    lookup_id: uuid.UUID,
    payload: IntelReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Records analyst annotation/review on an external lookup without mutating provider results."""
    try:
        updated = await IntelligenceService.review_lookup(
            db=db,
            lookup_id=lookup_id,
            action=payload.action,
            rationale=payload.rationale,
            analyst=current_user,
        )
        await db.commit()
        return IntelLookupResponse.model_validate(updated)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/cache/invalidate")
async def invalidate_intel_cache(
    payload: IntelCacheInvalidateRequest | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    """Clears local external intelligence cache entries."""
    pid = payload.provider_id if payload else None
    removed = await IntelligenceService.invalidate_cache(db=db, analyst=current_user, provider_id=pid)
    await db.commit()
    return {"entries_removed": removed}

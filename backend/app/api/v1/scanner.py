"""FastAPI endpoints for Threat Scanner (Static URL Analysis, Message Intelligence, History)."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_optional_current_user, verify_csrf_protection
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.scanner.services.scan_service import ScanService
from app.schemas.scanner import (
    CombinedScanRequest,
    MessageScanRequest,
    ScanHistoryResponse,
    ScanResultResponse,
    UrlScanRequest,
)
from app.services.rate_limiter import auth_rate_limiter, get_client_ip

router = APIRouter(prefix="/scanner", tags=["Threat Scanner"])
scan_service = ScanService()


@router.post(
    "/analyze/url",
    response_model=ScanResultResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Perform static heuristic threat analysis on a target URL",
)
async def analyze_url(
    payload: UrlScanRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    _csrf: None = Depends(verify_csrf_protection),
) -> ScanResultResponse:
    """Evaluates untrusted URLs statically without making network, DNS, or execution requests."""
    client_ip = get_client_ip(request)
    await auth_rate_limiter.check_rate_limit(
        f"scanner:{client_ip}", max_requests=settings.SCANNER_RATE_LIMIT_PER_MINUTE
    )
    user_id = current_user.id if current_user else None
    scan = await scan_service.execute_url_scan(url=payload.url, user_id=user_id, db=db)
    return ScanResultResponse.model_validate(scan)


@router.post(
    "/analyze/message",
    response_model=ScanResultResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Perform message intelligence analysis on suspicious text or communication",
)
async def analyze_message(
    payload: MessageScanRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    _csrf: None = Depends(verify_csrf_protection),
) -> ScanResultResponse:
    """Evaluates suspicious SMS, email, or message text against deception and urgency patterns."""
    client_ip = get_client_ip(request)
    await auth_rate_limiter.check_rate_limit(
        f"scanner:{client_ip}", max_requests=settings.SCANNER_RATE_LIMIT_PER_MINUTE
    )
    user_id = current_user.id if current_user else None
    scan = await scan_service.execute_message_scan(
        message=payload.message,
        sender=payload.sender,
        user_id=user_id,
        db=db,
    )
    return ScanResultResponse.model_validate(scan)


@router.post(
    "/analyze/combined",
    response_model=ScanResultResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Perform multi-vector analysis on message context and target URL",
)
async def analyze_combined(
    payload: CombinedScanRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    _csrf: None = Depends(verify_csrf_protection),
) -> ScanResultResponse:
    """Simultaneously analyzes message body and target URL indicators for compound risk correlation."""
    client_ip = get_client_ip(request)
    await auth_rate_limiter.check_rate_limit(
        f"scanner:{client_ip}", max_requests=settings.SCANNER_RATE_LIMIT_PER_MINUTE
    )
    user_id = current_user.id if current_user else None
    scan = await scan_service.execute_combined_scan(
        message=payload.message,
        url=payload.url,
        sender=payload.sender,
        user_id=user_id,
        db=db,
    )
    return ScanResultResponse.model_validate(scan)


@router.get(
    "/history",
    response_model=ScanHistoryResponse,
    summary="Get paginated scan history for the authenticated user",
)
async def get_history(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=10, ge=1, le=50, description="Items per page"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScanHistoryResponse:
    """Returns paginated scan history belonging strictly to the authenticated user."""
    items, total = await scan_service.get_user_history(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        db=db,
    )
    return ScanHistoryResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/history/{scan_id}",
    response_model=ScanResultResponse,
    summary="Get detailed scan report by ID",
)
async def get_scan_detail(
    scan_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScanResultResponse:
    """Retrieves full findings, indicators, and scoring for a specific scan with ownership verification."""
    scan = await scan_service.get_scan_by_id(
        scan_id=scan_id,
        user_id=current_user.id,
        user_role=current_user.role,
        db=db,
    )
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan report not found or access denied.",
        )
    return ScanResultResponse.model_validate(scan)


@router.delete(
    "/history/{scan_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a scan record",
)
async def delete_scan(
    scan_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf_protection),
) -> dict[str, Any]:
    """Deletes an existing scan record and its associated findings and indicators."""
    success = await scan_service.delete_scan(
        scan_id=scan_id,
        user_id=current_user.id,
        user_role=current_user.role,
        db=db,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan record not found or deletion unauthorized.",
        )
    return {"message": "Scan report deleted successfully", "scan_id": str(scan_id)}

"""FastAPI endpoints for Citizen Incident Intake and Report History."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_optional_current_user, verify_csrf_protection
from app.core.config import settings
from app.db.session import get_db
from app.models.enums import IncidentCategory
from app.models.user import User
from app.schemas.incident import (
    IncidentReportCreateRequest,
    IncidentReportDetailResponse,
    IncidentReportListResponse,
)
from app.services.incident_service import IncidentService
from app.services.rate_limiter import auth_rate_limiter, get_client_ip

router = APIRouter(prefix="/reports", tags=["Incident Reporting"])
incident_service = IncidentService()


@router.get(
    "/categories",
    summary="Get standardized incident reporting categories and descriptions",
)
async def get_categories() -> list[dict[str, Any]]:
    """Returns all supported fraud categories with human-readable titles and descriptions."""
    descriptions: dict[str, str] = {
        IncidentCategory.PHISHING.value: "Deceptive websites or links attempting to harvest credentials or sensitive data.",
        IncidentCategory.SMS_FRAUD.value: "Fraudulent SMS text messages (Smishing) claiming delivery issues, KYC updates, or lottery wins.",
        IncidentCategory.PHONE_CALL_FRAUD.value: "Deceptive phone calls (Vishing) impersonating bank officials, service providers, or callers.",
        IncidentCategory.UPI_PAYMENT_FRAUD.value: "Fraudulent QR codes, collect requests, or unauthorized UPI transfers.",
        IncidentCategory.BANKING_FRAUD.value: "Unauthorized debit/credit alerts, netbanking compromises, or loan scams.",
        IncidentCategory.CARD_FRAUD.value: "Cloned debit/credit cards, fraudulent online card charges, or ATM skimming.",
        IncidentCategory.IDENTITY_IMPERSONATION.value: "Fake profiles or impersonators pretending to be you, your family, or colleagues.",
        IncidentCategory.ACCOUNT_TAKEOVER.value: "Unauthorized takeover or lock-out from your email, social media, or banking accounts.",
        IncidentCategory.SOCIAL_MEDIA_FRAUD.value: "Scams conducted via Instagram, Facebook, Telegram, WhatsApp, or other platforms.",
        IncidentCategory.JOB_SCAM.value: "Fake work-from-home offers, task scams, or demands for registration deposits.",
        IncidentCategory.INVESTMENT_SCAM.value: "Promises of unrealistic stock market, forex, or high-return deposit returns.",
        IncidentCategory.ONLINE_SHOPPING_FRAUD.value: "Fake e-commerce websites where goods are paid for but never delivered.",
        IncidentCategory.DELIVERY_SCAM.value: "Fake courier delivery or customs fees demanding micro-payments to release packages.",
        IncidentCategory.TECH_SUPPORT_SCAM.value: "Pop-ups or callers claiming your computer is infected, demanding remote access software.",
        IncidentCategory.DIGITAL_ARREST.value: "Coercive extortion callers claiming to be Police, CBI, or Customs threatening arrest via video call.",
        IncidentCategory.CRYPTO_FRAUD.value: "Cryptocurrency investment schemes, fake exchange portals, or wallet drains.",
        IncidentCategory.OTP_FRAUD.value: "Deceptive attempts to trick you into revealing one-time passwords.",
        IncidentCategory.MALICIOUS_APP.value: "Rogue Android APKs or malicious mobile apps that steal SMS or bank credentials.",
        IncidentCategory.DATA_EXPOSURE.value: "Personal credentials, identity documents, or data discovered leaked online.",
        IncidentCategory.OTHER.value: "Other forms of digital fraud or cybersecurity threat not listed above.",
    }

    return [
        {
            "id": cat.value,
            "title": cat.value.replace("_", " ").title(),
            "description": descriptions.get(cat.value, "Reported digital fraud or security incident."),
        }
        for cat in IncidentCategory
    ]


@router.post(
    "",
    response_model=IncidentReportDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new incident report",
)
async def submit_incident_report(
    payload: IncidentReportCreateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
    _csrf: None = Depends(verify_csrf_protection),
) -> IncidentReportDetailResponse:
    """Intakes structured incident reports, extracts indicators, assigns initial priority, and persists."""
    actor_key = str(current_user.id) if current_user else get_client_ip(request)
    await auth_rate_limiter.check_rate_limit(
        f"report_create:{actor_key}", max_requests=settings.UPLOAD_RATE_LIMIT_PER_MINUTE
    )
    report = await incident_service.create_report(
        payload=payload,
        reporter_user=current_user,
        db=db,
    )
    detail = IncidentReportDetailResponse.model_validate(report)
    detail.notes = []
    detail.duplicate_candidates = []
    return detail


@router.get(
    "/my",
    response_model=IncidentReportListResponse,
    summary="List incident reports submitted by the authenticated citizen",
)
async def list_my_reports(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=10, ge=1, le=50, description="Items per page"),
    status: str | None = Query(default=None, description="Filter by incident status"),
    category: str | None = Query(default=None, description="Filter by fraud category"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IncidentReportListResponse:
    """Returns paginated reports belonging strictly to the authenticated user."""
    items, total = await incident_service.get_citizen_reports(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        status_filter=status,
        category_filter=category,
        db=db,
    )
    return IncidentReportListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/my/{report_id}",
    response_model=IncidentReportDetailResponse,
    summary="Get citizen incident report details",
)
async def get_my_report_detail(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IncidentReportDetailResponse:
    """Retrieves full details for a report submitted by the citizen (private analyst notes omitted)."""
    detail = await incident_service.get_citizen_report_by_id(
        report_id=report_id,
        user_id=current_user.id,
        db=db,
    )
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident report not found or access denied.",
        )
    return detail


@router.delete(
    "/my/{report_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a report submitted by the citizen",
)
async def delete_my_report(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf_protection),
) -> dict[str, Any]:
    """Allows a citizen to delete their submitted incident report."""
    success = await incident_service.delete_citizen_report(
        report_id=report_id,
        user_id=current_user.id,
        db=db,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident report not found or unauthorized.",
        )
    return {"message": "Incident report deleted successfully", "id": str(report_id)}

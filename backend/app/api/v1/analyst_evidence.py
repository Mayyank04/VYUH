"""FastAPI endpoints for Cybersecurity Analyst Evidence Vault triage, verification, and custody management."""

import uuid

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_analyst, verify_csrf_protection
from app.db.session import get_db
from app.models.user import User
from app.schemas.evidence import (
    CustodyChainVerificationResponse,
    EvidenceDeletionExecuteRequest,
    EvidenceFlagRequest,
    EvidenceItemDetailResponse,
    EvidenceItemResponse,
    EvidenceListResponse,
    EvidenceMetadataUpdateRequest,
    EvidenceVerificationResultResponse,
)
from app.services.evidence_service import EvidenceService

router = APIRouter(prefix="/analyst/evidence", tags=["Analyst Evidence Vault"])


@router.get(
    "",
    response_model=EvidenceListResponse,
    summary="List all preserved evidence across incident reports",
)
async def list_evidence_inventory(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    status: str | None = Query(default=None, description="Filter by evidence status"),
    integrity_status: str | None = Query(default=None, description="Filter by cryptographic integrity"),
    category: str | None = Query(default=None, description="Filter by evidence category"),
    search: str | None = Query(default=None, description="Search reference code, filename, or SHA-256 hash"),
    db: AsyncSession = Depends(get_db),
    _current_analyst: User = Depends(require_analyst),
) -> EvidenceListResponse:
    """Returns paginated evidence vault items for analyst triage with forensic filter controls."""
    items, total = await EvidenceService.get_analyst_evidence_inventory(
        db=db,
        page=page,
        page_size=page_size,
        status_filter=status,
        integrity_status=integrity_status,
        category=category,
        search=search,
    )
    return EvidenceListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{evidence_id}",
    response_model=EvidenceItemDetailResponse,
    summary="Get full evidence item details with custody events",
)
async def get_evidence_detail(
    evidence_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
) -> EvidenceItemDetailResponse:
    """Retrieves complete forensic metadata and full chain-of-custody event log."""
    return await EvidenceService.get_evidence_detail(
        db=db,
        evidence_id=evidence_id,
        user=current_analyst,
    )


@router.post(
    "/{evidence_id}/verify",
    response_model=EvidenceVerificationResultResponse,
    summary="Trigger cryptographic integrity re-verification",
    dependencies=[Depends(verify_csrf_protection)],
)
async def verify_evidence_integrity(
    evidence_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
) -> EvidenceVerificationResultResponse:
    """Recomputes SHA-256 hash against encrypted disk payload and logs custody verification event."""
    return await EvidenceService.verify_evidence_integrity(
        db=db,
        evidence_id=evidence_id,
        actor=current_analyst,
    )


@router.get(
    "/{evidence_id}/custody",
    response_model=CustodyChainVerificationResponse,
    summary="Verify cryptographic chain-of-custody hash linkage",
)
async def verify_custody_chain(
    evidence_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _current_analyst: User = Depends(require_analyst),
) -> CustodyChainVerificationResponse:
    """Verifies that all custody log events maintain unbroken sequential SHA-256 hash linkage."""
    return await EvidenceService.verify_custody_chain(
        db=db,
        evidence_id=evidence_id,
    )


@router.patch(
    "/{evidence_id}/metadata",
    response_model=EvidenceItemResponse,
    summary="Update evidence metadata with audit rationale",
    dependencies=[Depends(verify_csrf_protection)],
)
async def update_evidence_metadata(
    evidence_id: uuid.UUID,
    payload: EvidenceMetadataUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
) -> EvidenceItemResponse:
    """Updates evidence category or description while enforcing mandatory rationale logging."""
    return await EvidenceService.update_metadata(
        db=db,
        evidence_id=evidence_id,
        user=current_analyst,
        category=payload.category,
        description=payload.description,
        source_description=payload.source_description,
        reason=payload.reason,
    )


@router.post(
    "/{evidence_id}/flag",
    response_model=EvidenceItemResponse,
    summary="Flag evidence artifact as suspicious or compromised",
    dependencies=[Depends(verify_csrf_protection)],
)
async def flag_evidence(
    evidence_id: uuid.UUID,
    payload: EvidenceFlagRequest,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
) -> EvidenceItemResponse:
    """Flags evidence artifact and records custody audit trail."""
    return await EvidenceService.flag_evidence(
        db=db,
        evidence_id=evidence_id,
        user=current_analyst,
        reason=payload.reason,
    )


@router.post(
    "/{evidence_id}/unflag",
    response_model=EvidenceItemResponse,
    summary="Clear flag on evidence artifact",
    dependencies=[Depends(verify_csrf_protection)],
)
async def unflag_evidence(
    evidence_id: uuid.UUID,
    payload: EvidenceFlagRequest,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
) -> EvidenceItemResponse:
    """Clears active flag on evidence artifact and restores available status."""
    return await EvidenceService.unflag_evidence(
        db=db,
        evidence_id=evidence_id,
        user=current_analyst,
        reason=payload.reason,
    )


@router.post(
    "/{evidence_id}/deletion",
    response_model=EvidenceItemResponse,
    summary="Execute permanent forensic deletion of evidence file",
    dependencies=[Depends(verify_csrf_protection)],
)
async def execute_evidence_deletion(
    evidence_id: uuid.UUID,
    payload: EvidenceDeletionExecuteRequest,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
) -> EvidenceItemResponse:
    """Permanently wipes encrypted payload from disk and preserves immutable deletion custody record."""
    return await EvidenceService.execute_deletion(
        db=db,
        evidence_id=evidence_id,
        user=current_analyst,
        reason=payload.reason,
    )


@router.get(
    "/{evidence_id}/preview",
    summary="Safely preview decrypted evidence content",
)
async def preview_evidence_content(
    evidence_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
):
    """Streams safe decrypted evidence for in-browser visual inspection with nosniff headers."""
    raw_bytes, mime_type, filename = await EvidenceService.preview_evidence(
        db=db,
        evidence_id=evidence_id,
        user=current_analyst,
    )
    return Response(
        content=raw_bytes,
        media_type=mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-cache, no-store, must-revalidate",
        },
    )


@router.get(
    "/{evidence_id}/download",
    summary="Download decrypted evidence file attachment",
)
async def download_evidence_content(
    evidence_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_analyst: User = Depends(require_analyst),
):
    """Delivers decrypted evidence as an attachment for controlled forensic download."""
    raw_bytes, mime_type, filename = await EvidenceService.download_evidence(
        db=db,
        evidence_id=evidence_id,
        user=current_analyst,
    )
    return Response(
        content=raw_bytes,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-cache, no-store, must-revalidate",
        },
    )

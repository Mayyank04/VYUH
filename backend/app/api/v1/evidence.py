"""Citizen-facing Evidence Vault API endpoints."""

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_csrf_protection
from app.core.config import settings
from app.db.session import get_db
from app.models.enums import EvidenceCategory
from app.models.user import User
from app.schemas.evidence import (
    EvidenceCustodyEventResponse,
    EvidenceDeletionRequestPayload,
    EvidenceItemDetailResponse,
    EvidenceItemResponse,
)
from app.services.evidence_service import EvidenceService
from app.services.evidence_validation import EvidenceValidationError, EvidenceValidator, ValidatedEvidenceFile
from app.services.rate_limiter import auth_rate_limiter

router = APIRouter(tags=["Evidence Vault"])


@router.post(
    "/reports/{report_id}/evidence",
    response_model=list[EvidenceItemResponse],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf_protection)],
)
async def upload_evidence_to_report(
    report_id: uuid.UUID,
    files: list[UploadFile] = File(..., description="1 to 5 evidence artifacts to preserve"),
    category: EvidenceCategory = Form(default=EvidenceCategory.OTHER),
    description: str | None = Form(default=None),
    source_description: str | None = Form(default=None),
    collection_method: str = Form(default="user_upload"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Uploads and securely preserves 1 to 5 evidence files associated with an incident report.

    Validates file signatures, enforces quotas, encrypts at rest using AES-256-GCM,
    and logs cryptographic chain-of-custody milestones.
    """
    await auth_rate_limiter.check_rate_limit(
        f"evidence_upload:{current_user.id}", max_requests=settings.UPLOAD_RATE_LIMIT_PER_MINUTE
    )
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one evidence file must be provided.",
        )

    if len(files) > settings.EVIDENCE_MAX_BATCH_FILES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {settings.EVIDENCE_MAX_BATCH_FILES} files can be uploaded in a single batch.",
        )

    validated_files: list[ValidatedEvidenceFile] = []
    for f in files:
        filename = f.filename or "unnamed_artifact"
        raw_bytes = await f.read()

        try:
            validated = EvidenceValidator.validate_file(
                raw_bytes=raw_bytes,
                filename=filename,
                declared_mime=f.content_type,
            )
            validated_files.append(validated)
        except EvidenceValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Validation failed for '{filename}': {str(e)}",
            ) from e

    items = await EvidenceService.create_evidence_batch(
        db=db,
        incident_id=report_id,
        user=current_user,
        validated_files=validated_files,
        category=category,
        description=description,
        source_description=source_description,
        collection_method=collection_method,
    )

    return items


@router.get(
    "/reports/{report_id}/evidence",
    response_model=list[EvidenceItemResponse],
)
async def list_report_evidence(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lists all active evidence artifacts associated with an incident report."""
    items = await EvidenceService.get_incident_evidence(
        db=db,
        incident_id=report_id,
        user=current_user,
    )
    return items


@router.get(
    "/evidence/{evidence_id}",
    response_model=EvidenceItemDetailResponse,
)
async def get_evidence_detail(
    evidence_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves full detail of an evidence record including chain-of-custody milestones."""
    item = await EvidenceService.get_evidence_detail(
        db=db,
        evidence_id=evidence_id,
        user=current_user,
    )

    # Determine preview capability
    ext = item.file_extension.lower()
    preview_supported = ext in [".png", ".jpg", ".jpeg", ".webp", ".pdf", ".txt", ".csv", ".eml"]

    events = [
        EvidenceCustodyEventResponse.model_validate(ev)
        for ev in item.custody_events
    ]

    resp = EvidenceItemDetailResponse(
        id=item.id,
        evidence_reference=item.evidence_reference,
        incident_id=item.incident_id,
        incident_reference=item.incident.report_reference if item.incident else None,
        uploader_id=item.uploader_id,
        uploader_role=item.uploader_role,
        original_filename=item.original_filename,
        file_extension=item.file_extension,
        detected_mime_type=item.detected_mime_type,
        file_size_bytes=item.file_size_bytes,
        sha256_hash=item.sha256_hash,
        is_encrypted=item.is_encrypted,
        encryption_algorithm=item.encryption_algorithm,
        evidence_category=EvidenceCategory(item.evidence_category),
        description=item.description,
        source_description=item.source_description,
        collection_method=item.collection_method,
        status=item.status,
        integrity_status=item.integrity_status,
        last_verified_at=item.last_verified_at,
        redaction_state=item.redaction_state,
        flagged=item.flagged,
        flag_reason=item.flag_reason,
        deletion_requested=item.deletion_requested,
        deletion_request_reason=item.deletion_request_reason,
        deletion_requested_at=item.deletion_requested_at,
        created_at=item.created_at,
        updated_at=item.updated_at,
        preview_supported=preview_supported,
        custody_events=events,
    )
    return resp


@router.get(
    "/evidence/{evidence_id}/preview",
)
async def preview_evidence_content(
    evidence_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delivers decrypted evidence bytes for in-browser inspection with strict security headers."""
    raw_bytes, mime_type, filename = await EvidenceService.preview_evidence(
        db=db,
        evidence_id=evidence_id,
        user=current_user,
    )

    # For text files, ensure safe UTF-8 delivery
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
    "/evidence/{evidence_id}/download",
)
async def download_evidence_content(
    evidence_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delivers decrypted evidence as an attachment for controlled forensic download."""
    raw_bytes, mime_type, filename = await EvidenceService.download_evidence(
        db=db,
        evidence_id=evidence_id,
        user=current_user,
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


@router.post(
    "/evidence/{evidence_id}/deletion-request",
    response_model=EvidenceItemResponse,
    dependencies=[Depends(verify_csrf_protection)],
)
async def request_evidence_deletion(
    evidence_id: uuid.UUID,
    payload: EvidenceDeletionRequestPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allows a citizen to formally request deletion of their submitted evidence artifact."""
    item = await EvidenceService.request_deletion(
        db=db,
        evidence_id=evidence_id,
        user=current_user,
        reason=payload.reason,
    )
    return item

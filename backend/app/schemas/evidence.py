"""Pydantic request and response schemas for Phase 5 Evidence Vault."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EvidenceCategory, EvidenceStatus, IntegrityStatus


class EvidenceUploadMetadata(BaseModel):
    """Metadata supplied alongside file upload."""

    category: EvidenceCategory = Field(default=EvidenceCategory.OTHER)
    description: str | None = Field(default=None, max_length=2000)
    source_description: str | None = Field(default=None, max_length=1000)
    collection_method: str = Field(default="user_upload", max_length=100)


class EvidenceMetadataUpdateRequest(BaseModel):
    """Payload for updating evidence metadata."""

    category: EvidenceCategory | None = None
    description: str | None = Field(default=None, max_length=2000)
    source_description: str | None = Field(default=None, max_length=1000)
    reason: str = Field(min_length=3, max_length=500, description="Audit justification for metadata modification")


class EvidenceFlagRequest(BaseModel):
    """Payload for flagging or unflagging an evidence item."""

    reason: str = Field(min_length=3, max_length=500, description="Justification for flagging or unflagging")


class EvidenceDeletionRequestPayload(BaseModel):
    """Citizen request to delete evidence."""

    reason: str = Field(min_length=5, max_length=1000, description="Reason for requesting evidence deletion")


class EvidenceDeletionExecuteRequest(BaseModel):
    """Analyst/Administrator deletion execution."""

    reason: str = Field(min_length=5, max_length=1000, description="Governed rationale for executing evidence deletion")


class EvidenceCustodyEventResponse(BaseModel):
    """Chain-of-custody milestone response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    evidence_id: uuid.UUID
    actor_id: uuid.UUID | None = None
    actor_role: str
    action: str
    event_time: datetime
    reason: str | None = None
    previous_event_hash: str
    event_hash: str
    sequence_number: int
    details: str | None = None


class EvidenceItemResponse(BaseModel):
    """Evidence item representation for citizen and analyst responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    evidence_reference: str
    incident_id: uuid.UUID
    uploader_id: uuid.UUID | None = None
    uploader_role: str
    original_filename: str
    file_extension: str
    detected_mime_type: str
    file_size_bytes: int
    sha256_hash: str
    is_encrypted: bool
    encryption_algorithm: str
    evidence_category: EvidenceCategory
    description: str | None = None
    source_description: str | None = None
    collection_method: str
    status: EvidenceStatus
    integrity_status: IntegrityStatus
    last_verified_at: datetime | None = None
    redaction_state: str
    flagged: bool
    flag_reason: str | None = None
    deletion_requested: bool
    deletion_request_reason: str | None = None
    deletion_requested_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class EvidenceItemDetailResponse(EvidenceItemResponse):
    """Detailed evidence item with custody history and preview capabilities."""

    incident_reference: str | None = None
    preview_supported: bool = False
    custody_events: list[EvidenceCustodyEventResponse] = []


class EvidenceVerificationResultResponse(BaseModel):
    """Cryptographic integrity verification result."""

    evidence_id: uuid.UUID
    evidence_reference: str
    integrity_status: IntegrityStatus
    ingestion_sha256: str
    calculated_sha256: str | None = None
    verification_time: datetime
    message: str
    is_verified: bool


class CustodyChainVerificationResponse(BaseModel):
    """Result of full chain-of-custody cryptographic link verification."""

    evidence_id: uuid.UUID
    evidence_reference: str
    is_chain_intact: bool
    total_events: int
    issues: list[str] = []
    verified_at: datetime


class EvidenceListResponse(BaseModel):
    """Paginated list of evidence records."""

    total: int
    page: int
    page_size: int
    items: list[EvidenceItemResponse]

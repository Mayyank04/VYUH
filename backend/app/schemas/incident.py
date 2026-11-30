"""Pydantic schemas for Phase 4 Incident Reporting, Triage, Notes, and Indicators."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import (
    IncidentCategory,
    IncidentChannel,
    IncidentPriority,
    IncidentStatus,
    IndicatorType,
    ReportNoteType,
)


class IncidentReportCreateRequest(BaseModel):
    """Payload for submitting a new structured incident report."""

    category: IncidentCategory = Field(description="Standardized fraud or attack category")
    category_other_description: str | None = Field(
        default=None, max_length=255, description="Specification if OTHER category chosen"
    )
    title: str = Field(min_length=3, max_length=200, description="Short descriptive incident title")
    description: str = Field(
        min_length=10, max_length=15000, description="Narrative description of what occurred"
    )
    incident_time: datetime | None = Field(default=None, description="When the incident took place")
    timezone: str = Field(default="UTC", max_length=64, description="Citizen's local timezone")
    ongoing: bool = Field(default=False, description="Whether threat or loss is actively continuing")

    # Ingress vector & suspect markers
    channel: IncidentChannel = Field(
        default=IncidentChannel.OTHER, description="Communication channel or app used"
    )
    affected_service: str | None = Field(
        default=None, max_length=100, description="Service, bank, or portal impersonated"
    )
    suspected_sender: str | None = Field(
        default=None, max_length=255, description="Sender header, caller ID, or username"
    )
    message_content: str | None = Field(
        default=None, max_length=15000, description="Raw text of suspicious SMS, email, or chat"
    )
    target_url: str | None = Field(
        default=None, max_length=4096, description="Suspicious URL or link received"
    )

    # Impact (strictly optional & minimization compliant)
    financial_loss_occurred: bool = Field(default=False)
    estimated_loss_amount: float | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", max_length=10)
    payment_method: str | None = Field(default=None, max_length=64)
    transaction_time: datetime | None = None
    funds_recovered: bool = Field(default=False)
    account_access_affected: bool = Field(default=False)
    personal_data_exposed: bool = Field(default=False)
    device_affected: str | None = Field(default=None, max_length=64)

    # Optional contact information
    contact_email: EmailStr | None = None
    contact_phone: str | None = Field(default=None, max_length=32)


class IncidentStatusUpdateRequest(BaseModel):
    """Payload for analyst-governed lifecycle status progression."""

    status: IncidentStatus
    reason: str = Field(min_length=3, max_length=500, description="Reason for lifecycle transition")


class IncidentPriorityUpdateRequest(BaseModel):
    """Payload for analyst override of incident priority tier."""

    priority: IncidentPriority
    reason: str = Field(min_length=3, max_length=500, description="Auditable justification for priority override")


class IncidentNoteCreateRequest(BaseModel):
    """Payload for internal analyst investigation notes."""

    note_type: ReportNoteType = Field(default=ReportNoteType.INTERNAL_TRIAGE)
    content: str = Field(min_length=2, max_length=10000, description="Investigation or triage note text")


class IncidentAssignRequest(BaseModel):
    """Payload for assigning an incident to an analyst."""

    analyst_id: uuid.UUID | None = Field(default=None, description="Analyst user UUID or null to unassign")
    reason: str | None = Field(default=None, max_length=255, description="Optional assignment rationale")


class IncidentIndicatorResponse(BaseModel):
    """Observable security indicator associated with an incident report."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    indicator_type: IndicatorType
    raw_value: str
    normalized_value: str
    defanged_value: str
    source_field: str
    context_snippet: str | None = None
    confidence: str
    created_at: datetime


class IncidentTimelineResponse(BaseModel):
    """Chronological lifecycle milestone in an incident report."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_type: str
    description: str
    event_time: datetime
    actor_name: str | None = None


class IncidentNoteResponse(BaseModel):
    """Private internal investigation note (visible only to analysts and administrators)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    note_type: ReportNoteType
    content: str
    author_id: uuid.UUID | None = None
    author_name: str | None = None
    created_at: datetime
    updated_at: datetime


class DuplicateCandidateResponse(BaseModel):
    """Privacy-safe candidate duplicate report descriptor for analyst review."""

    report_id: uuid.UUID
    report_reference: str
    shared_indicators_count: int
    matching_signals: list[str]
    confidence: str


class IncidentReportListItem(BaseModel):
    """Summary item for citizen and analyst report list views."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    report_reference: str
    category: IncidentCategory
    title: str
    status: IncidentStatus
    priority: IncidentPriority
    ongoing: bool
    financial_loss_occurred: bool
    estimated_loss_amount: float | None = None
    currency: str
    channel: IncidentChannel
    indicators_count: int
    submitted_at: datetime
    assigned_analyst_name: str | None = None


class IncidentReportDetailResponse(BaseModel):
    """Full detail view of an incident report."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    report_reference: str
    reporter_user_id: uuid.UUID | None = None
    category: IncidentCategory
    category_other_description: str | None = None
    title: str
    description: str
    incident_time: datetime | None = None
    timezone: str
    ongoing: bool

    channel: IncidentChannel
    affected_service: str | None = None
    suspected_sender: str | None = None
    message_content: str | None = None
    target_url: str | None = None

    financial_loss_occurred: bool
    estimated_loss_amount: float | None = None
    currency: str
    payment_method: str | None = None
    transaction_time: datetime | None = None
    funds_recovered: bool
    account_access_affected: bool
    personal_data_exposed: bool
    device_affected: str | None = None

    status: IncidentStatus
    priority: IncidentPriority
    priority_reason: str | None = None
    assigned_analyst_id: uuid.UUID | None = None
    assigned_analyst_name: str | None = None

    report_summary: str
    redaction_status: str
    submitted_at: datetime
    updated_at: datetime

    indicators: list[IncidentIndicatorResponse] = Field(default_factory=list)
    timeline: list[IncidentTimelineResponse] = Field(default_factory=list)
    notes: list[IncidentNoteResponse] = Field(default_factory=list)  # Omitted for citizens in service layer
    duplicate_candidates: list[DuplicateCandidateResponse] = Field(default_factory=list)


class IncidentReportListResponse(BaseModel):
    """Paginated collection of incident reports."""

    items: list[IncidentReportListItem]
    total: int
    page: int
    page_size: int

"""Pydantic v2 schemas for Phase 10 Response Desk & Remediation Coordination."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    GuidanceHandoffStatus,
    ManualActionVerificationStatus,
    ResponseCaseStatus,
    ResponsePriority,
)


class ResponseDashboardOverview(BaseModel):
    open_cases: int
    critical_priority_cases: int
    awaiting_approval_count: int
    in_progress_tasks: int
    blocked_tasks: int
    overdue_tasks: int
    pending_verification_actions: int
    resolved_or_closed_cases: int
    unassigned_cases: int


class PlaybookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    version: int
    title: str
    category: str
    description: str
    status: str
    steps: list[dict[str, Any]]
    published_at: datetime | None = None
    created_at: datetime


class PlaybookCreateRequest(BaseModel):
    slug: str = Field(..., min_length=3, max_length=64)
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(..., min_length=2, max_length=64)
    description: str = Field(default="", max_length=2000)
    steps: list[dict[str, Any]] = Field(..., min_length=1)


class LinkedIncidentItem(BaseModel):
    incident_id: uuid.UUID
    report_reference: str
    category: str
    title: str
    status: str
    link_rationale: str
    linked_at: datetime


class ResponseTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    task_reference: str
    case_id: uuid.UUID
    title: str
    description: str
    status: str
    priority: str
    assigned_to_id: uuid.UUID | None = None
    due_at: datetime | None = None
    is_mandatory: bool
    depends_on_task_id: uuid.UUID | None = None
    requires_approval: bool
    requires_evidence: bool
    completion_notes: str | None = None
    evidence_reference: str | None = None
    completed_at: datetime | None = None
    created_at: datetime


class ResponseApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    approval_reference: str
    case_id: uuid.UUID
    task_id: uuid.UUID | None = None
    action_summary: str
    requested_by_id: uuid.UUID
    approver_id: uuid.UUID | None = None
    status: str
    request_rationale: str
    decision_rationale: str | None = None
    expires_at: datetime | None = None
    requested_at: datetime
    decided_at: datetime | None = None


class ResponseActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    action_reference: str
    case_id: uuid.UUID
    task_id: uuid.UUID | None = None
    approval_id: uuid.UUID | None = None
    action_type: str
    description: str
    external_system: str
    execution_method: str
    executed_at: datetime
    external_reference_number: str | None = None
    outcome_notes: str
    verification_status: str
    verified_at: datetime | None = None
    verification_notes: str | None = None
    evidence_reference: str | None = None


class VictimGuidanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    incident_id: uuid.UUID | None = None
    category: str
    language: str
    template_version: str
    guidance_title: str
    guidance_steps: list[str]
    official_resources: list[dict[str, str]]
    custom_notes: str | None = None
    handoff_status: str
    handed_off_at: datetime | None = None
    created_at: datetime


class ResponseTimelineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    actor_id: uuid.UUID | None = None
    event_type: str
    description: str
    rationale: str | None = None
    metadata_json: dict[str, Any]
    created_at: datetime


class ResponseCaseSummary(BaseModel):
    id: uuid.UUID
    case_reference: str
    title: str
    status: str
    priority: str
    assigned_analyst_id: uuid.UUID | None = None
    incident_count: int
    task_count: int
    pending_approvals_count: int
    created_at: datetime
    updated_at: datetime


class ResponseCaseListResponse(BaseModel):
    items: list[ResponseCaseSummary]
    total: int
    page: int
    page_size: int


class ResponseCaseDetailResponse(BaseModel):
    id: uuid.UUID
    case_reference: str
    title: str
    summary: str
    status: str
    priority: str
    priority_rationale: str
    assigned_analyst_id: uuid.UUID | None = None
    organization_id: uuid.UUID | None = None
    playbook_id: uuid.UUID | None = None
    playbook_version_snapshot: dict[str, Any] | None = None
    completed_playbook_steps: list[str]
    objectives: list[str]
    outcome_summary: str | None = None
    closure_rationale: str | None = None
    closed_at: datetime | None = None
    reopen_history: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    linked_incidents: list[LinkedIncidentItem]
    tasks: list[ResponseTaskResponse]
    approvals: list[ResponseApprovalResponse]
    actions: list[ResponseActionResponse]
    guidance_records: list[VictimGuidanceResponse]
    timeline_events: list[ResponseTimelineResponse]
    intelligence_context: dict[str, Any] = Field(default_factory=dict)


class ResponseCaseCreateRequest(BaseModel):
    title: str = Field(..., min_length=4, max_length=255)
    summary: str = Field(..., min_length=10, max_length=4000)
    priority: ResponsePriority = ResponsePriority.MODERATE
    priority_rationale: str = Field(..., min_length=5, max_length=1000)
    incident_ids: list[uuid.UUID] = Field(..., min_length=1)
    playbook_id: uuid.UUID | None = None
    organization_id: uuid.UUID | None = None
    objectives: list[str] = Field(default_factory=list)


class CaseTransitionRequest(BaseModel):
    target_status: ResponseCaseStatus
    rationale: str = Field(..., min_length=10, max_length=2000)
    outcome_summary: str | None = None


class LinkIncidentRequest(BaseModel):
    incident_id: uuid.UUID
    rationale: str = Field(..., min_length=5, max_length=1000)


class UnlinkIncidentRequest(BaseModel):
    rationale: str = Field(..., min_length=10, max_length=1000)


class PlaybookStepToggleRequest(BaseModel):
    step_key: str = Field(..., min_length=1, max_length=64)
    completed: bool


class TaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(default="", max_length=2000)
    priority: ResponsePriority = ResponsePriority.MODERATE
    assigned_to_id: uuid.UUID | None = None
    due_at: datetime | None = None
    is_mandatory: bool = False
    depends_on_task_id: uuid.UUID | None = None
    requires_approval: bool = False
    requires_evidence: bool = False


class TaskDependencyRequest(BaseModel):
    depends_on_task_id: uuid.UUID


class TaskCompleteRequest(BaseModel):
    completion_notes: str = Field(..., min_length=5, max_length=2000)
    evidence_reference: str | None = None


class ApprovalRequestPayload(BaseModel):
    action_summary: str = Field(..., min_length=5, max_length=512)
    rationale: str = Field(..., min_length=10, max_length=2000)
    task_id: uuid.UUID | None = None
    expires_hours: int = Field(default=24, ge=1, le=168)


class ApprovalDecisionPayload(BaseModel):
    approve: bool
    rationale: str = Field(..., min_length=10, max_length=2000)


class ManualActionCreateRequest(BaseModel):
    action_type: str = Field(..., min_length=3, max_length=64)
    description: str = Field(..., min_length=5, max_length=2000)
    external_system: str = Field(..., min_length=2, max_length=128)
    outcome_notes: str = Field(default="", max_length=2000)
    task_id: uuid.UUID | None = None
    approval_id: uuid.UUID | None = None
    external_reference_number: str | None = None
    evidence_reference: str | None = None


class ActionVerifyRequest(BaseModel):
    verification_status: ManualActionVerificationStatus
    verification_notes: str = Field(default="", max_length=2000)
    evidence_reference: str | None = None


class VictimGuidancePrepareRequest(BaseModel):
    category: str = Field(..., min_length=2, max_length=64)
    language: str = Field(default="en", max_length=16)
    custom_notes: str | None = None
    incident_id: uuid.UUID | None = None


class GuidanceHandoffRequest(BaseModel):
    handoff_status: GuidanceHandoffStatus

"""Pydantic v2 schemas for Phase 7 Campaign Analysis, Candidate Explanations, and Analyst Review."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CampaignCandidateExplanationResponse(BaseModel):
    """Pydantic model for structured candidate explanations."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    campaign_id: uuid.UUID
    explanation_type: str
    signal_strength: str
    signal_specificity: str
    explanation_text: str
    supporting_entity_ids: list[str]
    supporting_incident_ids: list[str]
    supporting_relationship_ids: list[str]
    rule_identifier: str
    rule_version: str
    limitations: str | None = None
    created_at: datetime


class CampaignIncidentMembershipResponse(BaseModel):
    """Pydantic model for incident membership within a campaign."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    campaign_id: uuid.UUID
    incident_id: uuid.UUID
    incident_reference: str | None = None
    category: str | None = None
    title: str | None = None
    membership_status: str
    membership_type: str
    inclusion_reason: str
    supporting_entity_ids: list[str]
    supporting_relationship_ids: list[str]
    added_at: datetime
    removed_at: datetime | None = None
    analyst_rationale: str | None = None


class CampaignEntityMembershipResponse(BaseModel):
    """Pydantic model for entity membership within a campaign."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    campaign_id: uuid.UUID
    entity_id: uuid.UUID
    entity_reference: str | None = None
    entity_type: str | None = None
    canonical_value: str | None = None
    safe_display_value: str | None = None
    entity_role: str
    is_primary_pivot: bool
    is_generic_infrastructure: bool
    membership_type: str
    inclusion_reason: str
    supporting_incident_ids: list[str]
    added_at: datetime


class CampaignSummaryResponse(BaseModel):
    """Pydantic model for campaign summary cards and table rows."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    campaign_reference: str
    name: str
    description: str
    status: str
    detection_source: str
    detection_algorithm_version: str
    primary_signal_type: str
    confidence_level: str
    incident_count: int
    entity_count: int
    relationship_count: int
    first_observed_at: datetime
    last_observed_at: datetime
    reviewed_at: datetime | None = None
    analyst_rationale: str | None = None
    rejection_reason: str | None = None
    is_monitored: bool
    is_archived: bool
    created_at: datetime
    updated_at: datetime


class CampaignDetailResponse(CampaignSummaryResponse):
    """Comprehensive campaign dossier with all memberships and explanations."""

    incident_memberships: list[CampaignIncidentMembershipResponse] = Field(default_factory=list)
    entity_memberships: list[CampaignEntityMembershipResponse] = Field(default_factory=list)
    explanations: list[CampaignCandidateExplanationResponse] = Field(default_factory=list)


class CampaignListResponse(BaseModel):
    """Paginated campaign candidate list response."""

    items: list[CampaignSummaryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class CampaignDetectionRunResponse(BaseModel):
    """Pydantic model for campaign detection job logs."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    run_reference: str
    algorithm_version: str
    run_mode: str
    status: str
    configuration: dict[str, Any]
    started_at: datetime
    completed_at: datetime | None = None
    duration_seconds: float | None = None
    incidents_evaluated: int
    entities_evaluated: int
    candidates_generated: int
    candidates_updated: int
    groups_rejected_by_rules: int
    error_summary: str | None = None
    created_at: datetime


class CampaignStatsResponse(BaseModel):
    """Real-time operational telemetry for Campaign Intelligence."""

    total_campaigns: int
    active_candidates: int
    confirmed_campaigns: int
    under_review: int
    rejected_candidates: int
    monitored_campaigns: int
    total_graphed_incidents: int
    latest_detection_run: dict[str, Any] | None = None


# Request Payloads
class CampaignReviewRequest(BaseModel):
    """Request payload for reviewing or transitioning a campaign's lifecycle state."""

    new_status: str
    rationale: str = Field(..., min_length=4, max_length=2000)


class CampaignMembershipRequest(BaseModel):
    """Request payload for manually linking an incident to a campaign."""

    incident_id: uuid.UUID
    rationale: str = Field(..., min_length=4, max_length=1000)


class CampaignSplitRequest(BaseModel):
    """Request payload for splitting incidents into a new cluster."""

    source_campaign_id: uuid.UUID
    target_incident_ids: list[uuid.UUID] = Field(..., min_length=1)
    new_name: str = Field(..., min_length=3, max_length=255)
    rationale: str = Field(..., min_length=4, max_length=2000)


class CampaignMergeRequest(BaseModel):
    """Request payload for merging two campaign clusters."""

    source_campaign_id: uuid.UUID
    target_campaign_id: uuid.UUID
    rationale: str = Field(..., min_length=4, max_length=2000)


class CampaignDetectRequest(BaseModel):
    """Request payload for manually triggering campaign detection."""

    time_window_days: int = Field(default=90, ge=1, le=365)
    run_mode: str = Field(default="full_reconcile")

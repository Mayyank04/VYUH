"""Pydantic v2 schemas for Phase 8 Risk Engine & Composite Scoring API."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import RiskLevel


class RiskSignalItem(BaseModel):
    """Structured explanation of a single contributing or mitigating risk signal."""

    signal_name: str
    source_module: str
    source_reference: str
    signal_value: str
    contribution: float
    direction: str
    evidence_status: str
    confidence: float
    explanation: str
    timestamp: str | None = None


class RiskOverrideInfo(BaseModel):
    """Distinct representation of analyst override state without mutating engine output."""

    is_overridden: bool
    is_disputed: bool
    override_risk_band: str | None = None
    override_reason: str | None = None
    override_by_id: uuid.UUID | None = None
    override_at: datetime | None = None


class RiskAssessmentResponse(BaseModel):
    """Complete risk assessment dossier for an Incident, Entity, or Campaign."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    assessment_reference: str
    subject_type: str
    subject_id: uuid.UUID
    subject_reference: str
    engine_version: str
    input_fingerprint: str

    threat_severity_score: int
    exposure_score: int
    impact_score: int
    corroboration_score: int

    composite_score: int
    risk_band: str
    effective_risk_band: str

    confidence_score: float
    confidence_level: str
    urgency_score: int
    urgency_level: str

    summary: str
    limitations_text: str
    contributing_signals: list[RiskSignalItem]
    mitigating_signals: list[RiskSignalItem]
    missing_information: list[str]
    calculation_trace: dict[str, Any]

    is_stale: bool
    stale_reason: str | None = None

    override_state: RiskOverrideInfo
    assessed_at: datetime
    updated_at: datetime


class RiskAssessmentListItem(BaseModel):
    """Compact risk assessment item for analyst overview queues."""

    id: uuid.UUID
    assessment_reference: str
    subject_type: str
    subject_id: uuid.UUID
    subject_reference: str
    composite_score: int
    risk_band: str
    effective_risk_band: str
    urgency_level: str
    urgency_score: int
    confidence_level: str
    confidence_score: float
    is_stale: bool
    is_overridden: bool
    is_disputed: bool
    assessed_at: datetime


class RiskAssessmentListResponse(BaseModel):
    """Paginated list of risk assessments."""

    items: list[RiskAssessmentListItem]
    total: int
    page: int
    page_size: int


class RiskHistoryItem(BaseModel):
    """Single historical risk assessment snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    assessment_id: uuid.UUID
    engine_version: str
    composite_score: int
    risk_band: str
    urgency_level: str
    confidence_score: float
    previous_score: int | None
    score_delta: int
    trigger_reason: str
    change_explanation: str
    snapshot_metadata: dict[str, Any]
    created_at: datetime


class RiskOverrideEntry(BaseModel):
    """Immutable analyst override/restoration/dispute ledger item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    assessment_id: uuid.UUID
    analyst_id: uuid.UUID | None
    action: str
    original_score: int
    original_band: str
    override_band: str | None
    rationale: str
    created_at: datetime


class RiskOverrideRequest(BaseModel):
    """Request payload to override an engine-generated risk band."""

    override_risk_band: RiskLevel
    rationale: str = Field(..., min_length=10, max_length=2000)


class RiskRestoreOrDisputeRequest(BaseModel):
    """Request payload to restore engine assessment or dispute it."""

    rationale: str = Field(..., min_length=5, max_length=2000)


class RiskReassessRequest(BaseModel):
    """Optional request payload for manual reassessment."""

    force: bool = False
    reason: str = Field(default="manual_analyst_reassessment", max_length=100)


class RiskReconcileResponse(BaseModel):
    """Summary of idempotent risk reconciliation."""

    incidents_evaluated: int
    entities_evaluated: int
    campaigns_evaluated: int


class RiskTelemetryResponse(BaseModel):
    """Authentic operational risk telemetry."""

    engine_version: str
    total_incidents: int
    assessed_incidents: int
    coverage_percentage: float
    band_distribution: dict[str, int]
    critical_and_high_count: int
    high_urgency_count: int
    overridden_count: int
    disputed_count: int
    stale_count: int
    recent_score_changes_count: int


class RiskMethodologyResponse(BaseModel):
    """Transparent methodology disclosure for analysts."""

    engine_version: str
    weights: dict[str, float]
    risk_bands: list[dict[str, Any]]
    safeguards: list[str]
    limitations: str

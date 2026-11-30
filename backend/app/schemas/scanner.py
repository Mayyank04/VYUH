"""Pydantic schemas for Threat Scanner requests, responses, and history."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ConfidenceLevel, IndicatorType, RiskLevel, ScanType, ScanVerdict


class UrlScanRequest(BaseModel):
    """Payload for static URL threat analysis."""

    url: str = Field(
        min_length=3,
        max_length=4096,
        description="Target URL to analyze statically without network requests",
    )


class MessageScanRequest(BaseModel):
    """Payload for suspicious message / communication analysis."""

    message: str = Field(
        min_length=5,
        max_length=10000,
        description="SMS, WhatsApp, email, or direct message text to analyze",
    )
    sender: str | None = Field(
        default=None,
        max_length=255,
        description="Optional sender address, phone number, or header for context",
    )


class CombinedScanRequest(BaseModel):
    """Payload for multi-vector threat analysis combining message body and specific target URL."""

    message: str = Field(
        min_length=5,
        max_length=10000,
        description="Message body text providing context",
    )
    url: str | None = Field(
        default=None,
        max_length=4096,
        description="Optional explicit URL accompanying the message",
    )
    sender: str | None = Field(
        default=None,
        max_length=255,
        description="Optional sender address or caller ID",
    )


class FindingResponse(BaseModel):
    """Heuristic rule match or anomaly finding."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID | None = None
    rule_id: str
    category: str
    severity: RiskLevel
    title: str
    description: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    score_contribution: int


class IndicatorResponse(BaseModel):
    """Extracted observable security indicator (defanged for safe rendering)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID | None = None
    indicator_type: IndicatorType
    raw_value: str
    normalized_value: str
    defanged_value: str
    context: dict[str, Any] = Field(default_factory=dict)


class RecommendationItem(BaseModel):
    """Contextual, actionable defense guidance."""

    title: str
    description: str
    urgency: str = "advisory"
    action_type: str = "general"


class ScanResultResponse(BaseModel):
    """Complete explainable threat scan evaluation report."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scan_type: ScanType
    raw_input: str
    input_hash: str
    risk_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    verdict: ScanVerdict
    confidence: ConfidenceLevel
    summary: str
    recommendations: list[dict[str, Any]]
    scan_metadata: dict[str, Any]
    findings: list[FindingResponse]
    indicators: list[IndicatorResponse]
    created_at: datetime


class ScanHistoryItem(BaseModel):
    """Summary item for scan history listings."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scan_type: ScanType
    input_preview: str
    risk_score: int
    risk_level: RiskLevel
    verdict: ScanVerdict
    confidence: ConfidenceLevel
    findings_count: int
    indicators_count: int
    created_at: datetime


class ScanHistoryResponse(BaseModel):
    """Paginated collection of user scan history."""

    items: list[ScanHistoryItem]
    total: int
    page: int
    page_size: int

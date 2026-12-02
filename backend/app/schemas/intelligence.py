"""Pydantic v2 schemas for Phase 9 External Threat Intelligence API."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import IntelIndicatorType, IntelReviewAction


class ProviderStatusResponse(BaseModel):
    """Operational status and terms disclosure for an external provider (zero secrets)."""

    provider_id: str
    provider_name: str
    api_version: str
    official_docs_url: str
    supported_indicator_types: list[str]
    requires_api_key: bool
    is_configured: bool
    globally_enabled: bool
    is_enabled: bool
    status: str
    free_tier_summary: str
    rate_limit_summary: str
    cache_ttl_seconds: int
    privacy_disclosure: str
    attribution_notice: str
    limitations_notice: str
    last_status: str
    last_error: str | None = None
    last_success_at: datetime | None = None


class ProviderToggleRequest(BaseModel):
    is_enabled: bool


class PrivacyPreviewRequest(BaseModel):
    indicator_type: IntelIndicatorType
    raw_value: str = Field(..., min_length=1, max_length=2048)


class PrivacyPreviewResponse(BaseModel):
    is_allowed: bool
    indicator_type: str
    original_defanged: str
    sanitized_indicator: str
    sanitized_defanged: str
    was_transformed: bool
    rejection_reason: str | None = None
    warnings: list[str] = Field(default_factory=list)
    transformation_notes: list[str] = Field(default_factory=list)


class IntelLookupRequest(BaseModel):
    indicator_type: IntelIndicatorType
    raw_value: str = Field(..., min_length=1, max_length=2048)
    provider_ids: list[str] = Field(..., min_length=1, max_length=5)
    consent_confirmed: bool
    confirmed_sanitized_indicator: str | None = None
    incident_id: uuid.UUID | None = None
    entity_id: uuid.UUID | None = None
    campaign_id: uuid.UUID | None = None
    bypass_cache: bool = False


class IntelResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider_id: str
    provider_name: str
    provider_version: str
    verdict: str
    provider_verdict_raw: str
    confidence: float
    threat_categories: list[str]
    tags: list[str]
    source_reference: str | None = None
    source_url: str | None = None
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    report_count: int | None = None
    cache_hit: bool
    data_freshness: str
    expires_at: datetime | None = None
    result_status: str
    error_message: str | None = None
    attribution: str
    limitations: str
    raw_summary: dict[str, Any]


class IntelLookupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    lookup_reference: str
    indicator_type: str
    defanged_indicator: str
    was_sanitized: bool
    sanitization_notes: list[str]
    privacy_mode: str
    consent_confirmed: bool
    consent_timestamp: datetime
    incident_id: uuid.UUID | None = None
    entity_id: uuid.UUID | None = None
    campaign_id: uuid.UUID | None = None
    summary_verdict: str
    has_disagreement: bool
    disagreement_explanation: str | None = None
    review_action: str | None = None
    review_rationale: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime
    results: list[IntelResultResponse]


class IntelLookupListResponse(BaseModel):
    items: list[IntelLookupResponse]
    total: int
    page: int
    page_size: int


class IntelReviewRequest(BaseModel):
    action: IntelReviewAction
    rationale: str = Field(default="", max_length=2000)


class IntelCacheInvalidateRequest(BaseModel):
    provider_id: str | None = None


class IntelTelemetryResponse(BaseModel):
    globally_enabled: bool
    providers_total: int
    providers_configured: int
    providers_enabled: int
    total_lookups: int
    cache_hit_rate: float
    verdict_distribution: dict[str, int]

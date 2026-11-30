"""Pydantic schemas for Phase 6 ThreatGraph API requests, responses, and graph traversal."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    EntityStatus,
    EntityType,
    EntityVerificationStatus,
    GraphRelationshipType,
    ObservationSourceType,
    RelationshipOrigin,
    RelationshipReviewState,
)


class EntityObservationResponse(BaseModel):
    """Schema for individual observable provenance record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    entity_id: uuid.UUID
    source_type: ObservationSourceType | str
    source_record_id: str
    report_id: uuid.UUID | None = None
    scan_id: uuid.UUID | None = None
    evidence_id: uuid.UUID | None = None
    source_field: str
    extracted_context: str | None = None
    extraction_method: str
    extraction_confidence: str
    confidence_explanation: str | None = None
    observation_time: datetime
    analyst_review_status: str
    created_at: datetime


class GraphEntityResponse(BaseModel):
    """Schema for a canonical threat entity dossier."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    entity_reference: str
    entity_type: EntityType | str
    canonical_value: str
    safe_display_value: str
    normalized_key: str
    first_seen: datetime
    last_seen: datetime
    observation_count: int
    report_count: int
    scanner_count: int
    evidence_count: int
    status: EntityStatus | str
    verification_status: EntityVerificationStatus | str
    risk_score: int
    merged_into_id: uuid.UUID | None = None
    analyst_notes: str | None = None
    created_at: datetime
    updated_at: datetime


class GraphEntityDetailResponse(GraphEntityResponse):
    """Extended schema including recent observations and relationship counts."""

    observations: list[EntityObservationResponse] = Field(default_factory=list)
    connected_incident_references: list[str] = Field(default_factory=list)
    degree: int = 0


class GraphRelationshipResponse(BaseModel):
    """Schema for a directed edge between two entities."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    relationship_reference: str
    source_entity_id: uuid.UUID
    target_entity_id: uuid.UUID
    source_label: str | None = None
    target_label: str | None = None
    relationship_type: GraphRelationshipType | str
    directionality: str
    confidence: str
    confidence_explanation: str
    relationship_origin: RelationshipOrigin | str
    source_observation_ids: list[str] = Field(default_factory=list)
    related_report_ids: list[str] = Field(default_factory=list)
    related_evidence_ids: list[str] = Field(default_factory=list)
    first_observed: datetime
    last_observed: datetime
    created_by_id: uuid.UUID | None = None
    analyst_reviewed_state: RelationshipReviewState | str
    analyst_rationale: str | None = None
    is_dismissed: bool
    created_at: datetime
    updated_at: datetime



class GraphNode(BaseModel):
    """Canvas-ready node representation for visualization."""

    id: str
    entity_reference: str
    entity_type: str
    label: str
    safe_label: str
    degree: int
    report_count: int
    risk_score: int
    status: str
    verification_status: str
    first_seen: datetime
    last_seen: datetime


class GraphEdge(BaseModel):
    """Canvas-ready edge representation for visualization."""

    id: str
    relationship_reference: str
    source: str
    target: str
    relationship_type: str
    label: str
    confidence: str
    confidence_explanation: str
    is_dismissed: bool
    analyst_reviewed_state: str
    report_count: int


class ThreatGraphCanvasResponse(BaseModel):
    """Composite payload for interactive ThreatGraph rendering."""

    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EntityVerifyRequest(BaseModel):
    """Request to update entity verification status."""

    verification_status: EntityVerificationStatus = Field(
        ..., description="Desired verification status"
    )
    analyst_notes: str | None = Field(None, max_length=1000)


class EntityMergeRequest(BaseModel):
    """Transactional request to merge duplicate entities."""

    source_entity_id: uuid.UUID = Field(..., description="Entity to be merged and deactivated")
    target_entity_id: uuid.UUID = Field(..., description="Surviving canonical entity")
    rationale: str = Field(..., min_length=10, max_length=1000, description="Analyst investigative rationale")


class CreateRelationshipRequest(BaseModel):
    """Analyst request to assert an investigative link."""

    source_entity_id: uuid.UUID
    target_entity_id: uuid.UUID
    relationship_type: GraphRelationshipType
    rationale: str = Field(..., min_length=5, max_length=1000)
    confidence: str = Field("medium", pattern="^(low|medium|high)$")


class ReviewRelationshipRequest(BaseModel):
    """Request to confirm or dismiss a relationship."""

    decision: str = Field(..., pattern="^(confirmed|dismissed)$")
    rationale: str | None = Field(None, max_length=1000)


class PathSearchResponse(BaseModel):
    """Shortest path between two entities with narrative explanation."""

    source_reference: str
    target_reference: str
    path_length: int
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    explanation: str


class CommonNeighborsResponse(BaseModel):
    """Common observables between two entities."""

    entity_a_reference: str
    entity_b_reference: str
    common_count: int
    common_nodes: list[GraphNode]
    explanation: str


class ThreatGraphStats(BaseModel):
    """Platform-wide intelligence graph statistics."""

    total_entities: int
    total_relationships: int
    total_observations: int
    active_incidents_graphed: int
    entity_type_breakdown: dict[str, int]
    relationship_type_breakdown: dict[str, int]
    top_shared_entities: list[dict[str, Any]]

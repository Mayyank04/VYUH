/**
 * TypeScript definitions for Phase 6 ThreatGraph Canvas and Intelligence Workstation.
 */

export type EntityType =
  | "incident"
  | "url"
  | "domain"
  | "ipv4"
  | "ipv6"
  | "email"
  | "phone"
  | "social_handle"
  | "messaging_account"
  | "organization_brand"
  | "upi_id"
  | "crypto_address";

export type EntityStatus = "active" | "merged" | "dismissed" | "flagged";

export type EntityVerificationStatus =
  | "unverified"
  | "analyst_verified"
  | "automated_extraction"
  | "false_positive";

export type GraphRelationshipType =
  | "observed_in_report"
  | "observed_in_scan"
  | "supported_by_evidence"
  | "uses_domain"
  | "uses_ip"
  | "contacts_phone"
  | "uses_email"
  | "impersonates_brand"
  | "shares_identifier"
  | "co_occurs_in_report"
  | "analyst_linked"
  | "analyst_dismissed";

export interface GraphNode {
  id: string;
  entity_reference: string;
  entity_type: EntityType | string;
  label: string;
  safe_label: string;
  degree: number;
  report_count: number;
  risk_score: number;
  status: EntityStatus | string;
  verification_status: EntityVerificationStatus | string;
  first_seen: string;
  last_seen: string;
  // Canvas coordinate projections
  x?: number;
  y?: number;
  vx?: number;
  vy?: number;
}

export interface GraphEdge {
  id: string;
  relationship_reference: string;
  source: string;
  target: string;
  relationship_type: GraphRelationshipType | string;
  label: string;
  confidence: "low" | "medium" | "high";
  confidence_explanation: string;
  is_dismissed: boolean;
  analyst_reviewed_state: "unreviewed" | "confirmed" | "dismissed";
  report_count: number;
}

export interface ThreatGraphCanvasResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
  metadata: {
    total_nodes: number;
    total_edges: number;
    center_id?: string | null;
    depth: number;
    truncated?: boolean;
  };
}

export interface EntityObservationResponse {
  id: string;
  entity_id: string;
  source_type: string;
  source_record_id: string;
  report_id?: string | null;
  scan_id?: string | null;
  evidence_id?: string | null;
  source_field: string;
  extracted_context?: string | null;
  extraction_method: string;
  extraction_confidence: string;
  confidence_explanation?: string | null;
  observation_time: string;
  analyst_review_status: string;
  created_at: string;
}

export interface GraphEntityResponse {
  id: string;
  entity_reference: string;
  entity_type: EntityType | string;
  canonical_value: string;
  safe_display_value: string;
  normalized_key: string;
  first_seen: string;
  last_seen: string;
  observation_count: number;
  report_count: number;
  scanner_count: number;
  evidence_count: number;
  status: EntityStatus | string;
  verification_status: EntityVerificationStatus | string;
  risk_score: number;
  merged_into_id?: string | null;
  analyst_notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface GraphEntityDetailResponse extends GraphEntityResponse {
  observations: EntityObservationResponse[];
  connected_incident_references: string[];
  degree: number;
}

export interface GraphRelationshipResponse {
  id: string;
  relationship_reference: string;
  source_entity_id: string;
  target_entity_id: string;
  source_label?: string;
  target_label?: string;
  relationship_type: GraphRelationshipType | string;
  directionality: string;
  confidence: string;
  confidence_explanation: string;
  relationship_origin: string;
  source_observation_ids: string[];
  related_report_ids: string[];
  related_evidence_ids: string[];
  first_observed: string;
  last_observed: string;
  created_by_id?: string | null;
  analyst_reviewed_state: string;
  analyst_rationale?: string | null;
  is_dismissed: boolean;
  created_at: string;
  updated_at: string;
}

export interface ThreatGraphStats {
  total_entities: number;
  total_relationships: number;
  total_observations: number;
  active_incidents_graphed: number;
  entity_type_breakdown: Record<string, number>;
  relationship_type_breakdown: Record<string, number>;
  top_shared_entities: Array<{
    reference: string;
    type: string;
    safe_label: string;
    report_count: number;
    observation_count: number;
  }>;
}

export interface PathSearchResponse {
  source_reference: string;
  target_reference: string;
  path_length: number;
  nodes: GraphNode[];
  edges: GraphEdge[];
  explanation: string;
}

export interface CommonNeighborsResponse {
  entity_a_reference: string;
  entity_b_reference: string;
  common_count: number;
  common_nodes: GraphNode[];
  explanation: string;
}

/**
 * TypeScript definitions for Phase 7 Campaign Candidates & Clustered Threat Analysis.
 */

export type CampaignStatus =
  | "candidate"
  | "under_review"
  | "confirmed"
  | "rejected"
  | "monitoring"
  | "inactive"
  | "archived";

export interface CampaignCandidateExplanation {
  id: string;
  campaign_id: string;
  explanation_type: string;
  signal_strength: "high" | "medium" | "low";
  signal_specificity: "high" | "moderate" | "low" | "generic_infrastructure";
  explanation_text: string;
  supporting_entity_ids: string[];
  supporting_incident_ids: string[];
  supporting_relationship_ids: string[];
  rule_identifier: string;
  rule_version: string;
  limitations?: string | null;
  created_at: string;
}

export interface CampaignIncidentMembership {
  id: string;
  campaign_id: string;
  incident_id: string;
  incident_reference?: string | null;
  category?: string | null;
  title?: string | null;
  membership_status: "active" | "removed";
  membership_type: "automated_detection" | "manual_analyst";
  inclusion_reason: string;
  supporting_entity_ids: string[];
  supporting_relationship_ids: string[];
  added_at: string;
  removed_at?: string | null;
  analyst_rationale?: string | null;
}

export interface CampaignEntityMembership {
  id: string;
  campaign_id: string;
  entity_id: string;
  entity_reference?: string | null;
  entity_type?: string | null;
  canonical_value?: string | null;
  safe_display_value?: string | null;
  entity_role: string;
  is_primary_pivot: boolean;
  is_generic_infrastructure: boolean;
  membership_type: string;
  inclusion_reason: string;
  supporting_incident_ids: string[];
  added_at: string;
}

export interface CampaignSummary {
  id: string;
  campaign_reference: string;
  name: string;
  description: string;
  status: CampaignStatus;
  detection_source: string;
  detection_algorithm_version: string;
  primary_signal_type: string;
  confidence_level: "low" | "medium" | "high";
  incident_count: number;
  entity_count: number;
  relationship_count: number;
  first_observed_at: string;
  last_observed_at: string;
  reviewed_at?: string | null;
  analyst_rationale?: string | null;
  rejection_reason?: string | null;
  is_monitored: boolean;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
}

export interface CampaignDetail extends CampaignSummary {
  incident_memberships: CampaignIncidentMembership[];
  entity_memberships: CampaignEntityMembership[];
  explanations: CampaignCandidateExplanation[];
}

export interface CampaignListResponse {
  items: CampaignSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface CampaignDetectionRun {
  id: string;
  run_reference: string;
  algorithm_version: string;
  run_mode: string;
  status: "pending" | "running" | "completed" | "failed";
  configuration: Record<string, any>;
  started_at: string;
  completed_at?: string | null;
  duration_seconds?: number | null;
  incidents_evaluated: number;
  entities_evaluated: number;
  candidates_generated: number;
  candidates_updated: number;
  groups_rejected_by_rules: number;
  error_summary?: string | null;
  created_at: string;
}

export interface CampaignStats {
  total_campaigns: number;
  active_candidates: number;
  confirmed_campaigns: number;
  under_review: number;
  rejected_candidates: number;
  monitored_campaigns: number;
  total_graphed_incidents: number;
  latest_detection_run?: {
    run_reference?: string | null;
    status: string;
    completed_at?: string | null;
    duration_seconds?: number | null;
    candidates_generated: number;
    groups_rejected_by_rules: number;
  } | null;
}

export interface CampaignGraphResponse {
  campaign: {
    id: string;
    reference: string;
    name: string;
    status: string;
  };
  nodes: Array<{
    id: string;
    entity_reference: string;
    entity_type: string;
    label: string;
    safe_label: string;
    degree: number;
    report_count: number;
    risk_score: number;
    status: string;
    verification_status: string;
    is_primary_pivot?: boolean;
    x?: number;
    y?: number;
  }>;
  edges: Array<{
    id: string;
    relationship_reference: string;
    source: string;
    target: string;
    relationship_type: string;
    label: string;
    confidence: string;
    confidence_explanation: string;
    is_dismissed: boolean;
    analyst_reviewed_state: string;
    report_count: number;
  }>;
}

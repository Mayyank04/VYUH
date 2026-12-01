export type RiskBand = "informational" | "low" | "moderate" | "high" | "critical";
export type RiskSubjectType = "incident" | "entity" | "campaign";
export type RiskUrgencyLevel = "low" | "moderate" | "high" | "critical";

export interface RiskSignalItem {
  signal_name: string;
  source_module: string;
  source_reference: string;
  signal_value: string;
  contribution: number;
  direction: string;
  evidence_status: string;
  confidence: number;
  explanation: string;
  timestamp?: string | null;
}

export interface RiskOverrideInfo {
  is_overridden: boolean;
  is_disputed: boolean;
  override_risk_band: RiskBand | null;
  override_reason: string | null;
  override_by_id: string | null;
  override_at: string | null;
}

export interface RiskAssessmentResponse {
  id: string;
  assessment_reference: string;
  subject_type: RiskSubjectType;
  subject_id: string;
  subject_reference: string;
  engine_version: string;
  input_fingerprint: string;
  threat_severity_score: number;
  exposure_score: number;
  impact_score: number;
  corroboration_score: number;
  composite_score: number;
  risk_band: RiskBand;
  effective_risk_band: RiskBand;
  confidence_score: number;
  confidence_level: string;
  urgency_score: number;
  urgency_level: RiskUrgencyLevel;
  summary: string;
  limitations_text: string;
  contributing_signals: RiskSignalItem[];
  mitigating_signals: RiskSignalItem[];
  missing_information: string[];
  calculation_trace: Record<string, unknown>;
  is_stale: boolean;
  stale_reason: string | null;
  override_state: RiskOverrideInfo;
  assessed_at: string;
  updated_at: string;
}

export interface RiskAssessmentListItem {
  id: string;
  assessment_reference: string;
  subject_type: RiskSubjectType;
  subject_id: string;
  subject_reference: string;
  composite_score: number;
  risk_band: RiskBand;
  effective_risk_band: RiskBand;
  urgency_level: RiskUrgencyLevel;
  urgency_score: number;
  confidence_level: string;
  confidence_score: number;
  is_stale: boolean;
  is_overridden: boolean;
  is_disputed: boolean;
  assessed_at: string;
}

export interface RiskAssessmentListResponse {
  items: RiskAssessmentListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface RiskHistoryItem {
  id: string;
  assessment_id: string;
  engine_version: string;
  composite_score: number;
  risk_band: RiskBand;
  urgency_level: RiskUrgencyLevel;
  confidence_score: number;
  previous_score: number | null;
  score_delta: number;
  trigger_reason: string;
  change_explanation: string;
  snapshot_metadata: Record<string, unknown>;
  created_at: string;
}

export interface RiskOverrideEntry {
  id: string;
  assessment_id: string;
  analyst_id: string | null;
  action: string;
  original_score: number;
  original_band: RiskBand;
  override_band: RiskBand | null;
  rationale: string;
  created_at: string;
}

export interface RiskTelemetryResponse {
  engine_version: string;
  total_incidents: number;
  assessed_incidents: number;
  coverage_percentage: number;
  band_distribution: Record<string, number>;
  critical_and_high_count: number;
  high_urgency_count: number;
  overridden_count: number;
  disputed_count: number;
  stale_count: number;
  recent_score_changes_count: number;
}

export interface RiskMethodologyResponse {
  engine_version: string;
  weights: Record<string, number>;
  risk_bands: Array<{ band: string; min_score: number }>;
  safeguards: string[];
  limitations: string;
}

export type ScanType = "url" | "message" | "combined";

export type RiskLevel = "informational" | "low" | "moderate" | "high" | "critical";

export type ScanVerdict =
  | "no_significant_signal"
  | "low_concern"
  | "suspicious"
  | "high_risk"
  | "critical_risk";

export type ConfidenceLevel = "low" | "medium" | "high";

export type IndicatorType = "url" | "domain" | "ipv4" | "ipv6" | "email" | "phone";

export interface ScanFinding {
  id?: string;
  rule_id: string;
  category: string;
  severity: RiskLevel;
  title: string;
  description: string;
  evidence: Record<string, unknown>;
  score_contribution: number;
}

export interface ScanIndicator {
  id?: string;
  indicator_type: IndicatorType;
  raw_value: string;
  normalized_value: string;
  defanged_value: string;
  context: Record<string, unknown>;
}

export interface Recommendation {
  title: string;
  description: string;
  urgency: string;
  action_type: string;
}

export interface ScanResult {
  id: string;
  scan_type: ScanType;
  raw_input: string;
  input_hash: string;
  risk_score: number;
  risk_level: RiskLevel;
  verdict: ScanVerdict;
  confidence: ConfidenceLevel;
  summary: string;
  recommendations: Recommendation[];
  scan_metadata: Record<string, unknown>;
  findings: ScanFinding[];
  indicators: ScanIndicator[];
  created_at: string;
}

export interface ScanHistoryItem {
  id: string;
  scan_type: ScanType;
  input_preview: string;
  risk_score: number;
  risk_level: RiskLevel;
  verdict: ScanVerdict;
  confidence: ConfidenceLevel;
  findings_count: number;
  indicators_count: number;
  created_at: string;
}

export interface ScanHistoryResponse {
  items: ScanHistoryItem[];
  total: number;
  page: number;
  page_size: number;
}

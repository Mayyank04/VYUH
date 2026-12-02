export type IntelIndicatorType =
  | "url"
  | "domain"
  | "ipv4"
  | "ipv6"
  | "sha256"
  | "sha1"
  | "md5";

export type IntelVerdict =
  | "malicious"
  | "suspicious"
  | "benign_or_no_threat_found"
  | "unknown"
  | "unavailable";

export interface ProviderStatus {
  provider_id: string;
  provider_name: string;
  api_version: string;
  official_docs_url: string;
  supported_indicator_types: IntelIndicatorType[];
  requires_api_key: boolean;
  is_configured: boolean;
  globally_enabled: boolean;
  is_enabled: boolean;
  status: string;
  free_tier_summary: string;
  rate_limit_summary: string;
  cache_ttl_seconds: number;
  privacy_disclosure: string;
  attribution_notice: string;
  limitations_notice: string;
  last_status: string;
  last_error?: string | null;
  last_success_at?: string | null;
}

export interface PrivacyPreviewResponse {
  is_allowed: boolean;
  indicator_type: IntelIndicatorType;
  original_defanged: string;
  sanitized_indicator: string;
  sanitized_defanged: string;
  was_transformed: boolean;
  rejection_reason?: string | null;
  warnings: string[];
  transformation_notes: string[];
}

export interface IntelResultItem {
  id: string;
  provider_id: string;
  provider_name: string;
  provider_version: string;
  verdict: IntelVerdict;
  provider_verdict_raw: string;
  confidence: number;
  threat_categories: string[];
  tags: string[];
  source_reference?: string | null;
  source_url?: string | null;
  first_seen_at?: string | null;
  last_seen_at?: string | null;
  report_count?: number | null;
  cache_hit: boolean;
  data_freshness: string;
  expires_at?: string | null;
  result_status: string;
  error_message?: string | null;
  attribution: string;
  limitations: string;
  raw_summary: Record<string, unknown>;
}

export interface IntelLookupItem {
  id: string;
  lookup_reference: string;
  indicator_type: IntelIndicatorType;
  defanged_indicator: string;
  was_sanitized: boolean;
  sanitization_notes: string[];
  privacy_mode: string;
  consent_confirmed: boolean;
  consent_timestamp: string;
  summary_verdict: IntelVerdict;
  has_disagreement: boolean;
  disagreement_explanation?: string | null;
  review_action?: string | null;
  review_rationale?: string | null;
  reviewed_at?: string | null;
  created_at: string;
  results: IntelResultItem[];
}

export interface IntelLookupListResponse {
  items: IntelLookupItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface IntelTelemetry {
  globally_enabled: boolean;
  providers_total: number;
  providers_configured: number;
  providers_enabled: number;
  total_lookups: number;
  cache_hit_rate: number;
  verdict_distribution: Record<string, number>;
}

import { IndicatorType } from "./scanner";

export type IncidentCategory =
  | "phishing"
  | "sms_fraud"
  | "phone_call_fraud"
  | "upi_payment_fraud"
  | "banking_fraud"
  | "card_fraud"
  | "identity_impersonation"
  | "account_takeover"
  | "social_media_fraud"
  | "job_scam"
  | "investment_scam"
  | "online_shopping_fraud"
  | "delivery_scam"
  | "tech_support_scam"
  | "digital_arrest"
  | "crypto_fraud"
  | "otp_fraud"
  | "malicious_app"
  | "data_exposure"
  | "other";

export type IncidentStatus =
  | "submitted"
  | "triage"
  | "under_review"
  | "needs_information"
  | "escalated"
  | "resolved"
  | "closed";

export type IncidentPriority = "low" | "normal" | "high" | "urgent";

export type IncidentChannel =
  | "sms"
  | "phone_call"
  | "email"
  | "social_media"
  | "messaging_app"
  | "website"
  | "online_marketplace"
  | "payment_app"
  | "in_person"
  | "other";

export type ReportNoteType =
  | "internal_triage"
  | "investigation"
  | "collaboration"
  | "resolution_summary";

export interface CategoryInfo {
  id: IncidentCategory;
  title: string;
  description: string;
}

export interface IncidentIndicator {
  id: string;
  indicator_type: IndicatorType;
  raw_value: string;
  normalized_value: string;
  defanged_value: string;
  source_field: string;
  context_snippet?: string;
  confidence: string;
  created_at: string;
}

export interface IncidentTimelineEvent {
  id: string;
  event_type: string;
  description: string;
  event_time: string;
  actor_name?: string;
}

export interface IncidentNote {
  id: string;
  note_type: ReportNoteType;
  content: string;
  author_id?: string;
  author_name?: string;
  created_at: string;
  updated_at: string;
}

export interface DuplicateCandidate {
  report_id: string;
  report_reference: string;
  shared_indicators_count: number;
  matching_signals: string[];
  confidence: string;
}

export interface IncidentReportListItem {
  id: string;
  report_reference: string;
  category: IncidentCategory;
  title: string;
  status: IncidentStatus;
  priority: IncidentPriority;
  ongoing: boolean;
  financial_loss_occurred: boolean;
  estimated_loss_amount?: number;
  currency: string;
  channel: IncidentChannel;
  indicators_count: number;
  submitted_at: string;
  assigned_analyst_name?: string;
}

export interface IncidentReportDetail {
  id: string;
  report_reference: string;
  reporter_user_id?: string;
  category: IncidentCategory;
  category_other_description?: string;
  title: string;
  description: string;
  incident_time?: string;
  timezone: string;
  ongoing: boolean;

  channel: IncidentChannel;
  affected_service?: string;
  suspected_sender?: string;
  message_content?: string;
  target_url?: string;

  financial_loss_occurred: boolean;
  estimated_loss_amount?: number;
  currency: string;
  payment_method?: string;
  transaction_time?: string;
  funds_recovered: boolean;
  account_access_affected: boolean;
  personal_data_exposed: boolean;
  device_affected?: string;

  status: IncidentStatus;
  priority: IncidentPriority;
  priority_reason?: string;
  assigned_analyst_id?: string;
  assigned_analyst_name?: string;

  report_summary: string;
  redaction_status: string;
  submitted_at: string;
  updated_at: string;

  indicators: IncidentIndicator[];
  timeline: IncidentTimelineEvent[];
  notes: IncidentNote[];
  duplicate_candidates: DuplicateCandidate[];
}

export interface IncidentReportListResponse {
  items: IncidentReportListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface IncidentReportCreatePayload {
  category: IncidentCategory;
  category_other_description?: string;
  title: string;
  description: string;
  incident_time?: string;
  timezone?: string;
  ongoing: boolean;
  channel: IncidentChannel;
  affected_service?: string;
  suspected_sender?: string;
  message_content?: string;
  target_url?: string;
  financial_loss_occurred: boolean;
  estimated_loss_amount?: number;
  currency?: string;
  payment_method?: string;
  funds_recovered?: boolean;
  account_access_affected?: boolean;
  personal_data_exposed?: boolean;
  device_affected?: string;
  contact_email?: string;
  contact_phone?: string;
}

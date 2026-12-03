export type ResponseCaseStatus =
  | "open"
  | "assessing"
  | "planning"
  | "awaiting_approval"
  | "in_progress"
  | "monitoring"
  | "contained"
  | "resolved"
  | "closed"
  | "reopened";

export type ResponsePriority = "informational" | "low" | "moderate" | "high" | "critical";

export interface ResponseDashboardOverview {
  open_cases: number;
  critical_priority_cases: number;
  awaiting_approval_count: number;
  in_progress_tasks: number;
  blocked_tasks: number;
  overdue_tasks: number;
  pending_verification_actions: number;
  resolved_or_closed_cases: number;
  unassigned_cases: number;
}

export interface PlaybookStep {
  key: string;
  title: string;
  mandatory?: boolean;
  requires_approval?: boolean;
  requires_evidence?: boolean;
}

export interface PlaybookItem {
  id: string;
  slug: string;
  version: number;
  title: string;
  category: string;
  description: string;
  status: string;
  steps: PlaybookStep[];
  published_at?: string | null;
  created_at: string;
}

export interface LinkedIncidentItem {
  incident_id: string;
  report_reference: string;
  category: string;
  title: string;
  status: string;
  link_rationale: string;
  linked_at: string;
}

export interface ResponseTaskItem {
  id: string;
  task_reference: string;
  case_id: string;
  title: string;
  description: string;
  status: string;
  priority: ResponsePriority;
  assigned_to_id?: string | null;
  due_at?: string | null;
  is_mandatory: boolean;
  depends_on_task_id?: string | null;
  requires_approval: boolean;
  requires_evidence: boolean;
  completion_notes?: string | null;
  evidence_reference?: string | null;
  completed_at?: string | null;
  created_at: string;
}

export interface ResponseApprovalItem {
  id: string;
  approval_reference: string;
  case_id: string;
  task_id?: string | null;
  action_summary: string;
  requested_by_id: string;
  approver_id?: string | null;
  status: string;
  request_rationale: string;
  decision_rationale?: string | null;
  expires_at?: string | null;
  requested_at: string;
  decided_at?: string | null;
}

export interface ResponseActionItem {
  id: string;
  action_reference: string;
  case_id: string;
  task_id?: string | null;
  approval_id?: string | null;
  action_type: string;
  description: string;
  external_system: string;
  execution_method: string;
  executed_at: string;
  external_reference_number?: string | null;
  outcome_notes: string;
  verification_status: string;
  verified_at?: string | null;
  verification_notes?: string | null;
  evidence_reference?: string | null;
}

export interface VictimGuidanceItem {
  id: string;
  case_id: string;
  incident_id?: string | null;
  category: string;
  language: string;
  template_version: string;
  guidance_title: string;
  guidance_steps: string[];
  official_resources: Array<{
    title: string;
    organization: string;
    url: string;
    description: string;
  }>;
  custom_notes?: string | null;
  handoff_status: string;
  handed_off_at?: string | null;
  created_at: string;
}

export interface ResponseTimelineItem {
  id: string;
  case_id: string;
  actor_id?: string | null;
  event_type: string;
  description: string;
  rationale?: string | null;
  created_at: string;
}

export interface ResponseCaseSummary {
  id: string;
  case_reference: string;
  title: string;
  status: ResponseCaseStatus;
  priority: ResponsePriority;
  assigned_analyst_id?: string | null;
  incident_count: number;
  task_count: number;
  pending_approvals_count: number;
  created_at: string;
  updated_at: string;
}

export interface ResponseCaseListResponse {
  items: ResponseCaseSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface ResponseCaseDetail {
  id: string;
  case_reference: string;
  title: string;
  summary: string;
  status: ResponseCaseStatus;
  priority: ResponsePriority;
  priority_rationale: string;
  assigned_analyst_id?: string | null;
  organization_id?: string | null;
  playbook_id?: string | null;
  playbook_version_snapshot?: {
    id: string;
    slug: string;
    version: number;
    title: string;
    category: string;
    steps: PlaybookStep[];
  } | null;
  completed_playbook_steps: string[];
  objectives: string[];
  outcome_summary?: string | null;
  closure_rationale?: string | null;
  closed_at?: string | null;
  reopen_history: Array<Record<string, unknown>>;
  created_at: string;
  updated_at: string;
  linked_incidents: LinkedIncidentItem[];
  tasks: ResponseTaskItem[];
  approvals: ResponseApprovalItem[];
  actions: ResponseActionItem[];
  guidance_records: VictimGuidanceItem[];
  timeline_events: ResponseTimelineItem[];
  intelligence_context: {
    risk_assessments?: Array<{
      subject_reference: string;
      composite_score: number;
      risk_band: string;
      effective_risk_band: string;
      urgency_level: string;
    }>;
    intelligence_lookups?: Array<{
      lookup_reference: string;
      defanged_indicator: string;
      summary_verdict: string;
      has_disagreement: boolean;
    }>;
  };
}

import { apiRequest } from "@/lib/api";
import type {
  PlaybookItem,
  ResponseActionItem,
  ResponseApprovalItem,
  ResponseCaseDetail,
  ResponseCaseListResponse,
  ResponseCaseStatus,
  ResponseDashboardOverview,
  ResponsePriority,
  ResponseTaskItem,
  VictimGuidanceItem,
} from "@/types/response";

export async function fetchResponseOverview(): Promise<ResponseDashboardOverview> {
  return apiRequest<ResponseDashboardOverview>("/api/v1/analyst/response/overview");
}

export async function fetchResponsePlaybooks(): Promise<PlaybookItem[]> {
  return apiRequest<PlaybookItem[]>("/api/v1/analyst/response/playbooks");
}

export async function fetchResponseCases(params?: {
  status?: string;
  priority?: string;
  page?: number;
  page_size?: number;
}): Promise<ResponseCaseListResponse> {
  const qs = new URLSearchParams();
  if (params?.status) qs.set("status", params.status);
  if (params?.priority) qs.set("priority", params.priority);
  if (params?.page) qs.set("page", String(params.page));
  if (params?.page_size) qs.set("page_size", String(params.page_size));
  const query = qs.toString();
  return apiRequest<ResponseCaseListResponse>(
    `/api/v1/analyst/response/cases${query ? `?${query}` : ""}`
  );
}

export async function createResponseCase(payload: {
  title: string;
  summary: string;
  priority: ResponsePriority;
  priority_rationale: string;
  incident_ids: string[];
  playbook_id?: string;
}): Promise<ResponseCaseDetail> {
  return apiRequest<ResponseCaseDetail>("/api/v1/analyst/response/cases", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchResponseCaseDetail(caseId: string): Promise<ResponseCaseDetail> {
  return apiRequest<ResponseCaseDetail>(`/api/v1/analyst/response/cases/${caseId}`);
}

export async function transitionResponseCase(
  caseId: string,
  target_status: ResponseCaseStatus,
  rationale: string,
  outcome_summary?: string
): Promise<ResponseCaseDetail> {
  return apiRequest<ResponseCaseDetail>(
    `/api/v1/analyst/response/cases/${caseId}/transition`,
    {
      method: "POST",
      body: JSON.stringify({ target_status, rationale, outcome_summary }),
    }
  );
}

export async function togglePlaybookStep(
  caseId: string,
  step_key: string,
  completed: boolean
): Promise<ResponseCaseDetail> {
  return apiRequest<ResponseCaseDetail>(
    `/api/v1/analyst/response/cases/${caseId}/playbook-steps`,
    {
      method: "POST",
      body: JSON.stringify({ step_key, completed }),
    }
  );
}

export async function createResponseTask(
  caseId: string,
  payload: {
    title: string;
    description: string;
    priority: ResponsePriority;
    is_mandatory: boolean;
    requires_approval?: boolean;
    requires_evidence?: boolean;
  }
): Promise<ResponseTaskItem> {
  return apiRequest<ResponseTaskItem>(`/api/v1/analyst/response/cases/${caseId}/tasks`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function completeResponseTask(
  taskId: string,
  completion_notes: string,
  evidence_reference?: string
): Promise<ResponseTaskItem> {
  return apiRequest<ResponseTaskItem>(`/api/v1/analyst/response/tasks/${taskId}/complete`, {
    method: "POST",
    body: JSON.stringify({ completion_notes, evidence_reference }),
  });
}

export async function requestCaseApproval(
  caseId: string,
  action_summary: string,
  rationale: string
): Promise<ResponseApprovalItem> {
  return apiRequest<ResponseApprovalItem>(
    `/api/v1/analyst/response/cases/${caseId}/approvals`,
    {
      method: "POST",
      body: JSON.stringify({ action_summary, rationale }),
    }
  );
}

export async function decideCaseApproval(
  approvalId: string,
  approve: boolean,
  rationale: string
): Promise<ResponseApprovalItem> {
  return apiRequest<ResponseApprovalItem>(
    `/api/v1/analyst/response/approvals/${approvalId}/decide`,
    {
      method: "POST",
      body: JSON.stringify({ approve, rationale }),
    }
  );
}

export async function recordManualAction(
  caseId: string,
  payload: {
    action_type: string;
    description: string;
    external_system: string;
    outcome_notes: string;
    external_reference_number?: string;
    evidence_reference?: string;
  }
): Promise<ResponseActionItem> {
  return apiRequest<ResponseActionItem>(`/api/v1/analyst/response/cases/${caseId}/actions`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function verifyManualAction(
  actionId: string,
  verification_status: "verified" | "failed" | "inconclusive",
  verification_notes: string
): Promise<ResponseActionItem> {
  return apiRequest<ResponseActionItem>(
    `/api/v1/analyst/response/actions/${actionId}/verify`,
    {
      method: "POST",
      body: JSON.stringify({ verification_status, verification_notes }),
    }
  );
}

export async function prepareVictimGuidance(
  caseId: string,
  category: string,
  custom_notes?: string
): Promise<VictimGuidanceItem> {
  return apiRequest<VictimGuidanceItem>(
    `/api/v1/analyst/response/cases/${caseId}/guidance`,
    {
      method: "POST",
      body: JSON.stringify({ category, language: "en", custom_notes }),
    }
  );
}

export async function updateGuidanceHandoff(
  guidanceId: string,
  handoff_status: "handed_off" | "acknowledged"
): Promise<VictimGuidanceItem> {
  return apiRequest<VictimGuidanceItem>(
    `/api/v1/analyst/response/guidance/${guidanceId}/handoff`,
    {
      method: "POST",
      body: JSON.stringify({ handoff_status }),
    }
  );
}

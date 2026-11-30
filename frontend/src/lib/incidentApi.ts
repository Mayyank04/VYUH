import { apiRequest } from "@/lib/api";
import {
  CategoryInfo,
  IncidentNote,
  IncidentPriority,
  IncidentReportCreatePayload,
  IncidentReportDetail,
  IncidentReportListResponse,
  IncidentStatus,
  ReportNoteType,
} from "@/types/incident";

export async function fetchIncidentCategories(): Promise<CategoryInfo[]> {
  return apiRequest<CategoryInfo[]>("/api/v1/reports/categories");
}

export async function submitIncidentReport(
  payload: IncidentReportCreatePayload
): Promise<IncidentReportDetail> {
  return apiRequest<IncidentReportDetail>("/api/v1/reports", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchMyReports(
  page: number = 1,
  pageSize: number = 10,
  status?: string,
  category?: string
): Promise<IncidentReportListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (status) params.set("status", status);
  if (category) params.set("category", category);

  return apiRequest<IncidentReportListResponse>(`/api/v1/reports/my?${params.toString()}`);
}

export async function fetchMyReportDetail(reportId: string): Promise<IncidentReportDetail> {
  return apiRequest<IncidentReportDetail>(`/api/v1/reports/my/${reportId}`);
}

export async function deleteMyReport(reportId: string): Promise<{ message: string; id: string }> {
  return apiRequest<{ message: string; id: string }>(`/api/v1/reports/my/${reportId}`, {
    method: "DELETE",
  });
}

// ---------------------------------------------------------------------------
// Analyst API calls
// ---------------------------------------------------------------------------

export async function fetchAnalystQueue(
  page: number = 1,
  pageSize: number = 15,
  status?: string,
  priority?: string,
  category?: string,
  search?: string
): Promise<IncidentReportListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (status) params.set("status", status);
  if (priority) params.set("priority", priority);
  if (category) params.set("category", category);
  if (search) params.set("search", search);

  return apiRequest<IncidentReportListResponse>(`/api/v1/analyst/reports?${params.toString()}`);
}

export async function fetchAnalystReportDetail(reportId: string): Promise<IncidentReportDetail> {
  return apiRequest<IncidentReportDetail>(`/api/v1/analyst/reports/${reportId}`);
}

export async function updateReportStatus(
  reportId: string,
  newStatus: IncidentStatus,
  reason: string
): Promise<IncidentReportDetail> {
  return apiRequest<IncidentReportDetail>(`/api/v1/analyst/reports/${reportId}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status: newStatus, reason }),
  });
}

export async function updateReportPriority(
  reportId: string,
  newPriority: IncidentPriority,
  reason: string
): Promise<IncidentReportDetail> {
  return apiRequest<IncidentReportDetail>(`/api/v1/analyst/reports/${reportId}/priority`, {
    method: "PATCH",
    body: JSON.stringify({ priority: newPriority, reason }),
  });
}

export async function addAnalystNote(
  reportId: string,
  noteType: ReportNoteType,
  content: string
): Promise<IncidentNote> {
  return apiRequest<IncidentNote>(`/api/v1/analyst/reports/${reportId}/notes`, {
    method: "POST",
    body: JSON.stringify({ note_type: noteType, content }),
  });
}

export async function assignReportAnalyst(
  reportId: string,
  analystId: string | null,
  reason?: string
): Promise<IncidentReportDetail> {
  return apiRequest<IncidentReportDetail>(`/api/v1/analyst/reports/${reportId}/assign`, {
    method: "POST",
    body: JSON.stringify({ analyst_id: analystId, reason }),
  });
}

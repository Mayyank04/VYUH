import { apiRequest } from "@/lib/api";
import type {
  RiskAssessmentListResponse,
  RiskAssessmentResponse,
  RiskBand,
  RiskHistoryItem,
  RiskMethodologyResponse,
  RiskOverrideEntry,
  RiskSubjectType,
  RiskTelemetryResponse,
} from "@/types/risk";

export async function fetchRiskTelemetry(): Promise<RiskTelemetryResponse> {
  return apiRequest<RiskTelemetryResponse>("/api/v1/analyst/risk/telemetry");
}

export async function fetchRiskMethodology(): Promise<RiskMethodologyResponse> {
  return apiRequest<RiskMethodologyResponse>("/api/v1/analyst/risk/methodology");
}

export async function fetchRiskAssessments(params?: {
  subject_type?: string;
  risk_band?: string;
  urgency_level?: string;
  is_stale?: boolean;
  is_overridden?: boolean;
  page?: number;
  page_size?: number;
}): Promise<RiskAssessmentListResponse> {
  const qs = new URLSearchParams();
  if (params?.subject_type) qs.set("subject_type", params.subject_type);
  if (params?.risk_band) qs.set("risk_band", params.risk_band);
  if (params?.urgency_level) qs.set("urgency_level", params.urgency_level);
  if (params?.is_stale !== undefined) qs.set("is_stale", String(params.is_stale));
  if (params?.is_overridden !== undefined) qs.set("is_overridden", String(params.is_overridden));
  if (params?.page) qs.set("page", String(params.page));
  if (params?.page_size) qs.set("page_size", String(params.page_size));
  const query = qs.toString();
  return apiRequest<RiskAssessmentListResponse>(
    `/api/v1/analyst/risk/assessments${query ? `?${query}` : ""}`
  );
}

export async function reconcileRiskAssessments(): Promise<{
  incidents_evaluated: number;
  entities_evaluated: number;
  campaigns_evaluated: number;
}> {
  return apiRequest("/api/v1/analyst/risk/reconcile", {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export async function fetchSubjectRisk(
  subjectType: RiskSubjectType,
  subjectId: string
): Promise<RiskAssessmentResponse> {
  const pathMap: Record<RiskSubjectType, string> = {
    incident: `/api/v1/analyst/risk/incidents/${subjectId}`,
    entity: `/api/v1/analyst/risk/entities/${subjectId}`,
    campaign: `/api/v1/analyst/risk/campaigns/${subjectId}`,
  };
  return apiRequest<RiskAssessmentResponse>(pathMap[subjectType]);
}

export async function reassessSubjectRisk(
  subjectType: RiskSubjectType,
  subjectId: string,
  force = false
): Promise<RiskAssessmentResponse> {
  const pathMap: Record<RiskSubjectType, string> = {
    incident: `/api/v1/analyst/risk/incidents/${subjectId}/reassess`,
    entity: `/api/v1/analyst/risk/entities/${subjectId}/reassess`,
    campaign: `/api/v1/analyst/risk/campaigns/${subjectId}/reassess`,
  };
  return apiRequest<RiskAssessmentResponse>(pathMap[subjectType], {
    method: "POST",
    body: JSON.stringify({
      force,
      reason: "manual_analyst_reassessment",
    }),
  });
}

export async function fetchRiskHistory(
  subjectType: RiskSubjectType,
  subjectId: string
): Promise<RiskHistoryItem[]> {
  return apiRequest<RiskHistoryItem[]>(
    `/api/v1/analyst/risk/${subjectType}/${subjectId}/history`
  );
}

export async function fetchRiskOverrides(
  subjectType: RiskSubjectType,
  subjectId: string
): Promise<RiskOverrideEntry[]> {
  return apiRequest<RiskOverrideEntry[]>(
    `/api/v1/analyst/risk/${subjectType}/${subjectId}/overrides`
  );
}

export async function overrideRiskAssessment(
  subjectType: RiskSubjectType,
  subjectId: string,
  override_risk_band: RiskBand,
  rationale: string
): Promise<RiskAssessmentResponse> {
  return apiRequest<RiskAssessmentResponse>(
    `/api/v1/analyst/risk/${subjectType}/${subjectId}/override`,
    {
      method: "POST",
      body: JSON.stringify({ override_risk_band, rationale }),
    }
  );
}

export async function restoreRiskAssessment(
  subjectType: RiskSubjectType,
  subjectId: string,
  rationale: string
): Promise<RiskAssessmentResponse> {
  return apiRequest<RiskAssessmentResponse>(
    `/api/v1/analyst/risk/${subjectType}/${subjectId}/restore`,
    {
      method: "POST",
      body: JSON.stringify({ rationale }),
    }
  );
}

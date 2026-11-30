/**
 * API client library for Phase 7 Campaign Analysis, Clustered Threat Intelligence, and Review.
 */

import { apiRequest } from "@/lib/api";
import {
  CampaignDetail,
  CampaignDetectionRun,
  CampaignGraphResponse,
  CampaignIncidentMembership,
  CampaignListResponse,
  CampaignStats,
  CampaignSummary,
} from "@/types/campaign";

export interface CampaignListParams {
  page?: number;
  page_size?: number;
  status?: string;
  signal_type?: string;
  q?: string;
}

export async function fetchCampaignStats(): Promise<CampaignStats> {
  return apiRequest<CampaignStats>("/api/v1/analyst/campaigns/stats");
}

export async function listCampaigns(
  params?: CampaignListParams
): Promise<CampaignListResponse> {
  const query = new URLSearchParams();
  if (params?.page) query.set("page", params.page.toString());
  if (params?.page_size) query.set("page_size", params.page_size.toString());
  if (params?.status && params.status !== "all") query.set("status", params.status);
  if (params?.signal_type && params.signal_type !== "all") query.set("signal_type", params.signal_type);
  if (params?.q) query.set("q", params.q);

  const qs = query.toString();
  return apiRequest<CampaignListResponse>(`/api/v1/analyst/campaigns${qs ? `?${qs}` : ""}`);
}

export async function getCampaignDetail(idOrRef: string): Promise<CampaignDetail> {
  return apiRequest<CampaignDetail>(`/api/v1/analyst/campaigns/${encodeURIComponent(idOrRef)}`);
}

export async function getCampaignGraph(campaignId: string): Promise<CampaignGraphResponse> {
  return apiRequest<CampaignGraphResponse>(`/api/v1/analyst/campaigns/${campaignId}/graph`);
}

export async function triggerCampaignDetection(params?: {
  time_window_days?: number;
  run_mode?: string;
}): Promise<CampaignDetectionRun> {
  return apiRequest<CampaignDetectionRun>("/api/v1/analyst/campaigns/detect", {
    method: "POST",
    body: JSON.stringify(params || {}),
  });
}

export async function reviewCampaign(
  campaignId: string,
  newStatus: string,
  rationale: string
): Promise<CampaignSummary> {
  return apiRequest<CampaignSummary>(`/api/v1/analyst/campaigns/${campaignId}/review`, {
    method: "POST",
    body: JSON.stringify({ new_status: newStatus, rationale }),
  });
}

export async function addIncidentMembership(
  campaignId: string,
  incidentId: string,
  rationale: string
): Promise<CampaignIncidentMembership> {
  return apiRequest<CampaignIncidentMembership>(`/api/v1/analyst/campaigns/${campaignId}/incidents`, {
    method: "POST",
    body: JSON.stringify({ incident_id: incidentId, rationale }),
  });
}

export async function removeIncidentMembership(
  campaignId: string,
  incidentId: string,
  rationale: string
): Promise<CampaignIncidentMembership> {
  return apiRequest<CampaignIncidentMembership>(
    `/api/v1/analyst/campaigns/${campaignId}/incidents/${incidentId}?rationale=${encodeURIComponent(rationale)}`,
    {
      method: "DELETE",
    }
  );
}

export async function splitCampaign(
  sourceCampaignId: string,
  targetIncidentIds: string[],
  newName: string,
  rationale: string
): Promise<CampaignSummary> {
  return apiRequest<CampaignSummary>("/api/v1/analyst/campaigns/split", {
    method: "POST",
    body: JSON.stringify({
      source_campaign_id: sourceCampaignId,
      target_incident_ids: targetIncidentIds,
      new_name: newName,
      rationale,
    }),
  });
}

export async function mergeCampaigns(
  sourceCampaignId: string,
  targetCampaignId: string,
  rationale: string
): Promise<CampaignSummary> {
  return apiRequest<CampaignSummary>("/api/v1/analyst/campaigns/merge", {
    method: "POST",
    body: JSON.stringify({
      source_campaign_id: sourceCampaignId,
      target_campaign_id: targetCampaignId,
      rationale,
    }),
  });
}

export async function listDetectionRuns(limit: number = 10): Promise<CampaignDetectionRun[]> {
  return apiRequest<CampaignDetectionRun[]>(`/api/v1/analyst/campaigns/detection-runs?limit=${limit}`);
}

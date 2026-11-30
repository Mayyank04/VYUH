/**
 * API client library for Evidence Vault, Forensics, and Chain of Custody.
 */

import { apiRequest } from "@/lib/api";
import {
  CustodyChainVerificationResult,
  EvidenceItem,
  EvidenceItemDetail,
  EvidenceListResponse,
  EvidenceVerificationResult,
} from "@/types/evidence";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ---------------------------------------------------------------------------
// Citizen Endpoints
// ---------------------------------------------------------------------------

export async function uploadReportEvidence(
  reportId: string,
  formData: FormData
): Promise<EvidenceItem[]> {
  return apiRequest<EvidenceItem[]>(`/api/v1/reports/${reportId}/evidence`, {
    method: "POST",
    body: formData,
  });
}

export async function fetchReportEvidence(reportId: string): Promise<EvidenceItem[]> {
  return apiRequest<EvidenceItem[]>(`/api/v1/reports/${reportId}/evidence`);
}

export async function fetchEvidenceDetail(evidenceId: string): Promise<EvidenceItemDetail> {
  return apiRequest<EvidenceItemDetail>(`/api/v1/evidence/${evidenceId}`);
}

export async function requestEvidenceDeletion(
  evidenceId: string,
  reason: string
): Promise<EvidenceItem> {
  return apiRequest<EvidenceItem>(`/api/v1/evidence/${evidenceId}/deletion-request`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export function getEvidencePreviewUrl(evidenceId: string): string {
  return `${API_BASE}/api/v1/evidence/${evidenceId}/preview`;
}

export function getEvidenceDownloadUrl(evidenceId: string): string {
  return `${API_BASE}/api/v1/evidence/${evidenceId}/download`;
}

// ---------------------------------------------------------------------------
// Analyst Endpoints
// ---------------------------------------------------------------------------

export async function fetchAnalystEvidenceInventory(
  page: number = 1,
  pageSize: number = 20,
  status?: string,
  integrityStatus?: string,
  category?: string,
  search?: string
): Promise<EvidenceListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (status) params.set("status", status);
  if (integrityStatus) params.set("integrity_status", integrityStatus);
  if (category) params.set("category", category);
  if (search) params.set("search", search);

  return apiRequest<EvidenceListResponse>(`/api/v1/analyst/evidence?${params.toString()}`);
}

export async function fetchAnalystEvidenceDetail(evidenceId: string): Promise<EvidenceItemDetail> {
  return apiRequest<EvidenceItemDetail>(`/api/v1/analyst/evidence/${evidenceId}`);
}

export async function verifyEvidenceIntegrity(
  evidenceId: string
): Promise<EvidenceVerificationResult> {
  return apiRequest<EvidenceVerificationResult>(`/api/v1/analyst/evidence/${evidenceId}/verify`, {
    method: "POST",
  });
}

export async function verifyCustodyChain(
  evidenceId: string
): Promise<CustodyChainVerificationResult> {
  return apiRequest<CustodyChainVerificationResult>(`/api/v1/analyst/evidence/${evidenceId}/custody`);
}

export async function updateEvidenceMetadata(
  evidenceId: string,
  payload: {
    category?: string;
    description?: string;
    source_description?: string;
    reason: string;
  }
): Promise<EvidenceItem> {
  return apiRequest<EvidenceItem>(`/api/v1/analyst/evidence/${evidenceId}/metadata`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function flagEvidence(
  evidenceId: string,
  reason: string
): Promise<EvidenceItem> {
  return apiRequest<EvidenceItem>(`/api/v1/analyst/evidence/${evidenceId}/flag`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export async function unflagEvidence(
  evidenceId: string,
  reason: string
): Promise<EvidenceItem> {
  return apiRequest<EvidenceItem>(`/api/v1/analyst/evidence/${evidenceId}/unflag`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export async function executeEvidenceDeletion(
  evidenceId: string,
  reason: string
): Promise<EvidenceItem> {
  return apiRequest<EvidenceItem>(`/api/v1/analyst/evidence/${evidenceId}/deletion`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

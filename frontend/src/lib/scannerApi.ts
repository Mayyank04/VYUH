import { apiRequest } from "@/lib/api";
import {
  ScanHistoryResponse,
  ScanResult,
} from "@/types/scanner";

export async function scanUrl(url: string): Promise<ScanResult> {
  return apiRequest<ScanResult>("/api/v1/scanner/analyze/url", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export async function scanMessage(
  message: string,
  sender?: string
): Promise<ScanResult> {
  return apiRequest<ScanResult>("/api/v1/scanner/analyze/message", {
    method: "POST",
    body: JSON.stringify({ message, sender: sender || undefined }),
  });
}

export async function scanCombined(
  message: string,
  url?: string,
  sender?: string
): Promise<ScanResult> {
  return apiRequest<ScanResult>("/api/v1/scanner/analyze/combined", {
    method: "POST",
    body: JSON.stringify({
      message,
      url: url || undefined,
      sender: sender || undefined,
    }),
  });
}

export async function fetchScanHistory(
  page: number = 1,
  pageSize: number = 10
): Promise<ScanHistoryResponse> {
  return apiRequest<ScanHistoryResponse>(
    `/api/v1/scanner/history?page=${page}&page_size=${pageSize}`
  );
}

export async function fetchScanDetail(scanId: string): Promise<ScanResult> {
  return apiRequest<ScanResult>(`/api/v1/scanner/history/${scanId}`);
}

export async function deleteScanRecord(
  scanId: string
): Promise<{ message: string; scan_id: string }> {
  return apiRequest<{ message: string; scan_id: string }>(
    `/api/v1/scanner/history/${scanId}`,
    {
      method: "DELETE",
    }
  );
}

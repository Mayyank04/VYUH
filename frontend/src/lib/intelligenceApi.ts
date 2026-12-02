import { apiRequest } from "@/lib/api";
import type {
  IntelIndicatorType,
  IntelLookupItem,
  IntelLookupListResponse,
  IntelTelemetry,
  PrivacyPreviewResponse,
  ProviderStatus,
} from "@/types/intelligence";

export async function fetchIntelTelemetry(): Promise<IntelTelemetry> {
  return apiRequest<IntelTelemetry>("/api/v1/analyst/intelligence/telemetry");
}

export async function fetchIntelProviders(): Promise<ProviderStatus[]> {
  return apiRequest<ProviderStatus[]>("/api/v1/analyst/intelligence/providers");
}

export async function toggleIntelProvider(
  providerId: string,
  isEnabled: boolean
): Promise<ProviderStatus> {
  return apiRequest<ProviderStatus>(
    `/api/v1/analyst/intelligence/providers/${providerId}/toggle`,
    {
      method: "POST",
      body: JSON.stringify({ is_enabled: isEnabled }),
    }
  );
}

export async function previewIndicatorPrivacy(
  indicatorType: IntelIndicatorType,
  rawValue: string
): Promise<PrivacyPreviewResponse> {
  return apiRequest<PrivacyPreviewResponse>("/api/v1/analyst/intelligence/preview", {
    method: "POST",
    body: JSON.stringify({ indicator_type: indicatorType, raw_value: rawValue }),
  });
}

export async function executeIntelLookup(params: {
  indicator_type: IntelIndicatorType;
  raw_value: string;
  provider_ids: string[];
  consent_confirmed: boolean;
  confirmed_sanitized_indicator?: string;
  bypass_cache?: boolean;
}): Promise<IntelLookupItem> {
  return apiRequest<IntelLookupItem>("/api/v1/analyst/intelligence/lookup", {
    method: "POST",
    body: JSON.stringify(params),
  });
}

export async function fetchIntelLookups(page = 1, pageSize = 20): Promise<IntelLookupListResponse> {
  return apiRequest<IntelLookupListResponse>(
    `/api/v1/analyst/intelligence/lookups?page=${page}&page_size=${pageSize}`
  );
}

export async function reviewIntelLookup(
  lookupId: string,
  action: "acknowledge" | "relevant" | "irrelevant" | "dispute" | "dismiss" | "reopen",
  rationale: string
): Promise<IntelLookupItem> {
  return apiRequest<IntelLookupItem>(`/api/v1/analyst/intelligence/lookups/${lookupId}/review`, {
    method: "POST",
    body: JSON.stringify({ action, rationale }),
  });
}

export async function invalidateIntelCache(
  providerId?: string
): Promise<{ entries_removed: number }> {
  return apiRequest<{ entries_removed: number }>(
    "/api/v1/analyst/intelligence/cache/invalidate",
    {
      method: "POST",
      body: JSON.stringify({ provider_id: providerId || null }),
    }
  );
}

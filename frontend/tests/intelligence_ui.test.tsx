import React from "react";
import "@testing-library/jest-dom";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import AnalystIntelligencePage from "@/app/analyst/intelligence/page";
import IntelligenceProviderSettingsPage from "@/app/settings/intelligence/page";
import * as intelApi from "@/lib/intelligenceApi";

vi.mock("@/context/AuthContext", () => ({
  useAuth: () => ({
    user: {
      id: "analyst-1",
      email: "analyst@vyuh.org",
      display_name: "Lead Analyst",
      role: "analyst",
    },
    isAuthenticated: true,
    isLoading: false,
    logout: vi.fn(),
  }),
}));

vi.mock("next/navigation", () => ({
  usePathname: () => "/analyst/intelligence",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

vi.mock("@/lib/intelligenceApi", () => ({
  fetchIntelTelemetry: vi.fn(),
  fetchIntelProviders: vi.fn(),
  toggleIntelProvider: vi.fn(),
  previewIndicatorPrivacy: vi.fn(),
  executeIntelLookup: vi.fn(),
  fetchIntelLookups: vi.fn(),
  reviewIntelLookup: vi.fn(),
  invalidateIntelCache: vi.fn(),
}));

const mockProviders = [
  {
    provider_id: "urlhaus",
    provider_name: "URLhaus (abuse.ch)",
    api_version: "v1",
    official_docs_url: "https://urlhaus-api.abuse.ch/",
    supported_indicator_types: ["url", "domain", "md5", "sha256"] as any,
    requires_api_key: true,
    is_configured: true,
    globally_enabled: true,
    is_enabled: true,
    status: "configured",
    free_tier_summary: "Free Community API",
    rate_limit_summary: "Fair use",
    cache_ttl_seconds: 3600,
    privacy_disclosure: "Sent to abuse.ch",
    attribution_notice: "Data courtesy of abuse.ch",
    limitations_notice: "Not proof of safety.",
    last_status: "configured",
  },
  {
    provider_id: "abuseipdb",
    provider_name: "AbuseIPDB",
    api_version: "v2",
    official_docs_url: "https://docs.abuseipdb.com/",
    supported_indicator_types: ["ipv4", "ipv6"] as any,
    requires_api_key: true,
    is_configured: false,
    globally_enabled: true,
    is_enabled: false,
    status: "not_configured",
    free_tier_summary: "1,000/day",
    rate_limit_summary: "1,000/day",
    cache_ttl_seconds: 21600,
    privacy_disclosure: "Sent to AbuseIPDB",
    attribution_notice: "AbuseIPDB",
    limitations_notice: "Shared IP caveat.",
    last_status: "not_configured",
  },
];

describe("VYUH Phase 9 External Intelligence UI Tests", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(intelApi.fetchIntelTelemetry).mockResolvedValue({
      globally_enabled: false,
      providers_total: 3,
      providers_configured: 1,
      providers_enabled: 1,
      total_lookups: 0,
      cache_hit_rate: 0,
      verdict_distribution: {},
    });
    vi.mocked(intelApi.fetchIntelProviders).mockResolvedValue(mockProviders);
    vi.mocked(intelApi.fetchIntelLookups).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
    });
  });

  it("renders AnalystIntelligencePage with default DISABLED state and empty lookup history", async () => {
    render(<AnalystIntelligencePage />);

    await waitFor(() => {
      expect(screen.getByText("External Intelligence Enrichment Desk")).toBeInTheDocument();
      expect(screen.getByText("DISABLED (LOCAL-ONLY)")).toBeInTheDocument();
      expect(screen.getByText("No external lookups executed yet.")).toBeInTheDocument();
    });
  });

  it("enforces privacy preview and explicit consent before executing lookup", async () => {
    vi.mocked(intelApi.previewIndicatorPrivacy).mockResolvedValue({
      is_allowed: true,
      indicator_type: "url",
      original_defanged: "hxxps://evil[.]xyz/login?token=123",
      sanitized_indicator: "https://evil.xyz/login",
      sanitized_defanged: "hxxps://evil[.]xyz/login",
      was_transformed: true,
      warnings: [],
      transformation_notes: ["Removed sensitive/tracking query parameter 'token'."],
    });
    vi.mocked(intelApi.executeIntelLookup).mockResolvedValue({
      id: "lk-1",
      lookup_reference: "VYUH-INT-2026-AA11BB",
      indicator_type: "url",
      defanged_indicator: "hxxps://evil[.]xyz/login",
      was_sanitized: true,
      sanitization_notes: ["Removed sensitive/tracking query parameter 'token'."],
      privacy_mode: "selective_provider",
      consent_confirmed: true,
      consent_timestamp: "2026-12-02T12:00:00Z",
      summary_verdict: "malicious",
      has_disagreement: false,
      created_at: "2026-12-02T12:00:00Z",
      results: [
        {
          id: "res-1",
          provider_id: "urlhaus",
          provider_name: "URLhaus (abuse.ch)",
          provider_version: "v1",
          verdict: "malicious",
          provider_verdict_raw: "ok (online)",
          confidence: 0.85,
          threat_categories: ["malware_download"],
          tags: ["phish"],
          cache_hit: false,
          data_freshness: "live",
          result_status: "success",
          attribution: "Data courtesy of abuse.ch",
          limitations: "Not proof of guilt.",
          raw_summary: {},
        },
      ],
    });

    render(<AnalystIntelligencePage />);
    await waitFor(() => expect(screen.getByText("Check Privacy")).toBeInTheDocument());

    const input = screen.getByPlaceholderText(/Enter public indicator/);
    fireEvent.change(input, { target: { value: "https://evil.xyz/login?token=123" } });
    fireEvent.click(screen.getByText("Check Privacy"));

    await waitFor(() => {
      expect(screen.getByText(/Sensitive Parameters \/ Credentials Stripped/)).toBeInTheDocument();
    });

    const submitBtn = screen.getByText("Confirm & Execute Lookup").closest("button")!;
    expect(submitBtn).toBeDisabled();

    fireEvent.click(screen.getByText(/I confirm this external lookup/));
    expect(submitBtn).not.toBeDisabled();

    fireEvent.click(submitBtn);
    await waitFor(() => {
      expect(intelApi.executeIntelLookup).toHaveBeenCalledTimes(1);
      expect(screen.getByText("VYUH-INT-2026-AA11BB · URL")).toBeInTheDocument();
    });
  });

  it("renders IntelligenceProviderSettingsPage and disables toggle for unconfigured providers", async () => {
    render(<IntelligenceProviderSettingsPage />);

    await waitFor(() => {
      expect(screen.getByText("External Intelligence Provider Settings")).toBeInTheDocument();
      expect(screen.getByText("URLhaus (abuse.ch)")).toBeInTheDocument();
      expect(screen.getAllByText("AbuseIPDB").length).toBeGreaterThan(0);
      expect(screen.getByText("KEY CONFIGURED")).toBeInTheDocument();
      expect(screen.getByText("NOT CONFIGURED")).toBeInTheDocument();
    });

    const disabledBtn = screen.getByText("Disabled").closest("button")!;
    expect(disabledBtn).toBeDisabled();
  });
});

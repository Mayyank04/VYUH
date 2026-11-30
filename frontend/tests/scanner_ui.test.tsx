import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ScannerPage from "../src/app/scanner/page";
import { AuthProvider } from "../src/context/AuthContext";
import * as scannerApi from "../src/lib/scannerApi";

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
  }),
  usePathname: () => "/scanner",
}));

describe("VYUH Phase 3 Threat Scanner Interface Tests", () => {
  it("renders the Threat Scanner with tabs, inputs, and static guarantee banner", () => {
    render(
      <AuthProvider>
        <ScannerPage />
      </AuthProvider>
    );

    expect(screen.getByText("Threat IOC & Phishing Scanner")).toBeDefined();
    expect(screen.getByText(/STATIC-ONLY EVALUATION/i)).toBeDefined();
    expect(screen.getByText("[1. URL ANALYSIS]")).toBeDefined();
    expect(screen.getByText("[2. MESSAGE INTELLIGENCE]")).toBeDefined();
    expect(screen.getByText("[3. COMBINED ANALYSIS]")).toBeDefined();

    // Verify URL input exists by default
    const urlInput = screen.getByLabelText("Target URL to Analyze:") as HTMLInputElement;
    expect(urlInput).toBeDefined();

    // Verify sample buttons
    expect(screen.getByText("[SBI Phish URL]")).toBeDefined();
    expect(screen.getByText("[Urgent KYC SMS]")).toBeDefined();
  });

  it("switches modes and updates form inputs accordingly", () => {
    render(
      <AuthProvider>
        <ScannerPage />
      </AuthProvider>
    );

    // Switch to Message Intelligence mode
    const msgTab = screen.getByText("[2. MESSAGE INTELLIGENCE]");
    fireEvent.click(msgTab);

    expect(
      screen.getByLabelText("Message / SMS / Email Text Context:")
    ).toBeDefined();
    expect(
      screen.getByLabelText("Optional Sender Address / Caller ID:")
    ).toBeDefined();

    // Click sample button to pre-fill
    const sampleBtn = screen.getByText("[Urgent KYC SMS]");
    fireEvent.click(sampleBtn);

    const textarea = screen.getByLabelText(
      "Message / SMS / Email Text Context:"
    ) as HTMLTextAreaElement;
    expect(textarea.value).toContain("KYC has expired");
  });

  it("renders scan evaluation results and verifies indicators are not clickable hyperlinks", async () => {
    const mockScanResult = {
      id: "123e4567-e89b-12d3-a456-426614174000",
      scan_type: "url" as const,
      raw_input: "hxxps://secure-sbi-phish[.]top/login",
      input_hash: "a".repeat(64),
      risk_score: 85,
      risk_level: "critical" as const,
      verdict: "critical_risk" as const,
      confidence: "high" as const,
      summary: "Critical risk detected. Aggressive brand impersonation identified.",
      recommendations: [
        {
          title: "Do Not Enter Credentials",
          description: "Never provide OTPs or passwords.",
          urgency: "critical",
          action_type: "credential_safety",
        },
      ],
      scan_metadata: {},
      findings: [
        {
          rule_id: "URL-HOST-BRAND-IMPERSONATION",
          category: "deception",
          severity: "high" as const,
          title: "Brand Impersonation (SBI)",
          description: "Impersonates State Bank of India.",
          evidence: {},
          score_contribution: 35,
        },
      ],
      indicators: [
        {
          indicator_type: "url" as const,
          raw_value: "https://secure-sbi-phish.top/login",
          normalized_value: "https://secure-sbi-phish.top/login",
          defanged_value: "hxxps://secure-sbi-phish[.]top/login",
          context: {},
        },
      ],
      created_at: new Date().toISOString(),
    };

    vi.spyOn(scannerApi, "scanUrl").mockResolvedValueOnce(mockScanResult);

    render(
      <AuthProvider>
        <ScannerPage />
      </AuthProvider>
    );

    const urlInput = screen.getByLabelText("Target URL to Analyze:");
    fireEvent.change(urlInput, {
      target: { value: "hxxps://secure-sbi-phish[.]top/login" },
    });

    const submitBtn = screen.getByRole("button", { name: /EXECUTE SCAN/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText("Threat Evaluation Report")).toBeDefined();
    });

    expect(screen.getByText(/85/)).toBeDefined();
    expect(screen.getAllByText(/CRITICAL RISK/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("URL-HOST-BRAND-IMPERSONATION")).toBeDefined();

    // Verify defanged value is displayed
    const indicatorCell = screen.getByText("hxxps://secure-sbi-phish[.]top/login");
    expect(indicatorCell).toBeDefined();

    // NON-NEGOTIABLE SAFETY CHECK: Verify indicator is NOT an <a> link
    expect(indicatorCell.tagName.toLowerCase()).not.toBe("a");
    expect(indicatorCell.closest("a")).toBeNull();
  });
});

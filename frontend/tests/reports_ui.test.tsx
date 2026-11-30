import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ReportsHubPage from "../src/app/reports/page";
import CitizenReportDetailPage from "../src/app/reports/[id]/page";
import AnalystTriageQueuePage from "../src/app/analyst/reports/page";
import AnalystReportDetailPage from "../src/app/analyst/reports/[id]/page";
import { AuthProvider } from "../src/context/AuthContext";
import * as api from "../src/lib/api";
import * as incidentApi from "../src/lib/incidentApi";
import { IncidentReportDetail, IncidentReportListItem } from "../src/types/incident";

// Mock next/navigation
vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
  }),
  usePathname: () => "/reports",
  useParams: () => ({ id: "mock-report-uuid-1" }),
}));

const mockCategories = [
  {
    id: "phishing" as const,
    title: "Phishing & Fake Sites",
    description: "Deceptive websites designed to steal credentials or sensitive data.",
  },
  {
    id: "sms_fraud" as const,
    title: "SMS Fraud & Smishing",
    description: "Threatening or deceptive SMS text messages.",
  },
  {
    id: "digital_arrest" as const,
    title: "Digital Arrest & Impersonation",
    description: "Fraudsters pretending to be law enforcement or customs officials.",
  },
];

const mockReportDetail: IncidentReportDetail = {
  id: "mock-report-uuid-1",
  report_reference: "VYUH-2026-X8K9M2",
  title: "Deceptive Electricity Bill Disconnection SMS",
  category: "sms_fraud",
  channel: "sms",
  status: "submitted",
  priority: "high",
  ongoing: true,
  description: "Received an SMS stating electricity will be cut off tonight. Called suspect number 9876543210 and visited hxxps://bill-update[.]live.",
  suspected_sender: "+919876543210",
  target_url: "hxxps://bill-update[.]live",
  affected_service: "State Electricity Board",
  financial_loss_occurred: false,
  estimated_loss_amount: undefined,
  currency: "INR",
  funds_recovered: false,
  account_access_affected: false,
  personal_data_exposed: false,
  report_summary: "Urgent electricity disconnection notice spoofing utility provider with fraudulent payment link.",
  redaction_status: "clean",
  reporter_user_id: "user-uuid-123",
  timezone: "Asia/Kolkata",
  submitted_at: "2026-03-30T10:00:00Z",
  updated_at: "2026-03-30T10:00:00Z",
  assigned_analyst_name: undefined,
  indicators: [
    {
      id: "ind-1",
      indicator_type: "url",
      raw_value: "https://bill-update.live",
      normalized_value: "https://bill-update.live",
      defanged_value: "hxxps://bill-update[.]live",
      source_field: "target_url",
      context_snippet: "Target URL: hxxps://bill-update[.]live",
      confidence: "high",
      created_at: "2026-03-30T10:00:00Z",
    },
    {
      id: "ind-2",
      indicator_type: "phone",
      raw_value: "+919876543210",
      normalized_value: "+919876543210",
      defanged_value: "+919876543210",
      source_field: "suspected_sender",
      context_snippet: "Suspect sender: +919876543210",
      confidence: "high",
      created_at: "2026-03-30T10:00:00Z",
    },
  ],
  timeline: [
    {
      id: "time-1",
      event_type: "submitted",
      description: "Initial incident intake via citizen portal",
      event_time: "2026-03-30T10:00:00Z",
      actor_name: "Citizen User",
    },
  ],
  notes: [
    {
      id: "note-1",
      author_id: "analyst-uuid-999",
      author_name: "Analyst Vikram",
      note_type: "internal_triage",
      content: "Domain bill-update[.]live was registered 24 hours ago. Correlates with campaign C-2026-04.",
      created_at: "2026-03-30T10:15:00Z",
      updated_at: "2026-03-30T10:15:00Z",
    },
  ],
  duplicate_candidates: [
    {
      report_id: "mock-report-uuid-2",
      report_reference: "VYUH-2026-A1B2C3",
      shared_indicators_count: 1,
      matching_signals: ["Shared target URL domain"],
      confidence: "medium",
    },
  ],
};

const mockReportListItem: IncidentReportListItem = {
  id: "mock-report-uuid-1",
  report_reference: "VYUH-2026-X8K9M2",
  title: "Deceptive Electricity Bill Disconnection SMS",
  category: "sms_fraud",
  channel: "sms",
  status: "submitted",
  priority: "high",
  ongoing: true,
  financial_loss_occurred: false,
  currency: "INR",
  indicators_count: 2,
  submitted_at: "2026-03-30T10:00:00Z",
};

describe("VYUH Phase 4 Incident Reporting & Analyst Triage Interface Tests", () => {
  beforeEach(() => {
    vi.restoreAllMocks();

    // Mock API requests for auth session
    vi.spyOn(api, "apiRequest").mockImplementation(async (endpoint: string) => {
      if (endpoint === "/api/v1/auth/me") {
        return {
          id: "analyst-uuid-999",
          email: "analyst@vyuh.local",
          display_name: "Analyst Vikram",
          role: "analyst",
          is_active: true,
          is_verified: true,
          created_at: "2026-03-30T10:00:00Z",
        };
      }
      return {} as any;
    });

    vi.spyOn(incidentApi, "fetchIncidentCategories").mockResolvedValue(mockCategories);
    vi.spyOn(incidentApi, "fetchMyReports").mockResolvedValue({
      total: 1,
      page: 1,
      page_size: 15,
      items: [mockReportListItem],
    });
    vi.spyOn(incidentApi, "fetchMyReportDetail").mockResolvedValue(mockReportDetail);
    vi.spyOn(incidentApi, "fetchAnalystQueue").mockResolvedValue({
      total: 1,
      page: 1,
      page_size: 15,
      items: [mockReportListItem],
    });
    vi.spyOn(incidentApi, "fetchAnalystReportDetail").mockResolvedValue(mockReportDetail);
  });

  describe("Citizen Incident Reporting Hub (/reports)", () => {
    it("renders the 4-step progressive disclosure reporting form with supportive language", async () => {
      render(
        <AuthProvider>
          <ReportsHubPage />
        </AuthProvider>
      );

      // Verify header and supportive advisory banner
      expect(screen.getByText("Incident Reporting & Fraud Intake Desk")).toBeDefined();
      expect(screen.getByText(/CITIZEN GUIDANCE/i)).toBeDefined();

      // Step 1: What happened?
      expect(screen.getByText(/1. Incident Fraud Category/i)).toBeDefined();
      expect(screen.getByText(/2. Short Incident Title/i)).toBeDefined();
      expect(screen.getByText(/3. Incident Narrative/i)).toBeDefined();

      // Check ongoing threat checkbox
      expect(screen.getByText(/This incident or threat is actively continuing right now/i)).toBeDefined();

      // Fill in Step 1 fields
      const titleInput = screen.getByPlaceholderText(/Received fake SBI electricity bill/i);
      fireEvent.change(titleInput, {
        target: { value: "Deceptive Electricity Bill Disconnection SMS" },
      });

      const narrativeInput = screen.getByPlaceholderText(/Describe what occurred in chronological order/i);
      fireEvent.change(narrativeInput, {
        target: { value: "Received urgent SMS demanding immediate payment to prevent power cutoff." },
      });

      // Advance to Step 2
      const continueBtn = screen.getByRole("button", { name: /continue/i });
      fireEvent.click(continueBtn);

      // Step 2 should now be visible
      await waitFor(() => {
        expect(screen.getByText("STEP 2 OF 4")).toBeDefined();
        expect(screen.getByText(/Communication Vector \/ Channel/i)).toBeDefined();
        expect(screen.getByText(/Suspected Sender \/ Caller ID/i)).toBeDefined();
      });

      // Advance to Step 3
      const step2Continue = screen.getByRole("button", { name: /continue/i });
      fireEvent.click(step2Continue);

      // Step 3 should now be visible
      await waitFor(() => {
        expect(screen.getByText("STEP 3 OF 4")).toBeDefined();
        expect(screen.getByText(/Direct financial loss occurred during this incident/i)).toBeDefined();
      });

      // Advance to Step 4: Review
      const step3Continue = screen.getByRole("button", { name: /continue/i });
      fireEvent.click(step3Continue);

      // Step 4 review
      await waitFor(() => {
        expect(screen.getByText("STEP 4 OF 4")).toBeDefined();
        expect(screen.getByText("DATA MINIMIZATION & SECRET SANITIZATION:")).toBeDefined();
        expect(screen.getByText("CONFIRM & SUBMIT REPORT")).toBeDefined();
      });
    });

    it("allows switching between reporting form and history tab", async () => {
      render(
        <AuthProvider>
          <ReportsHubPage />
        </AuthProvider>
      );

      // Wait for auth to resolve so history button appears
      const historyTab = await screen.findByRole("button", { name: /MY REPORTS/i });
      fireEvent.click(historyTab);

      await waitFor(() => {
        expect(screen.getByText("VYUH-2026-X8K9M2")).toBeDefined();
      });
    });
  });

  describe("Citizen Report Detail View (/reports/[id])", () => {
    it("renders incident report details and ensures indicators are NOT clickable hyperlinks", async () => {
      render(
        <AuthProvider>
          <CitizenReportDetailPage />
        </AuthProvider>
      );

      await waitFor(() => {
        expect(screen.getByText("VYUH-2026-X8K9M2")).toBeDefined();
      });

      // Verify title
      expect(screen.getByText("Deceptive Electricity Bill Disconnection SMS")).toBeDefined();

      // Check extracted indicators are present
      expect(screen.getByText("hxxps://bill-update[.]live")).toBeDefined();
      expect(screen.getAllByText("+919876543210").length).toBeGreaterThanOrEqual(1);

      // Crucial security test: Indicators must NEVER be rendered as clickable anchor tags (<a>)
      const anchorTags = document.querySelectorAll("a");
      anchorTags.forEach((anchor) => {
        expect(anchor.href).not.toContain("bill-update.live");
        expect(anchor.textContent).not.toContain("hxxps://bill-update[.]live");
      });

      // Verify privacy assurance: internal analyst notes must NOT be rendered in citizen view
      expect(screen.queryByText(/Correlates with campaign C-2026-04/i)).toBeNull();
    });
  });

  describe("Analyst Triage Queue View (/analyst/reports)", () => {
    it("renders the operational queue table with status badges and indicators count", async () => {
      render(
        <AuthProvider>
          <AnalystTriageQueuePage />
        </AuthProvider>
      );

      await waitFor(() => {
        expect(screen.getAllByText("Analyst Triage Queue").length).toBeGreaterThan(0);
      });

      // Verify triage table columns and item
      expect(screen.getByText("VYUH-2026-X8K9M2")).toBeDefined();
      expect(screen.getByText("SUBMITTED")).toBeDefined();
      expect(screen.getByText("HIGH")).toBeDefined();
      expect(screen.getByText("ACTIVE")).toBeDefined();
      expect(screen.getAllByRole("link", { name: /triage/i }).length).toBeGreaterThanOrEqual(1);
    });
  });

  describe("Analyst Report Detail Station (/analyst/reports/[id])", () => {
    it("renders dossier, indicators, candidate duplicates, and internal notes", async () => {
      render(
        <AuthProvider>
          <AnalystReportDetailPage />
        </AuthProvider>
      );

      await waitFor(() => {
        expect(screen.getByText("VYUH-2026-X8K9M2")).toBeDefined();
      });

      // Candidate duplicate correlation
      expect(screen.getByText("Candidate Duplicate Reports (1)")).toBeDefined();
      expect(screen.getByText("VYUH-2026-A1B2C3")).toBeDefined();
      expect(screen.getByText("1 shared indicator")).toBeDefined();

      // Lifecycle actions and audit
      expect(screen.getByText("Lifecycle Governance")).toBeDefined();
      expect(screen.getByText("Priority Override")).toBeDefined();
      expect(screen.getByText("Internal Analyst Notes (1)")).toBeDefined();

      // Check existing internal note
      expect(screen.getByText(/Correlates with campaign C-2026-04/i)).toBeDefined();
    });

    it("enforces audit rationale when transitioning report status", async () => {
      const updateStatusSpy = vi.spyOn(incidentApi, "updateReportStatus").mockResolvedValue({
        ...mockReportDetail,
        status: "triage",
      });

      render(
        <AuthProvider>
          <AnalystReportDetailPage />
        </AuthProvider>
      );

      await waitFor(() => {
        expect(screen.getByText("VYUH-2026-X8K9M2")).toBeDefined();
      });

      // Change status to triage
      const statusSelect = screen.getByLabelText("TARGET STATUS");
      fireEvent.change(statusSelect, { target: { value: "triage" } });

      // Provide mandatory rationale
      const rationaleInput = screen.getByLabelText("AUDIT RATIONALE (MANDATORY)");
      fireEvent.change(rationaleInput, {
        target: { value: "Initial intake verified; initiating indicator extraction review" },
      });

      // Click apply
      const applyBtn = screen.getByText("APPLY STATUS TRANSITION");
      fireEvent.click(applyBtn);

      await waitFor(() => {
        expect(updateStatusSpy).toHaveBeenCalledWith(
          "mock-report-uuid-1",
          "triage",
          "Initial intake verified; initiating indicator extraction review"
        );
      });
    });
  });
});

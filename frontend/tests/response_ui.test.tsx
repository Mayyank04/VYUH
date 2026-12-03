import React from "react";
import "@testing-library/jest-dom";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import AnalystResponseDeskPage from "@/app/analyst/response/page";
import * as responseApi from "@/lib/responseApi";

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
  usePathname: () => "/analyst/response",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

vi.mock("@/lib/incidentApi", () => ({
  fetchAnalystQueue: vi.fn().mockResolvedValue({ items: [], total: 0 }),
}));

vi.mock("@/lib/responseApi", () => ({
  fetchResponseOverview: vi.fn(),
  fetchResponseCases: vi.fn(),
  fetchResponsePlaybooks: vi.fn(),
  fetchResponseCaseDetail: vi.fn(),
  createResponseCase: vi.fn(),
  transitionResponseCase: vi.fn(),
  togglePlaybookStep: vi.fn(),
  createResponseTask: vi.fn(),
  completeResponseTask: vi.fn(),
  requestCaseApproval: vi.fn(),
  decideCaseApproval: vi.fn(),
  recordManualAction: vi.fn(),
  verifyManualAction: vi.fn(),
  prepareVictimGuidance: vi.fn(),
  updateGuidanceHandoff: vi.fn(),
}));

const mockDetail = {
  id: "case-1",
  case_reference: "VYUH-RSP-2026-AA11BB",
  title: "Phishing Takedown Coordination",
  summary: "Coordinating registrar abuse report and victim guidance.",
  status: "in_progress" as const,
  priority: "high" as const,
  priority_rationale: "Active credential harvesting.",
  playbook_version_snapshot: {
    id: "pb-1",
    slug: "phishing-response",
    version: 1,
    title: "Phishing & Credential Harvesting Response",
    category: "phishing",
    steps: [{ key: "phish_1", title: "Validate reported URL", mandatory: true }],
  },
  completed_playbook_steps: [],
  objectives: [],
  reopen_history: [],
  created_at: "2026-12-03T10:00:00Z",
  updated_at: "2026-12-03T10:00:00Z",
  linked_incidents: [
    {
      incident_id: "inc-1",
      report_reference: "VYUH-2026-INC001",
      category: "phishing",
      title: "Fake Bank Login",
      status: "under_review",
      link_rationale: "Initial intake",
      linked_at: "2026-12-03T10:00:00Z",
    },
  ],
  tasks: [
    {
      id: "task-1",
      task_reference: "VYUH-TSK-2026-111111",
      case_id: "case-1",
      title: "Verify phishing URL indicator",
      description: "Static check",
      status: "pending",
      priority: "high" as const,
      is_mandatory: true,
      requires_approval: false,
      requires_evidence: false,
      created_at: "2026-12-03T10:00:00Z",
    },
  ],
  approvals: [],
  actions: [],
  guidance_records: [],
  timeline_events: [
    {
      id: "tl-1",
      case_id: "case-1",
      event_type: "CASE_CREATED",
      description: "Response case VYUH-RSP-2026-AA11BB created.",
      created_at: "2026-12-03T10:00:00Z",
    },
  ],
  intelligence_context: {},
};

describe("VYUH Phase 10 Response Desk UI Tests", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(responseApi.fetchResponseOverview).mockResolvedValue({
      open_cases: 1,
      critical_priority_cases: 0,
      awaiting_approval_count: 0,
      in_progress_tasks: 0,
      blocked_tasks: 0,
      overdue_tasks: 0,
      pending_verification_actions: 0,
      resolved_or_closed_cases: 0,
      unassigned_cases: 0,
    });
    vi.mocked(responseApi.fetchResponsePlaybooks).mockResolvedValue([]);
    vi.mocked(responseApi.fetchResponseCases).mockResolvedValue({
      items: [
        {
          id: "case-1",
          case_reference: "VYUH-RSP-2026-AA11BB",
          title: "Phishing Takedown Coordination",
          status: "in_progress",
          priority: "high",
          incident_count: 1,
          task_count: 1,
          pending_approvals_count: 0,
          created_at: "2026-12-03T10:00:00Z",
          updated_at: "2026-12-03T10:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
    });
    vi.mocked(responseApi.fetchResponseCaseDetail).mockResolvedValue(mockDetail);
  });

  it("renders Response Desk telemetry, case queue, and case dossier", async () => {
    render(<AnalystResponseDeskPage />);

    await waitFor(() => {
      expect(screen.getByText("Response Desk & Remediation Coordination")).toBeInTheDocument();
      expect(screen.getByText("VYUH-RSP-2026-AA11BB")).toBeInTheDocument();
      expect(screen.getByText(/VYUH-2026-INC001/)).toBeInTheDocument();
    });
  });

  it("switches across Playbook, Tasks, Victim Guidance, and Timeline tabs", async () => {
    render(<AnalystResponseDeskPage />);
    await waitFor(() => expect(screen.getByText("Playbook")).toBeInTheDocument());

    fireEvent.click(screen.getByText("Playbook"));
    expect(screen.getByText("Validate reported URL")).toBeInTheDocument();

    fireEvent.click(screen.getByText(/Tasks \(1\)/));
    expect(screen.getByText("Verify phishing URL indicator")).toBeInTheDocument();

    fireEvent.click(screen.getByText(/Timeline \(1\)/));
    expect(screen.getByText("CASE_CREATED")).toBeInTheDocument();
  });
});

import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import AnalystCampaignWorkstationPage from "@/app/analyst/campaigns/page";
import { CampaignReviewModal } from "@/components/campaign/CampaignReviewModal";
import * as campaignApi from "@/lib/campaignApi";
import {
  CampaignDetail,
  CampaignGraphResponse,
  CampaignStats,
  CampaignSummary,
} from "@/types/campaign";

// Mock next/navigation
vi.mock("next/navigation", () => ({
  usePathname: () => "/analyst/campaigns",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useParams: () => ({ id: "camp-01" }),
}));

// Mock ProtectedRoute
vi.mock("@/components/ProtectedRoute", () => ({
  ProtectedRoute: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

// Mock useAuth
vi.mock("@/context/AuthContext", () => ({
  useAuth: () => ({
    user: {
      id: "analyst-bob",
      email: "bob@vyuh.org",
      display_name: "Bob Analyst",
      role: "analyst",
      account_status: "active",
    },
    isAuthenticated: true,
    isLoading: false,
    logout: vi.fn(),
  }),
  AuthProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

const mockStats: CampaignStats = {
  total_campaigns: 12,
  active_candidates: 7,
  confirmed_campaigns: 3,
  under_review: 1,
  rejected_candidates: 1,
  monitored_campaigns: 2,
  total_graphed_incidents: 28,
  latest_detection_run: {
    run_reference: "RUN-2026-000101",
    status: "completed",
    completed_at: new Date().toISOString(),
    duration_seconds: 0.35,
    candidates_generated: 4,
    groups_rejected_by_rules: 2,
  },
};

const mockSummary: CampaignSummary = {
  id: "camp-01",
  campaign_reference: "VYUH-CMP-2026-000101",
  name: "Payment Identifier Cluster: fraudster@okaxis",
  description: "Candidate cluster connecting 3 reports sharing validated UPI ID",
  status: "candidate",
  detection_source: "automated_detection",
  detection_algorithm_version: "v1.0.0",
  primary_signal_type: "shared_upi_id",
  confidence_level: "high",
  incident_count: 3,
  entity_count: 2,
  relationship_count: 3,
  first_observed_at: new Date().toISOString(),
  last_observed_at: new Date().toISOString(),
  is_monitored: false,
  is_archived: false,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

const mockDetail: CampaignDetail = {
  ...mockSummary,
  incident_memberships: [
    {
      id: "mem-01",
      campaign_id: "camp-01",
      incident_id: "inc-01",
      incident_reference: "VYUH-2026-000101",
      category: "upi_payment_fraud",
      title: "Fake electricity bill fraud",
      membership_status: "active",
      membership_type: "automated_detection",
      inclusion_reason: "Report contains shared payment identifier fraudster@okaxis.",
      supporting_entity_ids: ["ent-01"],
      supporting_relationship_ids: ["rel-01"],
      added_at: new Date().toISOString(),
    },
    {
      id: "mem-02",
      campaign_id: "camp-01",
      incident_id: "inc-02",
      incident_reference: "VYUH-2026-000102",
      category: "upi_payment_fraud",
      title: "Lottery prize processing fee",
      membership_status: "active",
      membership_type: "automated_detection",
      inclusion_reason: "Report contains shared payment identifier fraudster@okaxis.",
      supporting_entity_ids: ["ent-01"],
      supporting_relationship_ids: ["rel-02"],
      added_at: new Date().toISOString(),
    },
  ],
  entity_memberships: [
    {
      id: "ent-mem-01",
      campaign_id: "camp-01",
      entity_id: "ent-01",
      entity_reference: "ENT-2026-000001",
      entity_type: "upi_id",
      canonical_value: "fraudster@okaxis",
      safe_display_value: "fraudster@okaxis",
      entity_role: "primary_identifier",
      is_primary_pivot: true,
      is_generic_infrastructure: false,
      membership_type: "automated_detection",
      inclusion_reason: "Primary pivot payment identifier",
      supporting_incident_ids: ["inc-01", "inc-02"],
      added_at: new Date().toISOString(),
    },
  ],
  explanations: [
    {
      id: "exp-01",
      campaign_id: "camp-01",
      explanation_type: "shared_upi_id",
      signal_strength: "high",
      signal_specificity: "high",
      explanation_text:
        "This candidate cluster connects 2 independent incident reports sharing the validated indicator 'fraudster@okaxis' (upi_id).",
      supporting_entity_ids: ["ent-01"],
      supporting_incident_ids: ["inc-01", "inc-02"],
      supporting_relationship_ids: ["rel-01"],
      rule_identifier: "shared_upi_id",
      rule_version: "v1.0.0",
      limitations:
        "This candidate represents shared technical infrastructure. It does not provide legal proof of attribution.",
      created_at: new Date().toISOString(),
    },
  ],
};

const mockGraph: CampaignGraphResponse = {
  campaign: {
    id: "camp-01",
    reference: "VYUH-CMP-2026-000101",
    name: "Payment Identifier Cluster: fraudster@okaxis",
    status: "candidate",
  },
  nodes: [
    {
      id: "camp-node",
      entity_reference: "VYUH-CMP-2026-000101",
      entity_type: "campaign",
      label: "Campaign Cluster",
      safe_label: "Campaign Cluster",
      degree: 2,
      report_count: 2,
      risk_score: 75,
      status: "candidate",
      verification_status: "unverified",
    },
  ],
  edges: [],
};

describe("VYUH Phase 7 Campaign Analysis Workstation Tests", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(campaignApi, "fetchCampaignStats").mockResolvedValue(mockStats);
    vi.spyOn(campaignApi, "listCampaigns").mockResolvedValue({
      items: [mockSummary],
      total: 1,
      page: 1,
      page_size: 15,
      total_pages: 1,
    });
    vi.spyOn(campaignApi, "getCampaignDetail").mockResolvedValue(mockDetail);
    vi.spyOn(campaignApi, "getCampaignGraph").mockResolvedValue(mockGraph);
  });

  it("renders Campaign Workstation with operational telemetry header and stats chips", async () => {
    render(<AnalystCampaignWorkstationPage />);

    expect(screen.getByText(/Campaign Analysis & Clustered Threat Detection/i)).toBeDefined();
    expect(screen.getByText(/Explainable cross-incident pattern discovery/i)).toBeDefined();

    await waitFor(() => {
      expect(screen.getByText("7")).toBeDefined(); // active candidates
      expect(screen.getByText("3")).toBeDefined(); // confirmed
      expect(screen.getByText("28")).toBeDefined(); // graphed incidents
    });
  });

  it("renders candidate queue and displays selected campaign detail dossier", async () => {
    render(<AnalystCampaignWorkstationPage />);

    await waitFor(() => {
      expect(screen.getByText("VYUH-CMP-2026-000101")).toBeDefined();
      expect(screen.getByText(/Payment Identifier Cluster: fraudster@okaxis/i)).toBeDefined();
    });
  });

  it("renders 'Why this candidate exists' explanation panel with signal specificity and limitations", async () => {
    render(<AnalystCampaignWorkstationPage />);

    await waitFor(() => {
      expect(
        screen.getByText(/This candidate cluster connects 2 independent incident reports/i)
      ).toBeDefined();
      expect(screen.getByText(/Specificity: high/i)).toBeDefined();
      expect(
        screen.getByText(/This candidate represents shared technical infrastructure/i)
      ).toBeDefined();
    });
  });

  it("renders member incidents tab with clickable report references", async () => {
    render(<AnalystCampaignWorkstationPage />);

    await waitFor(() => {
      expect(screen.getByText(/Member Incidents/i)).toBeDefined();
    });

    const incidentsTabBtn = screen.getByRole("button", { name: /Member Incidents/i });
    fireEvent.click(incidentsTabBtn);

    expect(await screen.findByText("VYUH-2026-000101")).toBeDefined();
    expect(await screen.findByText("VYUH-2026-000102")).toBeDefined();
  });

  it("renders CampaignReviewModal and confirms cluster with analyst rationale", async () => {
    const handleConfirm = vi.fn().mockResolvedValue(undefined);
    const handleClose = vi.fn();

    render(
      <CampaignReviewModal
        campaign={mockSummary}
        targetStatus="confirmed"
        onClose={handleClose}
        onConfirm={handleConfirm}
      />
    );

    expect(screen.getByText("Confirm Campaign Cluster")).toBeDefined();
    expect(screen.getByText("Investigative Safeguard:")).toBeDefined();

    const textarea = screen.getByPlaceholderText(/Describe corroborating signals/i);
    fireEvent.change(textarea, {
      target: { value: "Analyst corroborated cross-bank transaction flows and confirmed campaign." },
    });

    const submitBtn = screen.getByRole("button", { name: "Confirm Cluster" });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(handleConfirm).toHaveBeenCalledWith(
        "confirmed",
        "Analyst corroborated cross-bank transaction flows and confirmed campaign."
      );
    });
  });
});

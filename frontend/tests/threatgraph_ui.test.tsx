import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ThreatGraphWorkstationPage from "@/app/analyst/threatgraph/page";
import { ThreatGraphCanvas } from "@/components/threatgraph/ThreatGraphCanvas";
import { EntityDetailPanel } from "@/components/threatgraph/EntityDetailPanel";
import { RelationshipDetailPanel } from "@/components/threatgraph/RelationshipDetailPanel";
import * as threatgraphApi from "@/lib/threatgraphApi";
import {
  GraphEdge,
  GraphEntityDetailResponse,
  GraphNode,
  ThreatGraphCanvasResponse,
  ThreatGraphStats,
} from "@/types/threatgraph";

// Mock next/navigation
vi.mock("next/navigation", () => ({
  usePathname: () => "/analyst/threatgraph",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useParams: () => ({ id: "entity-01" }),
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

const mockNodes: GraphNode[] = [
  {
    id: "node-1",
    entity_reference: "ENT-2026-000001",
    entity_type: "domain",
    label: "malicious-phish.com",
    safe_label: "malicious-phish[.]com",
    degree: 3,
    report_count: 2,
    risk_score: 85,
    status: "active",
    verification_status: "analyst_verified",
    first_seen: new Date().toISOString(),
    last_seen: new Date().toISOString(),
  },
  {
    id: "node-2",
    entity_reference: "ENT-2026-000002",
    entity_type: "ipv4",
    label: "198.51.100.42",
    safe_label: "198.51.100.42",
    degree: 2,
    report_count: 1,
    risk_score: 70,
    status: "active",
    verification_status: "automated_extraction",
    first_seen: new Date().toISOString(),
    last_seen: new Date().toISOString(),
  },
];

const mockEdges: GraphEdge[] = [
  {
    id: "edge-1",
    relationship_reference: "REL-2026-000001",
    source: "node-1",
    target: "node-2",
    relationship_type: "uses_ip",
    label: "Uses Ip",
    confidence: "high",
    confidence_explanation: "Domain malicious-phish.com resolves to IP 198.51.100.42 via DNS A record.",
    is_dismissed: false,
    analyst_reviewed_state: "confirmed",
    report_count: 1,
  },
];

const mockCanvasResponse: ThreatGraphCanvasResponse = {
  nodes: mockNodes,
  edges: mockEdges,
  metadata: {
    total_nodes: 2,
    total_edges: 1,
    depth: 1,
  },
};

const mockStats: ThreatGraphStats = {
  total_entities: 142,
  total_relationships: 289,
  total_observations: 512,
  active_incidents_graphed: 48,
  entity_type_breakdown: { domain: 40, ipv4: 50, phone: 25, url: 27 },
  relationship_type_breakdown: { uses_ip: 80, observed_in_report: 120 },
  top_shared_entities: [
    {
      reference: "ENT-2026-000001",
      type: "domain",
      safe_label: "malicious-phish[.]com",
      report_count: 5,
      observation_count: 12,
    },
  ],
};

const mockEntityDetail: GraphEntityDetailResponse = {
  ...mockNodes[0],
  canonical_value: "malicious-phish.com",
  safe_display_value: "malicious-phish[.]com",
  normalized_key: "malicious-phish.com",
  observation_count: 12,
  scanner_count: 2,
  evidence_count: 1,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  observations: [
    {
      id: "obs-1",
      entity_id: "node-1",
      source_type: "incident_report",
      source_record_id: "VYUH-2026-000101",
      source_field: "target_url",
      extracted_context: "Observed in fake banking SMS",
      extraction_method: "deterministic",
      extraction_confidence: "high",
      observation_time: new Date().toISOString(),
      analyst_review_status: "confirmed",
      created_at: new Date().toISOString(),
    },
  ],
  connected_incident_references: ["VYUH-2026-000101", "VYUH-2026-000102"],
  degree: 3,
};

describe("VYUH Phase 6 ThreatGraph Intelligence Canvas Tests", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(threatgraphApi, "fetchThreatGraphCanvas").mockResolvedValue(mockCanvasResponse);
    vi.spyOn(threatgraphApi, "fetchThreatGraphStats").mockResolvedValue(mockStats);
    vi.spyOn(threatgraphApi, "fetchEntityDetail").mockResolvedValue(mockEntityDetail);
    vi.spyOn(threatgraphApi, "listEntities").mockResolvedValue({
      items: [mockEntityDetail],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
  });

  it("renders ThreatGraph Workstation with operational telemetry header and stats chips", async () => {
    render(<ThreatGraphWorkstationPage />);

    expect(screen.getByText(/ThreatGraph Intelligence Canvas/i)).toBeDefined();
    expect(screen.getByText(/Cross-incident entity correlation and explainable link analysis/i)).toBeDefined();

    await waitFor(() => {
      expect(screen.getByText("142")).toBeDefined(); // total entities
      expect(screen.getByText("289")).toBeDefined(); // total links
      expect(screen.getByText("48")).toBeDefined(); // reports graphed
    });
  });

  it("renders Canvas with interactive nodes and responds to selection by opening EntityDetailPanel", async () => {
    const handleSelectNode = vi.fn();
    const handleSelectEdge = vi.fn();

    render(
      <ThreatGraphCanvas
        nodes={mockNodes}
        edges={mockEdges}
        onSelectNode={handleSelectNode}
        onSelectEdge={handleSelectEdge}
      />
    );

    // Verify nodes are rendered
    expect(screen.getByText(/malicious-phish/i)).toBeDefined();
    expect(screen.getByText("198.51.100.42")).toBeDefined();

    // Click on node
    const nodeText = screen.getByText(/malicious-phish/i);
    fireEvent.click(nodeText);
    expect(handleSelectNode).toHaveBeenCalledWith(mockNodes[0]);
  });

  it("renders Entity Detail Panel with dossier, verification, and connected incidents", async () => {
    render(
      <EntityDetailPanel
        node={mockNodes[0]}
        onClose={vi.fn()}
        onExpand={vi.fn()}
        onOpenMergeModal={vi.fn()}
        onOpenPathModal={vi.fn()}
      />
    );

    expect(screen.getByText("ENT-2026-000001")).toBeDefined();
    expect(screen.getByText("malicious-phish[.]com")).toBeDefined();

    // Verify connected incidents appear
    await waitFor(() => {
      expect(screen.getByText("VYUH-2026-000101")).toBeDefined();
      expect(screen.getByText("VYUH-2026-000102")).toBeDefined();
    });
  });

  it("renders Relationship Detail Panel with explainable reasoning", () => {
    render(
      <RelationshipDetailPanel
        edge={mockEdges[0]}
        onClose={vi.fn()}
      />
    );

    expect(screen.getByText("REL-2026-000001")).toBeDefined();
    expect(screen.getByText(/Explainable Reasoning/i)).toBeDefined();
    expect(screen.getByText(/Domain malicious-phish.com resolves to IP/i)).toBeDefined();
    expect(screen.getByText(/Confirm Link/i)).toBeDefined();
    expect(screen.getByText(/Dismiss False Link/i)).toBeDefined();
  });

  it("allows switching to Accessible Entity Directory tab and displays tabular data", async () => {
    render(<ThreatGraphWorkstationPage />);

    await waitFor(() => {
      expect(screen.getByText("142")).toBeDefined();
    });

    const directoryBtn = screen.getByRole("button", { name: /Directory/i });
    fireEvent.click(directoryBtn);

    expect(await screen.findByText(/Canonical Threat Entity Directory/i)).toBeDefined();
    expect(await screen.findByText("ENT-2026-000001")).toBeDefined();
    expect(await screen.findByText("malicious-phish[.]com")).toBeDefined();
  });
});

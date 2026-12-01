import React from "react";
import "@testing-library/jest-dom";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { RiskDossierPanel } from "@/components/risk/RiskDossierPanel";
import AnalystRiskWorkstationPage from "@/app/analyst/risk/page";
import * as riskApi from "@/lib/riskApi";
import type { RiskAssessmentResponse } from "@/types/risk";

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
  usePathname: () => "/analyst/risk",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

vi.mock("@/lib/riskApi", () => ({
  fetchSubjectRisk: vi.fn(),
  reassessSubjectRisk: vi.fn(),
  fetchRiskHistory: vi.fn(),
  fetchRiskOverrides: vi.fn(),
  overrideRiskAssessment: vi.fn(),
  restoreRiskAssessment: vi.fn(),
  fetchRiskTelemetry: vi.fn(),
  fetchRiskMethodology: vi.fn(),
  fetchRiskAssessments: vi.fn(),
  reconcileRiskAssessments: vi.fn(),
}));

const mockAssessment: RiskAssessmentResponse = {
  id: "risk-1",
  assessment_reference: "VYUH-RSK-2026-AB12CD",
  subject_type: "incident",
  subject_id: "inc-1",
  subject_reference: "VYUH-2026-INC001",
  engine_version: "v1.0.0",
  input_fingerprint: "abc123",
  threat_severity_score: 72,
  exposure_score: 40,
  impact_score: 55,
  corroboration_score: 65,
  composite_score: 61,
  risk_band: "high",
  effective_risk_band: "high",
  confidence_score: 0.8,
  confidence_level: "high",
  urgency_score: 75,
  urgency_level: "critical",
  summary: "Incident VYUH-2026-INC001 assessed at 61/100 (HIGH).",
  limitations_text: "Deterministic risk scores reflect structured triage priority only.",
  contributing_signals: [
    {
      signal_name: "verified_forensic_evidence",
      source_module: "evidence_vault",
      source_reference: "VYUH-2026-INC001",
      signal_value: "1 verified artifact(s)",
      contribution: 25,
      direction: "increases_risk",
      evidence_status: "verified",
      confidence: 0.95,
      explanation: "SHA-256 verified evidence artifacts corroborate this incident.",
    },
  ],
  mitigating_signals: [
    {
      signal_name: "generic_infrastructure_excluded",
      source_module: "campaign_rules",
      source_reference: "VYUH-2026-INC001",
      signal_value: "1 generic IOC(s)",
      contribution: 0,
      direction: "excluded_weak_signal",
      evidence_status: "observed",
      confidence: 0.95,
      explanation: "Generic shared infrastructure excluded from exposure.",
    },
  ],
  missing_information: ["No confirmed financial loss reported."],
  calculation_trace: { engine_version: "v1.0.0", clamped_composite: 61 },
  is_stale: false,
  stale_reason: null,
  override_state: {
    is_overridden: false,
    is_disputed: false,
    override_risk_band: null,
    override_reason: null,
    override_by_id: null,
    override_at: null,
  },
  assessed_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
};

describe("VYUH Phase 8 Risk Engine UI Tests", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(riskApi.fetchSubjectRisk).mockResolvedValue(mockAssessment);
    vi.mocked(riskApi.fetchRiskHistory).mockResolvedValue([
      {
        id: "h-1",
        assessment_id: "risk-1",
        engine_version: "v1.0.0",
        composite_score: 61,
        risk_band: "high",
        urgency_level: "critical",
        confidence_score: 0.8,
        previous_score: null,
        score_delta: 61,
        trigger_reason: "incident_created",
        change_explanation: "Initial risk assessment (HIGH, 61/100).",
        snapshot_metadata: {},
        created_at: "2026-12-01T10:00:00Z",
      },
    ]);
    vi.mocked(riskApi.fetchRiskOverrides).mockResolvedValue([]);
  });

  it("renders RiskDossierPanel with Engine Assessment, dimensions, signals, and missing info", async () => {
    render(<RiskDossierPanel subjectType="incident" subjectId="inc-1" />);

    await waitFor(() => {
      expect(screen.getByText("ENGINE ASSESSMENT")).toBeInTheDocument();
      expect(screen.getByText("61")).toBeInTheDocument();
      expect(screen.getByText("[high]")).toBeInTheDocument();
      expect(screen.getByText("verified_forensic_evidence")).toBeInTheDocument();
      expect(screen.getByText("generic_infrastructure_excluded")).toBeInTheDocument();
      expect(screen.getByText("No confirmed financial loss reported.")).toBeInTheDocument();
    });
  });

  it("switches to Calculation Trace and History tabs cleanly", async () => {
    render(<RiskDossierPanel subjectType="incident" subjectId="inc-1" />);
    await waitFor(() => expect(screen.getByText("Calculation Trace")).toBeInTheDocument());

    fireEvent.click(screen.getByText("Calculation Trace"));
    expect(screen.getByText(/"clamped_composite": 61/)).toBeInTheDocument();

    fireEvent.click(screen.getByText(/History \(1\)/));
    expect(screen.getByText(/Initial risk assessment/)).toBeInTheDocument();
  });

  it("enforces rationale validation and submits analyst override without mutating engine score", async () => {
    const overriddenResponse: RiskAssessmentResponse = {
      ...mockAssessment,
      effective_risk_band: "critical",
      override_state: {
        is_overridden: true,
        is_disputed: false,
        override_risk_band: "critical",
        override_reason: "Active banking credential harvest confirmed by SOC.",
        override_by_id: "analyst-1",
        override_at: "2026-12-01T10:30:00Z",
      },
    };
    vi.mocked(riskApi.overrideRiskAssessment).mockResolvedValue(overriddenResponse);

    render(<RiskDossierPanel subjectType="incident" subjectId="inc-1" />);
    await waitFor(() => expect(screen.getByText("Override")).toBeInTheDocument());

    fireEvent.click(screen.getByText("Override"));
    const input = screen.getByPlaceholderText(/Explain why analyst judgment differs/);
    fireEvent.change(input, { target: { value: "short" } });
    fireEvent.click(screen.getByText("Confirm Override"));
    expect(screen.getByText(/at least 10 characters/i)).toBeInTheDocument();

    fireEvent.change(input, {
      target: { value: "Active banking credential harvest confirmed by SOC." },
    });
    fireEvent.click(screen.getByText("Confirm Override"));

    await waitFor(() => {
      expect(riskApi.overrideRiskAssessment).toHaveBeenCalledTimes(1);
      expect(screen.getByText(/ANALYST OVERRIDE ACTIVE: \[critical\]/)).toBeInTheDocument();
    });
  });

  it("renders AnalystRiskWorkstationPage with telemetry strip and queue", async () => {
    vi.mocked(riskApi.fetchRiskTelemetry).mockResolvedValue({
      engine_version: "v1.0.0",
      total_incidents: 5,
      assessed_incidents: 4,
      coverage_percentage: 80.0,
      band_distribution: { critical: 1, high: 2, moderate: 1, low: 0, informational: 0 },
      critical_and_high_count: 3,
      high_urgency_count: 2,
      overridden_count: 0,
      disputed_count: 0,
      stale_count: 0,
      recent_score_changes_count: 1,
    });
    vi.mocked(riskApi.fetchRiskMethodology).mockResolvedValue({
      engine_version: "v1.0.0",
      weights: { threat_severity: 0.4, impact: 0.25, exposure: 0.2, corroboration: 0.15 },
      risk_bands: [],
      safeguards: ["Uncorroborated incidents capped at 59."],
      limitations: "Local triage only.",
    });
    vi.mocked(riskApi.fetchRiskAssessments).mockResolvedValue({
      items: [
        {
          id: "risk-1",
          assessment_reference: "VYUH-RSK-2026-AB12CD",
          subject_type: "incident",
          subject_id: "inc-1",
          subject_reference: "VYUH-2026-INC001",
          composite_score: 61,
          risk_band: "high",
          effective_risk_band: "high",
          urgency_level: "critical",
          urgency_score: 75,
          confidence_level: "high",
          confidence_score: 0.8,
          is_stale: false,
          is_overridden: false,
          is_disputed: false,
          assessed_at: "2026-12-01T10:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 50,
    });

    render(<AnalystRiskWorkstationPage />);

    await waitFor(() => {
      expect(screen.getByText("Risk Intelligence & Composite Scoring")).toBeInTheDocument();
      expect(screen.getByText(/4 \/ 5/)).toBeInTheDocument();
      expect(screen.getByText("VYUH-2026-INC001")).toBeInTheDocument();
    });
  });
});

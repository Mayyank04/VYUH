import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { CitizenEvidenceSection } from "@/components/evidence/CitizenEvidenceSection";
import { AnalystEvidenceSection } from "@/components/evidence/AnalystEvidenceSection";
import AnalystEvidenceInventoryPage from "@/app/analyst/evidence/page";
import * as evidenceApi from "@/lib/evidenceApi";
import {
  CustodyChainVerificationResult,
  EvidenceItem,
  EvidenceItemDetail,
  EvidenceListResponse,
  EvidenceVerificationResult,
} from "@/types/evidence";

// Mock next/navigation
vi.mock("next/navigation", () => ({
  usePathname: () => "/analyst/evidence",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useParams: () => ({ id: "11111111-2222-3333-4444-555555555555" }),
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

// Mock clipboard
Object.assign(navigator, {
  clipboard: {
    writeText: vi.fn(),
  },
});

const mockEvidenceItem: EvidenceItem = {
  id: "ee001122-3344-5566-7788-99aabbccddee",
  evidence_reference: "EV-2026-000001",
  incident_id: "11111111-2222-3333-4444-555555555555",
  uploader_id: "user-alice",
  uploader_role: "citizen",
  original_filename: "phishing_sms_screenshot.png",
  file_extension: ".png",
  detected_mime_type: "image/png",
  file_size_bytes: 245760,
  sha256_hash: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  is_encrypted: true,
  encryption_algorithm: "AES-256-GCM",
  evidence_category: "screenshot",
  description: "Screenshot of fake SBI KYC message",
  source_description: "Captured directly from device screen",
  collection_method: "user_upload",
  status: "preserved",
  integrity_status: "verified",
  last_verified_at: "2026-11-30T10:00:00Z",
  redaction_state: "original",
  flagged: false,
  flag_reason: null,
  deletion_requested: false,
  deletion_request_reason: null,
  deletion_requested_at: null,
  created_at: "2026-11-30T10:00:00Z",
  updated_at: "2026-11-30T10:00:00Z",
};

const mockEvidenceDetail: EvidenceItemDetail = {
  ...mockEvidenceItem,
  incident_reference: "VYUH-2026-000001",
  preview_supported: true,
  custody_events: [
    {
      id: "evt-01",
      evidence_id: mockEvidenceItem.id,
      actor_id: "user-alice",
      actor_role: "citizen",
      action: "uploaded",
      event_time: "2026-11-30T10:00:00Z",
      reason: "Initial evidence preservation",
      previous_event_hash: "0000000000000000000000000000000000000000000000000000000000000000",
      event_hash: "1111111111111111111111111111111111111111111111111111111111111111",
      sequence_number: 1,
      details: null,
    },
    {
      id: "evt-02",
      evidence_id: mockEvidenceItem.id,
      actor_id: "analyst-bob",
      actor_role: "analyst",
      action: "verification_completed",
      event_time: "2026-11-30T10:05:00Z",
      reason: "Cryptographic hash check",
      previous_event_hash: "1111111111111111111111111111111111111111111111111111111111111111",
      event_hash: "2222222222222222222222222222222222222222222222222222222222222222",
      sequence_number: 2,
      details: null,
    },
  ],
};

const mockChainResult: CustodyChainVerificationResult = {
  evidence_id: mockEvidenceItem.id,
  evidence_reference: mockEvidenceItem.evidence_reference,
  is_chain_intact: true,
  total_events: 2,
  issues: [],
  verified_at: "2026-11-30T10:05:00Z",
};

const mockInventoryResponse: EvidenceListResponse = {
  items: [mockEvidenceItem],
  total: 1,
  page: 1,
  page_size: 15,
};

const mockVerificationResult: EvidenceVerificationResult = {
  evidence_id: mockEvidenceItem.id,
  evidence_reference: mockEvidenceItem.evidence_reference,
  integrity_status: "verified",
  ingestion_sha256: mockEvidenceItem.sha256_hash,
  calculated_sha256: mockEvidenceItem.sha256_hash,
  verification_time: "2026-11-30T10:05:00Z",
  message: "Cryptographic integrity verified.",
  is_verified: true,
};

describe("VYUH Phase 5 Evidence Vault & Custody Interface Tests", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(evidenceApi, "fetchReportEvidence").mockResolvedValue([mockEvidenceItem]);
    vi.spyOn(evidenceApi, "fetchAnalystEvidenceInventory").mockResolvedValue(mockInventoryResponse);
    vi.spyOn(evidenceApi, "fetchAnalystEvidenceDetail").mockResolvedValue(mockEvidenceDetail);
    vi.spyOn(evidenceApi, "verifyEvidenceIntegrity").mockResolvedValue(mockVerificationResult);
    vi.spyOn(evidenceApi, "verifyCustodyChain").mockResolvedValue(mockChainResult);
    global.fetch = vi.fn().mockImplementation(() => {
      return Promise.resolve({
        ok: true,
        json: async () => [mockEvidenceItem],
      });
    });
  });

  it("renders Citizen Evidence Section with protocol banner, upload toggle, and preserved artifacts", async () => {
    render(<CitizenEvidenceSection reportId={mockEvidenceItem.incident_id} />);

    // Header & Badge
    expect(await screen.findByText(/SECURE EVIDENCE VAULT & FORENSIC ARTIFACTS/i)).toBeDefined();
    expect(screen.getByText("PHASE 5")).toBeDefined();

    // Security & Ingestion Safeguards Banner
    expect(screen.getByText(/FORENSIC INGESTION PROTOCOL & PRIVACY SAFEGUARDS/i)).toBeDefined();
    expect(screen.getByText(/Allowed formats:/i)).toBeDefined();

    // Evidence table rows
    expect(await screen.findByText(mockEvidenceItem.evidence_reference)).toBeDefined();
    expect(screen.getByText("phishing_sms_screenshot.png")).toBeDefined();
    expect(screen.getByText(/✓ VERIFIED/i)).toBeDefined();
    expect(screen.getAllByText(/AES-256-GCM/i).length).toBeGreaterThan(0);

    // Toggle upload form
    const uploadBtn = screen.getByText("PRESERVE NEW EVIDENCE");
    fireEvent.click(uploadBtn);
    expect(screen.getByText(/UPLOAD FORENSIC EVIDENCE ARTIFACTS/i)).toBeDefined();
    expect(screen.getByText("EVIDENCE CATEGORY *")).toBeDefined();
  });

  it("renders Analyst Evidence Section and verifies cryptographic integrity", async () => {
    render(<AnalystEvidenceSection reportId={mockEvidenceItem.incident_id} />);

    // Section Header
    expect(await screen.findByText(/FORENSIC EVIDENCE VAULT & CUSTODY LEDGER/i)).toBeDefined();
    expect(screen.getByText("ANALYST WORKSPACE")).toBeDefined();

    // Evidence artifact
    expect(await screen.findByText(mockEvidenceItem.evidence_reference)).toBeDefined();

    // Click VERIFY button
    const verifyBtn = screen.getByRole("button", { name: /VERIFY/i });
    fireEvent.click(verifyBtn);

    // Verification Result Toast
    await waitFor(() => {
      expect(screen.getByText(/INTEGRITY AUDIT: EV-2026-000001/i)).toBeDefined();
      expect(screen.getByText(/Cryptographic integrity verified/i)).toBeDefined();
    });
  });

  it("opens Chain of Custody modal and verifies unbroken sequential hash linkage", async () => {
    render(<AnalystEvidenceSection reportId={mockEvidenceItem.incident_id} />);

    // Wait for table to load
    await screen.findByText(mockEvidenceItem.evidence_reference);

    // Click CUSTODY button
    const custodyBtn = screen.getByRole("button", { name: /CUSTODY/i });
    fireEvent.click(custodyBtn);

    // Modal opens
    await waitFor(() => {
      expect(screen.getByText(/CHAIN OF CUSTODY LEDGER: EV-2026-000001/i)).toBeDefined();
      expect(
        screen.getByText(/CRYPTOGRAPHIC CUSTODY CHAIN VERIFIED: UNBROKEN SEQUENTIAL HASH LINKAGE/i)
      ).toBeDefined();
      expect(screen.getByText(/SEQ #1/i)).toBeDefined();
      expect(screen.getByText(/SEQ #2/i)).toBeDefined();
    });
  });

  it("renders Global Analyst Evidence Inventory page with filters and telemetry metrics", async () => {
    render(<AnalystEvidenceInventoryPage />);

    // Page title
    expect(
      await screen.findByText(/GLOBAL EVIDENCE VAULT & CRYPTOGRAPHIC CUSTODY LEDGER/i)
    ).toBeDefined();

    // Telemetry metric cards
    expect(screen.getByText("TOTAL ARTIFACTS")).toBeDefined();
    expect(screen.getByText("PAGE VERIFIED")).toBeDefined();
    expect(screen.getByText("INTEGRITY MISMATCH")).toBeDefined();
    expect(screen.getByText("ACTIVE FLAGS")).toBeDefined();

    // Filter controls
    expect(screen.getByPlaceholderText(/Search reference, filename, or hash/i)).toBeDefined();
    expect(screen.getByText("All Statuses")).toBeDefined();
    expect(screen.getByText("All Integrity States")).toBeDefined();

    // Evidence row
    expect(await screen.findByText(mockEvidenceItem.evidence_reference)).toBeDefined();
    expect(screen.getByText("phishing_sms_screenshot.png")).toBeDefined();
  });
});

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import Home from "../src/app/page";
import { AuthProvider } from "../src/context/AuthContext";

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
  }),
  usePathname: () => "/",
}));

describe("VYUH Public Landing Page", () => {
  it("renders the VYUH branding, tagline, and primary actions", () => {
    render(
      <AuthProvider>
        <Home />
      </AuthProvider>
    );
    expect(screen.getAllByText("VYUH").length).toBeGreaterThan(0);
    expect(
      screen.getByText("See the threat. Connect the evidence. Protect the next victim.")
    ).toBeDefined();
    expect(screen.getByText("Scan Suspicious URL or Message")).toBeDefined();
    expect(screen.getByText("Create Citizen Account")).toBeDefined();
    expect(screen.getAllByText("Sign In").length).toBeGreaterThan(0);
  });

  it("explains all 5 integrated platform workflow stages", () => {
    render(
      <AuthProvider>
        <Home />
      </AuthProvider>
    );
    expect(screen.getByText("How the Platform Works")).toBeDefined();
    expect(screen.getAllByText("Threat Scanner").length).toBeGreaterThan(0);
    expect(screen.getByText("Privacy-First Incident Reporting")).toBeDefined();
    expect(screen.getAllByText("Encrypted Evidence Vault").length).toBeGreaterThan(0);
    expect(screen.getByText("ThreatGraph & Campaign Detection")).toBeDefined();
    expect(screen.getByText("Risk Engine & Response Desk")).toBeDefined();
  });

  it("displays privacy architecture, FAQ, and responsible-use disclaimers", () => {
    render(
      <AuthProvider>
        <Home />
      </AuthProvider>
    );
    expect(screen.getByText("End-to-End Investigation Pipeline")).toBeDefined();
    expect(screen.getByText("Privacy & Security Architecture")).toBeDefined();
    expect(screen.getByText("Responsible-Use & Scope Notice")).toBeDefined();
    expect(screen.getByText("Frequently Asked Questions")).toBeDefined();
    expect(screen.getByText("not a guarantee of safety")).toBeDefined();
  });
});

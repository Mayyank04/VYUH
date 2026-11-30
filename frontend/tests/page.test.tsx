import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import Home from "../src/app/page";
import { AuthProvider } from "../src/context/AuthContext";

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
  }),
  usePathname: () => "/",
}));

describe("VYUH Phase 2 Command Center Overview Interface", () => {
  it("renders the main command center header and branding", () => {
    render(
      <AuthProvider>
        <Home />
      </AuthProvider>
    );
    expect(screen.getAllByText("VYUH").length).toBeGreaterThan(0);
    expect(
      screen.getByText("THREAT INTELLIGENCE & EVIDENCE COMMAND")
    ).toBeDefined();
    expect(
      screen.getByText("See the threat. Connect the evidence. Protect the next victim.")
    ).toBeDefined();
  });

  it("renders the subsystem readiness ledger with 5 configured components", () => {
    render(
      <AuthProvider>
        <Home />
      </AuthProvider>
    );
    expect(screen.getByText("Subsystem Readiness Ledger (Phase 1)")).toBeDefined();
    expect(screen.getByText("FastAPI Telemetry Gateway")).toBeDefined();
    expect(screen.getByText("Security Middleware & Headers")).toBeDefined();
    expect(screen.getByText("PostgreSQL Relational Core")).toBeDefined();
  });

  it("switches to the 15 routes audit register tab", () => {
    render(
      <AuthProvider>
        <Home />
      </AuthProvider>
    );
    const routesTab = screen.getByText("Platform Routes Inventory (15 Routes)");
    fireEvent.click(routesTab);
    expect(
      screen.getByText("15 Target Platform Routes Audit Register")
    ).toBeDefined();
    expect(screen.getAllByText("Threat IOC Scanner").length).toBeGreaterThan(0);
    expect(screen.getAllByText("ThreatGraph Canvas").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Evidence Vault").length).toBeGreaterThan(0);
  });

  it("switches to the anti-ai-slop verification protocol tab", () => {
    render(
      <AuthProvider>
        <Home />
      </AuthProvider>
    );
    const auditTab = screen.getByText("Design Audit & Anti-AI-Slop Rules");
    fireEvent.click(auditTab);
    expect(
      screen.getByText("Anti-AI-Slop Verification Protocol")
    ).toBeDefined();
    expect(screen.getByText("[PROHIBITED PATTERNS]")).toBeDefined();
    expect(screen.getByText("[VERIFIED VYUH DISCIPLINES]")).toBeDefined();
  });
});

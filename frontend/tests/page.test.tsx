import { describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import Home from "../src/app/page";

describe("VYUH Phase 1 Command Center Interface", () => {
  it("renders the main command center header and branding", () => {
    render(<Home />);
    expect(screen.getByText("VYUH")).toBeDefined();
    expect(
      screen.getByText("THREAT INTELLIGENCE & EVIDENCE COMMAND")
    ).toBeDefined();
    expect(
      screen.getByText("See the threat. Connect the evidence. Protect the next victim.")
    ).toBeDefined();
  });

  it("renders the subsystem readiness ledger with 5 configured components", () => {
    render(<Home />);
    expect(screen.getByText("Subsystem Readiness Ledger (Phase 1)")).toBeDefined();
    expect(screen.getByText("FastAPI Telemetry Gateway")).toBeDefined();
    expect(screen.getByText("Security Middleware & Headers")).toBeDefined();
    expect(screen.getByText("PostgreSQL Relational Core")).toBeDefined();
  });

  it("switches to the 15 routes audit register tab", () => {
    render(<Home />);
    const routesTab = screen.getByText("15 Routes Inventory (15 Routes)");
    fireEvent.click(routesTab);
    expect(
      screen.getByText("15 Target Platform Routes Audit Register")
    ).toBeDefined();
    expect(screen.getByText("Threat IOC Scanner")).toBeDefined();
    expect(screen.getByText("ThreatGraph Canvas")).toBeDefined();
    expect(screen.getByText("Evidence Cryptographic Vault")).toBeDefined();
  });

  it("switches to the anti-ai-slop verification protocol tab", () => {
    render(<Home />);
    const auditTab = screen.getByText("Design Audit & Anti-AI-Slop Rules");
    fireEvent.click(auditTab);
    expect(
      screen.getByText("Anti-AI-Slop Verification Protocol")
    ).toBeDefined();
    expect(screen.getByText("[PROHIBITED PATTERNS]")).toBeDefined();
    expect(screen.getByText("[VERIFIED VYUH DISCIPLINES]")).toBeDefined();
  });
});

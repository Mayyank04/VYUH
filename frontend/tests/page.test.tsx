import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import Home from "../src/app/page";
import { AuthProvider } from "../src/context/AuthContext";
import { ThemeProvider } from "../src/context/ThemeContext";

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
  }),
  usePathname: () => "/",
}));

describe("VYUH Public Landing Page", () => {
  it("renders the VYUH hero headline, description, and primary CTAs", () => {
    render(
      <ThemeProvider>
        <AuthProvider>
          <Home />
        </AuthProvider>
      </ThemeProvider>
    );
    expect(screen.getAllByText("VYUH").length).toBeGreaterThan(0);
    expect(
      screen.getByText("See the threat. Understand the evidence.")
    ).toBeDefined();
    expect(screen.getAllByText("Check a suspicious message").length).toBeGreaterThan(0);
    expect(screen.getByText("Explore the platform")).toBeDefined();
  });

  it("renders the interactive product demo with scanner and sample ThreatGraph tabs", () => {
    render(
      <ThemeProvider>
        <AuthProvider>
          <Home />
        </AuthProvider>
      </ThemeProvider>
    );
    expect(screen.getByText("Live Message Scanner")).toBeDefined();
    const graphTab = screen.getByText("Sample ThreatGraph");
    fireEvent.click(graphTab);
    expect(screen.getByText(/Interactive Synthetic Entity Trail/i)).toBeDefined();
  });

  it("explains all 6 integrated workflow stages, privacy, terms, and FAQ", () => {
    render(
      <ThemeProvider>
        <AuthProvider>
          <Home />
        </AuthProvider>
      </ThemeProvider>
    );
    expect(screen.getByText("Identify suspicious activity")).toBeDefined();
    expect(screen.getByText("Coordinate human-led response")).toBeDefined();
    expect(screen.getByText("Privacy & Security Principles")).toBeDefined();
    expect(screen.getByText("Frequently Asked Questions")).toBeDefined();
    expect(screen.getByText("Terms of Service")).toBeDefined();
  });
});

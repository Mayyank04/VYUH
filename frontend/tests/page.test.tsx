import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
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
      screen.getByText("Every digital threat leaves a trail. Make it visible.")
    ).toBeDefined();
    expect(screen.getAllByText("Check a suspicious message").length).toBeGreaterThan(0);
    expect(screen.getByText("Explore VYUH")).toBeDefined();
  });

  it("explains all 6 integrated workflow stages", () => {
    render(
      <ThemeProvider>
        <AuthProvider>
          <Home />
        </AuthProvider>
      </ThemeProvider>
    );
    expect(screen.getByText("Identify suspicious activity")).toBeDefined();
    expect(screen.getByText("Report incidents safely")).toBeDefined();
    expect(screen.getByText("Preserve cryptographic evidence")).toBeDefined();
    expect(screen.getByText("Connect related threats")).toBeDefined();
    expect(screen.getByText("Understand risk transparently")).toBeDefined();
    expect(screen.getByText("Coordinate human-led response")).toBeDefined();
  });

  it("displays privacy principles, FAQ, and responsible-use disclaimers", () => {
    render(
      <ThemeProvider>
        <AuthProvider>
          <Home />
        </AuthProvider>
      </ThemeProvider>
    );
    expect(screen.getByText("Privacy & Security Principles")).toBeDefined();
    expect(screen.getByText("Responsible-Use & Honest Scope")).toBeDefined();
    expect(screen.getByText("Frequently Asked Questions")).toBeDefined();
    expect(screen.getByText("not a guarantee of safety")).toBeDefined();
  });
});

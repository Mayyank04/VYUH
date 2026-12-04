import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import LoginPage from "../src/app/login/page";
import RegisterPage from "../src/app/register/page";
import PrivacyPage from "../src/app/privacy/page";
import { AuthProvider } from "../src/context/AuthContext";

const mockPush = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: vi.fn(),
  }),
  usePathname: () => "/login",
}));

describe("VYUH Phase 2 Authentication & Privacy Interface Tests", () => {
  it("renders the Login interface with email, password fields and show/hide toggle", () => {
    render(
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    );

    expect(screen.getByLabelText("Email Address")).toBeDefined();
    const passwordInput = screen.getByLabelText("Password") as HTMLInputElement;
    expect(passwordInput).toBeDefined();
    expect(passwordInput.type).toBe("password");

    // Toggle password visibility
    const toggleBtn = screen.getByLabelText("Show password");
    fireEvent.click(toggleBtn);
    expect(passwordInput.type).toBe("text");
    expect(screen.getByText("AUTHENTICATE & ENTER")).toBeDefined();
    expect(screen.getByText("Recovery: Not yet operational")).toBeDefined();
  });

  it("renders the Registration interface and validates password feedback", () => {
    render(
      <AuthProvider>
        <RegisterPage />
      </AuthProvider>
    );

    expect(screen.getByLabelText("Full Name / Alias")).toBeDefined();
    expect(screen.getByLabelText("Email Address")).toBeDefined();
    expect(screen.getByLabelText("Password")).toBeDefined();
    expect(screen.getByLabelText("Confirm Password")).toBeDefined();

    // Verify role disclosure text
    expect(screen.getByText(/All new registrations receive the immutable/i)).toBeDefined();

    const submitBtn = screen.getByRole("button", { name: /register citizen account/i }) as HTMLButtonElement;
    expect(submitBtn.disabled).toBe(true);

    // Enter matching 8+ character password
    const pwdInput = screen.getByLabelText("Password");
    const confirmInput = screen.getByLabelText("Confirm Password");
    fireEvent.change(pwdInput, { target: { value: "SecurePass123!" } });
    fireEvent.change(confirmInput, { target: { value: "SecurePass123!" } });

    expect(submitBtn.disabled).toBe(false);
  });

  it("renders the Privacy policy page with data minimization charter", () => {
    render(
      <AuthProvider>
        <PrivacyPage />
      </AuthProvider>
    );

    expect(screen.getByText(/Data Minimization, Security & Evidence Privacy Policy/i)).toBeDefined();
    expect(screen.getByText(/Who Can Access Your Data & External Intelligence/i)).toBeDefined();
    expect(screen.getByText(/What Scanning Can and Cannot Establish/i)).toBeDefined();
  });
});

"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { Shield, Eye, EyeOff, Loader2, AlertCircle, CheckCircle2 } from "lucide-react";

export default function RegisterPage() {
  const router = useRouter();
  const { register, isAuthenticated } = useAuth();

  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  React.useEffect(() => {
    if (isAuthenticated) {
      router.push("/dashboard");
    }
  }, [isAuthenticated, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    if (password !== confirmPassword) {
      setErrorMessage("Passwords do not match. Please verify.");
      return;
    }

    if (password.length < 8) {
      setErrorMessage("Password must be at least 8 characters long.");
      return;
    }

    setIsSubmitting(true);
    try {
      await register(displayName, email, password);
      router.push("/dashboard");
    } catch (err: unknown) {
      if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("An unexpected registration error occurred.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const isLengthValid = password.length >= 8;
  const isMatchValid = password.length > 0 && password === confirmPassword;

  return (
    <div className="min-h-screen bg-vyuh-canvas flex flex-col justify-center items-center p-4">
      <div className="w-full max-w-md space-y-6">
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center space-x-2">
            <div className="h-7 w-7 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline flex items-center justify-center text-vyuh-accent">
              <Shield className="h-4 w-4" aria-hidden="true" />
            </div>
            <span className="font-mono text-base font-bold tracking-wider text-vyuh-text-primary">
              VYUH
            </span>
          </Link>
          <h1 className="text-sm font-mono font-semibold text-vyuh-text-secondary">
            CITIZEN INVESTIGATOR REGISTRATION
          </h1>
          <p className="text-xs text-vyuh-text-muted">
            Create a citizen account to scan suspicious links, report digital fraud, and track your evidence safely.
          </p>
        </div>

        {/* Form Container */}
        <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-5 space-y-4 shadow-tactile">
          {errorMessage && (
            <div
              role="alert"
              className="p-3 rounded-sm bg-vyuh-severity-critical-bg border border-vyuh-severity-critical-border flex items-start space-x-2 text-xs text-vyuh-severity-critical"
            >
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
              <span>{errorMessage}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            <div className="space-y-1">
              <label
                htmlFor="displayName"
                className="block text-xs font-mono text-vyuh-text-secondary"
              >
                Full Name / Alias
              </label>
              <input
                id="displayName"
                type="text"
                autoComplete="name"
                required
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Mayank Gautam"
                className="w-full px-3 py-2 text-xs font-mono rounded-sm bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-accent focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
              />
            </div>

            <div className="space-y-1">
              <label
                htmlFor="email"
                className="block text-xs font-mono text-vyuh-text-secondary"
              >
                Email Address
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="investigator@domain.org"
                className="w-full px-3 py-2 text-xs font-mono rounded-sm bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-accent focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
              />
            </div>

            <div className="space-y-1">
              <label
                htmlFor="password"
                className="block text-xs font-mono text-vyuh-text-secondary"
              >
                Password
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 8 characters"
                  className="w-full px-3 py-2 pr-9 text-xs font-mono rounded-sm bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-accent focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-vyuh-text-muted hover:text-vyuh-text-secondary"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>

            <div className="space-y-1">
              <label
                htmlFor="confirmPassword"
                className="block text-xs font-mono text-vyuh-text-secondary"
              >
                Confirm Password
              </label>
              <input
                id="confirmPassword"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter password"
                className="w-full px-3 py-2 text-xs font-mono rounded-sm bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-accent focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
              />
            </div>

            {/* Password Validation Indicators */}
            <div className="p-2.5 rounded-sm bg-vyuh-canvas border border-vyuh-border-subtle space-y-1 text-[11px] font-mono">
              <div className="flex items-center space-x-1.5">
                <CheckCircle2
                  className={`h-3 w-3 ${
                    isLengthValid ? "text-vyuh-evidence-verified" : "text-vyuh-text-muted"
                  }`}
                  aria-hidden="true"
                />
                <span className={isLengthValid ? "text-vyuh-text-primary" : "text-vyuh-text-muted"}>
                  At least 8 characters
                </span>
              </div>
              <div className="flex items-center space-x-1.5">
                <CheckCircle2
                  className={`h-3 w-3 ${
                    isMatchValid ? "text-vyuh-evidence-verified" : "text-vyuh-text-muted"
                  }`}
                  aria-hidden="true"
                />
                <span className={isMatchValid ? "text-vyuh-text-primary" : "text-vyuh-text-muted"}>
                  Passwords match
                </span>
              </div>
            </div>

            {/* Role Transparency Disclosure */}
            <div className="p-2.5 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-[11px] font-mono text-vyuh-text-secondary">
              <strong className="text-vyuh-text-code">[ROLE GOVERNANCE]</strong> All new registrations
              receive the immutable <strong className="text-vyuh-text-primary">Citizen</strong> role.
              Administrative elevation is strictly controlled via backend authorization policies.
            </div>

            <button
              type="submit"
              disabled={isSubmitting || !isLengthValid || !isMatchValid}
              className="w-full py-2 px-4 rounded-sm bg-vyuh-accent text-vyuh-canvas font-mono font-semibold text-xs hover:bg-vyuh-accent-hover active:bg-vyuh-accent-active disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2 transition-colors shadow-tactile"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                  <span>CREATING ACCOUNT...</span>
                </>
              ) : (
                <span>REGISTER CITIZEN ACCOUNT</span>
              )}
            </button>
          </form>
        </div>

        {/* Login Link */}
        <div className="text-center text-xs font-mono text-vyuh-text-muted">
          Already have an account?{" "}
          <Link
            href="/login"
            className="text-vyuh-accent hover:underline focus:outline-none focus:underline"
          >
            Authenticate Here
          </Link>
        </div>
      </div>
    </div>
  );
}

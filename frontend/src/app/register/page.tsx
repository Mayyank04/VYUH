"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { Shield, Eye, EyeOff, Loader2, AlertCircle, CheckCircle2, Lock } from "lucide-react";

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

    if (displayName.trim().length < 2) {
      setErrorMessage("Please enter a display name of at least 2 characters.");
      return;
    }

    if (password.length < 8) {
      setErrorMessage("Password must be at least 8 characters long.");
      return;
    }

    if (password !== confirmPassword) {
      setErrorMessage("Passwords do not match. Please verify.");
      return;
    }

    setIsSubmitting(true);
    try {
      await register(displayName.trim(), email.trim(), password);
      router.push("/dashboard");
    } catch (err: unknown) {
      setErrorMessage(
        err instanceof Error ? err.message : "An unexpected registration error occurred."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const isLengthValid = password.length >= 8;
  const isMatchValid = password.length > 0 && password === confirmPassword;

  return (
    <div className="min-h-screen bg-vyuh-canvas text-vyuh-text-primary grid grid-cols-1 lg:grid-cols-12">
      {/* Left Brand & Privacy Context */}
      <div className="hidden lg:flex lg:col-span-5 bg-vyuh-elevated border-r border-vyuh-border-subtle p-12 flex-col justify-between">
        <Link href="/" className="inline-flex items-center gap-2.5">
          <div className="h-8 w-8 rounded-md bg-vyuh-accent text-white flex items-center justify-center shadow-tactile">
            <Shield className="h-4 w-4" aria-hidden="true" />
          </div>
          <span className="font-semibold text-base tracking-tight">VYUH</span>
        </Link>

        <div className="space-y-5 max-w-sm">
          <h2 className="text-2xl font-semibold tracking-tight text-vyuh-text-primary leading-snug">
            Create your Citizen Account
          </h2>
          <p className="text-sm text-vyuh-text-secondary leading-relaxed">
            Scan suspicious messages, submit structured fraud reports with automated sensitive-data
            redaction, and upload encrypted supporting evidence.
          </p>
          <ul className="space-y-2.5 text-xs text-vyuh-text-secondary pt-2">
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0" aria-hidden="true" />
              <span>Passwords hashed with Argon2id—never stored in plaintext</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0" aria-hidden="true" />
              <span>Your reports remain isolated to your account and authorized analysts</span>
            </li>
          </ul>
        </div>

        <div className="text-xs text-vyuh-text-muted flex items-center gap-2">
          <Lock className="h-3.5 w-3.5 text-vyuh-accent" aria-hidden="true" />
          <Link href="/privacy" className="hover:text-vyuh-text-primary transition-colors">
            Read our Privacy &amp; Data Minimization Charter
          </Link>
        </div>
      </div>

      {/* Right Registration Form */}
      <div className="lg:col-span-7 flex flex-col justify-center items-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6">
          <div className="space-y-2">
            <Link href="/" className="lg:hidden inline-flex items-center gap-2 mb-2">
              <div className="h-7 w-7 rounded-md bg-vyuh-accent text-white flex items-center justify-center">
                <Shield className="h-4 w-4" aria-hidden="true" />
              </div>
              <span className="font-semibold text-base">VYUH</span>
            </Link>
            <h1 className="text-2xl font-semibold tracking-tight text-vyuh-text-primary">
              Register Citizen Account
            </h1>
            <p className="text-sm text-vyuh-text-secondary">
              Create a citizen account to scan suspicious links, report digital fraud, and track your
              evidence safely.
            </p>
          </div>

          <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg p-6 space-y-5 shadow-card">
            {errorMessage && (
              <div
                role="alert"
                className="p-3 rounded-md bg-vyuh-severity-critical-bg border border-vyuh-severity-critical-border flex items-start gap-2.5 text-xs text-vyuh-severity-critical"
              >
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{errorMessage}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-1.5">
                <label
                  htmlFor="displayName"
                  className="block text-xs font-medium text-vyuh-text-primary"
                >
                  Full name or alias
                </label>
                <input
                  id="displayName"
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Aarav Sharma"
                  className="w-full h-10 px-3 text-sm rounded-md bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-border-focus focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="email"
                  className="block text-xs font-medium text-vyuh-text-primary"
                >
                  Email address
                </label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full h-10 px-3 text-sm rounded-md bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-border-focus focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="password"
                  className="block text-xs font-medium text-vyuh-text-primary"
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
                    className="w-full h-10 pl-3 pr-10 text-sm rounded-md bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-border-focus focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-2.5 top-2.5 p-1 text-vyuh-text-muted hover:text-vyuh-text-primary transition-colors"
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    {showPassword ? (
                      <EyeOff className="h-4 w-4" aria-hidden="true" />
                    ) : (
                      <Eye className="h-4 w-4" aria-hidden="true" />
                    )}
                  </button>
                </div>
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="confirmPassword"
                  className="block text-xs font-medium text-vyuh-text-primary"
                >
                  Confirm password
                </label>
                <input
                  id="confirmPassword"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  required
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Re-enter password"
                  className="w-full h-10 px-3 text-sm rounded-md bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-border-focus focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
                />
              </div>

              {/* Live Password Requirements */}
              <div className="rounded-md bg-vyuh-base border border-vyuh-border-subtle p-3 space-y-1.5 text-xs">
                <div
                  className={`flex items-center gap-2 ${
                    isLengthValid ? "text-vyuh-evidence-verified" : "text-vyuh-text-muted"
                  }`}
                >
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <span>At least 8 characters</span>
                </div>
                <div
                  className={`flex items-center gap-2 ${
                    isMatchValid ? "text-vyuh-evidence-verified" : "text-vyuh-text-muted"
                  }`}
                >
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <span>Passwords match</span>
                </div>
              </div>

              <button
                type="submit"
                disabled={isSubmitting || !isLengthValid || !isMatchValid}
                className="w-full h-10 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover disabled:opacity-50 text-white text-sm font-medium transition-colors flex items-center justify-center gap-2 shadow-tactile"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    <span>Creating account...</span>
                  </>
                ) : (
                  <span>Create Citizen Account</span>
                )}
              </button>
            </form>
          </div>

          <p className="text-center text-xs text-vyuh-text-secondary">
            Already have an account?{" "}
            <Link href="/login" className="text-vyuh-accent font-medium hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { Shield, Eye, EyeOff, Loader2, AlertCircle, Lock, CheckCircle2 } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
  const { login, isAuthenticated } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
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

    if (!email.trim() || !password) {
      setErrorMessage("Please enter both your email address and password.");
      return;
    }

    setIsSubmitting(true);
    try {
      await login(email.trim(), password);
      router.push("/dashboard");
    } catch (err: unknown) {
      setErrorMessage(
        err instanceof Error ? err.message : "An unexpected authentication error occurred."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-vyuh-canvas text-vyuh-text-primary grid grid-cols-1 lg:grid-cols-12">
      {/* Left Brand & Security Context */}
      <div className="hidden lg:flex lg:col-span-5 bg-vyuh-elevated border-r border-vyuh-border-subtle p-12 flex-col justify-between">
        <Link href="/" className="inline-flex items-center gap-2.5">
          <div className="h-8 w-8 rounded-md bg-vyuh-accent text-white flex items-center justify-center shadow-tactile">
            <Shield className="h-4 w-4" aria-hidden="true" />
          </div>
          <span className="font-semibold text-base tracking-tight">VYUH</span>
        </Link>

        <div className="space-y-5 max-w-sm">
          <h2 className="text-2xl font-semibold tracking-tight text-vyuh-text-primary leading-snug">
            See the threat. Connect the evidence. Protect the next victim.
          </h2>
          <p className="text-sm text-vyuh-text-secondary leading-relaxed">
            Sign in to track your incident reports, upload encrypted evidence, or access your
            assigned analyst investigation workspace.
          </p>
          <ul className="space-y-2.5 text-xs text-vyuh-text-secondary pt-2">
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0" aria-hidden="true" />
              <span>HttpOnly server-side sessions with CSRF protection</span>
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0" aria-hidden="true" />
              <span>Role-isolated access for citizens and analysts</span>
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

      {/* Right Login Form */}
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
              Sign in to VYUH
            </h1>
            <p className="text-sm text-vyuh-text-secondary">
              Enter your account credentials to continue.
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
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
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

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full h-10 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover disabled:opacity-50 text-white text-sm font-medium transition-colors flex items-center justify-center gap-2 shadow-tactile"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    <span>Signing in...</span>
                  </>
                ) : (
                  <span>Sign in</span>
                )}
              </button>
            </form>
          </div>

          <p className="text-center text-xs text-vyuh-text-secondary">
            Need a citizen account?{" "}
            <Link href="/register" className="text-vyuh-accent font-medium hover:underline">
              Register here
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

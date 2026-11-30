"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { Shield, Eye, EyeOff, Loader2, AlertCircle } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
  const { login, isAuthenticated } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // If already logged in, redirect to dashboard
  React.useEffect(() => {
    if (isAuthenticated) {
      router.push("/dashboard");
    }
  }, [isAuthenticated, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    if (!email || !password) {
      setErrorMessage("Please enter both email address and password.");
      return;
    }

    setIsSubmitting(true);
    try {
      await login(email, password);
      router.push("/dashboard");
    } catch (err: unknown) {
      if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("An unexpected authentication error occurred.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-vyuh-canvas flex flex-col justify-center items-center p-4">
      <div className="w-full max-w-sm space-y-6">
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
            THREAT INTELLIGENCE AUTHENTICATION
          </h1>
          <p className="text-xs text-vyuh-text-muted">
            Enter your credentials to access the investigative workspace.
          </p>
        </div>

        {/* Login Form Container */}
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

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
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
                placeholder="analyst@agency.gov"
                className="w-full px-3 py-2 text-xs font-mono rounded-sm bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-accent focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label
                  htmlFor="password"
                  className="block text-xs font-mono text-vyuh-text-secondary"
                >
                  Password
                </label>
                <span
                  title="Self-service recovery will be introduced with email integration in a future phase"
                  className="text-[10px] font-mono text-vyuh-text-muted cursor-help"
                >
                  Recovery: Not yet operational
                </span>
              </div>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full px-3 py-2 pr-9 text-xs font-mono rounded-sm bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-accent focus:outline-none text-vyuh-text-primary placeholder:text-vyuh-text-muted transition-colors"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-vyuh-text-muted hover:text-vyuh-text-secondary focus:outline-none"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full py-2 px-4 rounded-sm bg-vyuh-accent text-vyuh-canvas font-mono font-semibold text-xs hover:bg-vyuh-accent-hover active:bg-vyuh-accent-active disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2 transition-colors shadow-tactile"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                  <span>AUTHENTICATING...</span>
                </>
              ) : (
                <span>AUTHENTICATE &amp; ENTER</span>
              )}
            </button>
          </form>
        </div>

        {/* Registration Link */}
        <div className="text-center text-xs font-mono text-vyuh-text-muted">
          New citizen investigator?{" "}
          <Link
            href="/register"
            className="text-vyuh-accent hover:underline focus:outline-none focus:underline"
          >
            Create Citizen Account
          </Link>
        </div>
      </div>
    </div>
  );
}

"use client";

import React, { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { UserRole } from "@/lib/types";
import { ShieldAlert, Loader2 } from "lucide-react";
import Link from "next/link";

interface ProtectedRouteProps {
  children: React.ReactNode;
  requiredRole?: UserRole;
}

export function ProtectedRoute({ children, requiredRole }: ProtectedRouteProps) {
  const { user, isLoading, isAuthenticated } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push("/login");
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <div
        role="status"
        aria-live="polite"
        className="min-h-screen bg-vyuh-canvas flex flex-col items-center justify-center p-4 text-center space-y-3"
      >
        <Loader2 className="h-6 w-6 text-vyuh-accent animate-spin" aria-hidden="true" />
        <span className="font-mono text-xs text-vyuh-text-secondary tracking-wider">
          AUTHENTICATING CRYPTOGRAPHIC SESSION...
        </span>
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return null; // Will redirect via useEffect
  }

  // Check RBAC permission hierarchy if required
  if (requiredRole) {
    const roleHierarchy: Record<UserRole, number> = {
      citizen: 1,
      analyst: 2,
      administrator: 3,
    };

    const userLevel = roleHierarchy[user.role] || 0;
    const requiredLevel = roleHierarchy[requiredRole] || 99;

    if (userLevel < requiredLevel) {
      return (
        <div className="min-h-screen bg-vyuh-canvas flex flex-col items-center justify-center p-4">
          <div className="max-w-md w-full border border-vyuh-severity-critical-border bg-vyuh-surface p-6 rounded-sm space-y-4 text-center">
            <div className="inline-flex p-2 bg-vyuh-severity-critical-bg rounded-sm text-vyuh-severity-critical">
              <ShieldAlert className="h-6 w-6" aria-hidden="true" />
            </div>
            <h1 className="text-base font-bold text-vyuh-text-primary">
              Access Restricted (403 Forbidden)
            </h1>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              This operational workspace requires the <strong className="text-vyuh-text-code">[{requiredRole.toUpperCase()}]</strong> role.
              Your account currently holds the <strong className="text-vyuh-text-code">[{user.role.toUpperCase()}]</strong> role.
            </p>
            <div className="pt-2">
              <Link
                href="/dashboard"
                className="inline-block px-4 py-2 bg-vyuh-elevated border border-vyuh-border-hairline hover:border-vyuh-border-strong text-xs font-mono text-vyuh-text-primary rounded-sm transition-colors"
              >
                Return to Dashboard
              </Link>
            </div>
          </div>
        </div>
      );
    }
  }

  return <>{children}</>;
}

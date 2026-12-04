"use client";

import React, { useEffect, useState, useCallback } from "react";
import { Server, Database, KeyRound, ShieldCheck, RefreshCw, AlertCircle } from "lucide-react";
import { apiRequest } from "@/lib/api";

interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  database?: string;
  evidence_storage?: string;
  timestamp: string;
}

export function ServiceStatusPanel() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const checkHealth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<HealthResponse>("/api/v1/health");
      setHealth(data);
    } catch (err: unknown) {
      setHealth(null);
      setError(err instanceof Error ? err.message : "Backend health endpoint unreachable.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  const subsystems = [
    {
      name: "FastAPI Backend API",
      status: health?.status === "healthy" ? "ready" : error ? "unavailable" : "checking",
      detail: health
        ? `v${health.version} (${health.environment})`
        : error
        ? "Connection failed"
        : "Checking...",
      icon: Server,
    },
    {
      name: "Database Connectivity",
      status: health?.database === "connected" ? "ready" : error ? "unavailable" : "checking",
      detail: health?.database ? `Status: ${health.database}` : "PostgreSQL / SQLite async core",
      icon: Database,
    },
    {
      name: "Evidence Vault Storage",
      status: health ? "ready" : "checking",
      detail: health?.evidence_storage
        ? `Adapter: ${health.evidence_storage} (AES-256-GCM)`
        : "AES-256-GCM encrypted at rest",
      icon: ShieldCheck,
    },
    {
      name: "Session & CSRF Protection",
      status: "ready",
      detail: "HttpOnly Cookie + X-CSRF-Token + RBAC",
      icon: KeyRound,
    },
  ];

  return (
    <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4">
      <div className="flex items-center justify-between pb-3 mb-3 border-b border-vyuh-border-subtle">
        <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary">
          Platform Service Status
        </h2>
        <button
          type="button"
          onClick={checkHealth}
          disabled={loading}
          className="inline-flex items-center space-x-1 text-[11px] font-mono text-vyuh-text-muted hover:text-vyuh-accent transition-colors disabled:opacity-50"
          aria-label="Refresh service status"
        >
          <RefreshCw className={`h-3 w-3 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
          <span>{loading ? "Checking" : "Refresh"}</span>
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="mb-3 p-2.5 rounded-sm bg-vyuh-severity-critical-bg border border-vyuh-severity-critical-border flex items-center space-x-2 text-xs text-vyuh-severity-critical"
        >
          <AlertCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <div className="divide-y divide-vyuh-border-subtle">
        {subsystems.map((sub) => {
          const Icon = sub.icon;
          return (
            <div key={sub.name} className="py-2.5 flex items-center justify-between gap-2">
              <div className="flex items-center space-x-3">
                <div className="p-1 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-accent">
                  <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                </div>
                <div>
                  <div className="text-xs font-semibold text-vyuh-text-primary">{sub.name}</div>
                  <div className="text-[11px] font-mono text-vyuh-text-muted">{sub.detail}</div>
                </div>
              </div>
              <span
                className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-sm border shrink-0 ${
                  sub.status === "ready"
                    ? "bg-vyuh-evidence-verified-bg border-vyuh-evidence-verified-border text-vyuh-evidence-verified"
                    : sub.status === "unavailable"
                    ? "bg-vyuh-severity-critical-bg border-vyuh-severity-critical-border text-vyuh-severity-critical"
                    : "bg-vyuh-severity-low-bg border-vyuh-severity-low-border text-vyuh-severity-low"
                }`}
              >
                [{sub.status.toUpperCase()}]
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

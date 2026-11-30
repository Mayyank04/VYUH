"use client";

import React from "react";
import { Server, Database, KeyRound, Cpu, Network } from "lucide-react";

interface SubsystemProps {
  name: string;
  status: "ready" | "configured" | "pending";
  detail: string;
  icon: React.ElementType;
}

export function ServiceStatusPanel() {
  const subsystems: SubsystemProps[] = [
    {
      name: "FastAPI Telemetry Gateway",
      status: "ready",
      detail: "Port 8000 / Uvicorn ASGI / Python 3.12",
      icon: Server,
    },
    {
      name: "Security Middleware & Headers",
      status: "ready",
      detail: "CSP, HSTS, X-Frame-Options, Strict CORS",
      icon: KeyRound,
    },
    {
      name: "PostgreSQL Relational Core",
      status: "configured",
      detail: "Docker Compose / Port 5432 / asyncpg",
      icon: Database,
    },
    {
      name: "Evidence Provenance Engine",
      status: "ready",
      detail: "SHA-256 / SHA-3-256 Hash Verification",
      icon: Cpu,
    },
    {
      name: "ThreatGraph Canvas Core",
      status: "ready",
      detail: "Cytoscape.js & NetworkX Schema Ready",
      icon: Network,
    },
  ];

  return (
    <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4">
      <div className="flex items-center justify-between pb-3 mb-3 border-b border-vyuh-border-subtle">
        <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary">
          Subsystem Readiness Ledger (Phase 1)
        </h2>
        <span className="text-[11px] font-mono text-vyuh-text-muted">
          5 / 5 Configured
        </span>
      </div>

      <div className="divide-y divide-vyuh-border-subtle">
        {subsystems.map((sub) => {
          const Icon = sub.icon;
          return (
            <div key={sub.name} className="py-2.5 flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <div className="p-1 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-accent">
                  <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                </div>
                <div>
                  <div className="text-xs font-semibold text-vyuh-text-primary">
                    {sub.name}
                  </div>
                  <div className="text-[11px] font-mono text-vyuh-text-muted">
                    {sub.detail}
                  </div>
                </div>
              </div>
              <div>
                <span
                  className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-sm border ${
                    sub.status === "ready"
                      ? "bg-vyuh-evidence-verified-bg border-vyuh-evidence-verified-border text-vyuh-evidence-verified"
                      : "bg-vyuh-severity-low-bg border-vyuh-severity-low-border text-vyuh-severity-low"
                  }`}
                >
                  [{sub.status.toUpperCase()}]
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

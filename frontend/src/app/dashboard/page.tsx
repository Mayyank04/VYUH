"use client";

import React from "react";
import Link from "next/link";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ServiceStatusPanel } from "@/components/ServiceStatusPanel";
import { useAuth } from "@/context/AuthContext";
import {
  Shield,
  User,
  Key,
  Clock,
  Terminal,
  Search,
  FileSpreadsheet,
  FileCheck2,
  Share2,
  ExternalLink,
} from "lucide-react";

export default function DashboardPage() {
  const { user } = useAuth();

  return (
    <ProtectedRoute>
      <ApplicationShell>
        <div className="space-y-6 max-w-6xl mx-auto">
          {/* Top Banner / Operator Greeting */}
          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center space-x-2">
                <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-accent/15 border border-vyuh-accent/40 text-vyuh-accent">
                  AUTHENTICATED OPERATOR
                </span>
                <span className="text-[11px] font-mono text-vyuh-text-muted">
                  SESSION ID: ACTIVE
                </span>
              </div>
              <h1 className="text-lg sm:text-xl font-bold tracking-tight text-vyuh-text-primary">
                Welcome back, {user?.display_name || "Investigator"}
              </h1>
              <p className="text-xs text-vyuh-text-secondary font-mono">
                Assigned Role: <strong className="text-vyuh-text-code">[{user?.role.toUpperCase()}]</strong> &bull; Status: <strong className="text-vyuh-evidence-verified">[{user?.account_status.toUpperCase()}]</strong>
              </p>
            </div>

            <div className="flex items-center space-x-2">
              <Link
                href="/settings"
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono rounded-sm bg-vyuh-surface border border-vyuh-border-hairline hover:border-vyuh-border-strong text-vyuh-text-primary transition-colors"
              >
                <Key className="h-3.5 w-3.5 text-vyuh-accent" />
                <span>Manage Sessions</span>
              </Link>
            </div>
          </div>

          {/* Quick Account Telemetry Summary */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 font-mono text-xs">
            <div className="border border-vyuh-border-hairline bg-vyuh-surface p-3.5 rounded-sm space-y-1">
              <div className="text-[10px] text-vyuh-text-muted uppercase">Identity ID</div>
              <div className="text-xs text-vyuh-text-code truncate">{user?.id}</div>
              <div className="text-[10px] text-vyuh-text-secondary">UUIDv4 Cryptographic Identity</div>
            </div>

            <div className="border border-vyuh-border-hairline bg-vyuh-surface p-3.5 rounded-sm space-y-1">
              <div className="text-[10px] text-vyuh-text-muted uppercase">Verified Contact</div>
              <div className="text-xs text-vyuh-text-primary truncate">{user?.email}</div>
              <div className="text-[10px] text-vyuh-evidence-verified">Normalized RFC Compliant</div>
            </div>

            <div className="border border-vyuh-border-hairline bg-vyuh-surface p-3.5 rounded-sm space-y-1">
              <div className="text-[10px] text-vyuh-text-muted uppercase">Last Session Check</div>
              <div className="text-xs text-vyuh-text-primary truncate">
                {user?.last_login_at ? new Date(user.last_login_at).toLocaleTimeString() : "Current Session"}
              </div>
              <div className="text-[10px] text-vyuh-text-secondary">Server-side HttpOnly Validated</div>
            </div>
          </div>

          {/* Core Modules Grid (Phase 2 Operational Status + Future Slices) */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ServiceStatusPanel />

            {/* Intentional Empty State & Future Modules Preview */}
            <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-vyuh-border-subtle">
                <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary">
                  Investigative Capabilities Status
                </h2>
                <span className="text-[11px] font-mono text-vyuh-text-muted">
                  Phase 2 Foundation
                </span>
              </div>

              <div className="space-y-3">
                <div className="p-3 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline space-y-1.5">
                  <div className="flex items-center justify-between text-xs font-mono">
                    <span className="font-semibold text-vyuh-text-primary flex items-center space-x-1.5">
                      <Search className="h-3.5 w-3.5 text-vyuh-text-muted" />
                      <span>Threat IOC Scanner</span>
                    </span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-muted">
                      [PHASE 3 QUEUED]
                    </span>
                  </div>
                  <p className="text-[11px] text-vyuh-text-muted">
                    Multi-source hash, domain, and IP reputation analysis scheduled for implementation in Phase 3.
                  </p>
                </div>

                <div className="p-3 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline space-y-1.5">
                  <div className="flex items-center justify-between text-xs font-mono">
                    <span className="font-semibold text-vyuh-text-primary flex items-center space-x-1.5">
                      <FileSpreadsheet className="h-3.5 w-3.5 text-vyuh-text-muted" />
                      <span>Incident Reporting</span>
                    </span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-muted">
                      [PHASE 4 QUEUED]
                    </span>
                  </div>
                  <p className="text-[11px] text-vyuh-text-muted">
                    Digital fraud and victim reporting workflows scheduled for Phase 4.
                  </p>
                </div>

                <div className="p-3 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline space-y-1.5">
                  <div className="flex items-center justify-between text-xs font-mono">
                    <span className="font-semibold text-vyuh-text-primary flex items-center space-x-1.5">
                      <FileCheck2 className="h-3.5 w-3.5 text-vyuh-text-muted" />
                      <span>Evidence Cryptographic Vault</span>
                    </span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-muted">
                      [PHASE 5 QUEUED]
                    </span>
                  </div>
                  <p className="text-[11px] text-vyuh-text-muted">
                    Immutable SHA-256 evidence provenance and chain-of-custody tracking scheduled for Phase 5.
                  </p>
                </div>
              </div>

              {/* Anti-Slop Truth Disclosure */}
              <div className="p-2.5 rounded-sm bg-vyuh-canvas border border-vyuh-border-subtle text-[11px] font-mono text-vyuh-text-muted">
                <strong>Zero Fabricated Telemetry:</strong> In accordance with VYUH core standards, no mock attack counts or invented statistics are presented.
              </div>
            </div>
          </div>
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

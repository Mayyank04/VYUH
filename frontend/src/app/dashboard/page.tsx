"use client";

import React from "react";
import Link from "next/link";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ServiceStatusPanel } from "@/components/ServiceStatusPanel";
import { useAuth } from "@/context/AuthContext";
import {
  ArrowRight,
  FileCheck2,
  FileSpreadsheet,
  Gauge,
  Globe,
  Key,
  PhoneCall,
  Radio,
  Search,
  Share2,
  ShieldAlert,
  Workflow,
} from "lucide-react";

export default function DashboardPage() {
  const { user } = useAuth();
  const isAnalystOrAdmin = user?.role === "analyst" || user?.role === "administrator";

  const citizenSteps = [
    {
      step: "1",
      title: "Check a Suspicious URL or Message",
      description:
        "Paste a suspicious link, SMS, or WhatsApp text into the local Threat Scanner to inspect heuristic risk signals before interacting.",
      href: "/scanner",
      cta: "Open Threat Scanner",
      icon: Search,
    },
    {
      step: "2",
      title: "Submit an Incident Report",
      description:
        "Use the 4-step reporting desk to document what happened. Sensitive identifiers like Aadhaar or card numbers are scrubbed automatically.",
      href: "/reports",
      cta: "Report an Incident",
      icon: FileSpreadsheet,
    },
    {
      step: "3",
      title: "Upload Evidence & Track Status",
      description:
        "Open any submitted report to attach screenshots or message captures (encrypted with AES-256-GCM) and track analyst review updates.",
      href: "/reports",
      cta: "View My Reports",
      icon: FileCheck2,
    },
  ];

  const analystWorkspaces = [
    {
      title: "Analyst Triage Queue",
      description: "Review incoming citizen reports, assign priority, and manage lifecycle states.",
      href: "/analyst/reports",
      icon: ShieldAlert,
    },
    {
      title: "Global Evidence Vault",
      description: "Verify SHA-256 integrity and inspect hash-linked chain-of-custody ledgers.",
      href: "/analyst/evidence",
      icon: FileCheck2,
    },
    {
      title: "ThreatGraph Canvas",
      description: "Explore cross-incident entity relationships, paths, and generic-infra dampening.",
      href: "/analyst/threatgraph",
      icon: Share2,
    },
    {
      title: "Campaign Detection",
      description: "Review clustered campaign candidates, supporting pivots, and split/merge actions.",
      href: "/analyst/campaigns",
      icon: Workflow,
    },
    {
      title: "Risk Intelligence",
      description: "Inspect deterministic 0–100 risk scores, factor breakdowns, and overrides.",
      href: "/analyst/risk",
      icon: Gauge,
    },
    {
      title: "External Intelligence",
      description: "Run strictly opt-in, manual indicator lookups across configured providers.",
      href: "/analyst/intelligence",
      icon: Globe,
    },
    {
      title: "Response Desk",
      description: "Coordinate playbooks, Lead Analyst approvals, manual logs, and victim guidance.",
      href: "/analyst/response",
      icon: Radio,
    },
  ];

  return (
    <ProtectedRoute>
      <ApplicationShell>
        <div className="space-y-6 max-w-6xl mx-auto pb-8">
          {/* Operator Greeting Banner */}
          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-accent/15 border border-vyuh-accent/40 text-vyuh-accent">
                  AUTHENTICATED SESSION
                </span>
                <span className="text-[11px] font-mono text-vyuh-text-muted">
                  ROLE: {user?.role.toUpperCase()}
                </span>
              </div>
              <h1 className="text-lg sm:text-xl font-bold tracking-tight text-vyuh-text-primary">
                Welcome, {user?.display_name || "User"}
              </h1>
              <p className="text-xs text-vyuh-text-secondary">
                {isAnalystOrAdmin
                  ? "Select an investigative workspace below to triage reports, inspect ThreatGraph links, or coordinate response cases."
                  : "Check suspicious links, report cyber fraud, upload supporting evidence, or track your existing reports."}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Link
                href="/scanner"
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono font-semibold rounded-sm bg-vyuh-accent text-vyuh-canvas hover:bg-vyuh-accent-hover transition-colors"
              >
                <Search className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Quick Scan</span>
              </Link>
              <Link
                href="/settings"
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono rounded-sm bg-vyuh-surface border border-vyuh-border-hairline hover:border-vyuh-border-strong text-vyuh-text-primary transition-colors"
              >
                <Key className="h-3.5 w-3.5 text-vyuh-accent" aria-hidden="true" />
                <span>Account &amp; Sessions</span>
              </Link>
            </div>
          </div>

          {/* Account Summary Strip */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 font-mono text-xs">
            <div className="border border-vyuh-border-hairline bg-vyuh-surface p-3.5 rounded-sm space-y-1">
              <div className="text-[10px] text-vyuh-text-muted uppercase">Account Role</div>
              <div className="text-xs text-vyuh-text-code uppercase font-semibold">
                {user?.role}
              </div>
              <div className="text-[10px] text-vyuh-text-secondary">
                Status: {user?.account_status}
              </div>
            </div>

            <div className="border border-vyuh-border-hairline bg-vyuh-surface p-3.5 rounded-sm space-y-1">
              <div className="text-[10px] text-vyuh-text-muted uppercase">Registered Email</div>
              <div className="text-xs text-vyuh-text-primary truncate">{user?.email}</div>
              <div className="text-[10px] text-vyuh-evidence-verified">Verified Format</div>
            </div>

            <div className="border border-vyuh-border-hairline bg-vyuh-surface p-3.5 rounded-sm space-y-1">
              <div className="text-[10px] text-vyuh-text-muted uppercase">Last Sign-In</div>
              <div className="text-xs text-vyuh-text-primary truncate">
                {user?.last_login_at
                  ? new Date(user.last_login_at).toLocaleString()
                  : "Current Session"}
              </div>
              <div className="text-[10px] text-vyuh-text-secondary">
                HttpOnly Cookie + CSRF Protected
              </div>
            </div>
          </div>

          {/* Role-Specific Primary Workflows */}
          {isAnalystOrAdmin ? (
            <section aria-labelledby="analyst-workspaces-heading" className="space-y-3">
              <h2
                id="analyst-workspaces-heading"
                className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary"
              >
                Analyst &amp; Investigation Workspaces
              </h2>
              <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm divide-y divide-vyuh-border-subtle">
                {analystWorkspaces.map((item) => {
                  const Icon = item.icon;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className="p-4 flex items-center justify-between gap-4 hover:bg-vyuh-surface-hover transition-colors"
                    >
                      <div className="flex items-start space-x-3">
                        <Icon className="h-4 w-4 text-vyuh-accent shrink-0 mt-0.5" aria-hidden="true" />
                        <div className="space-y-0.5">
                          <div className="text-sm font-semibold text-vyuh-text-primary">
                            {item.title}
                          </div>
                          <p className="text-xs text-vyuh-text-secondary">{item.description}</p>
                        </div>
                      </div>
                      <ArrowRight className="h-4 w-4 text-vyuh-text-muted shrink-0" aria-hidden="true" />
                    </Link>
                  );
                })}
              </div>
            </section>
          ) : (
            <section aria-labelledby="citizen-guide-heading" className="space-y-3">
              <h2
                id="citizen-guide-heading"
                className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary"
              >
                What You Can Do Here
              </h2>
              <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm divide-y divide-vyuh-border-subtle">
                {citizenSteps.map((item) => {
                  const Icon = item.icon;
                  return (
                    <div
                      key={item.step}
                      className="p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                    >
                      <div className="flex items-start space-x-3">
                        <span className="h-6 w-6 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline flex items-center justify-center text-xs font-mono font-bold text-vyuh-accent shrink-0">
                          {item.step}
                        </span>
                        <div className="space-y-1">
                          <div className="flex items-center space-x-2">
                            <Icon className="h-3.5 w-3.5 text-vyuh-text-secondary" aria-hidden="true" />
                            <h3 className="text-sm font-semibold text-vyuh-text-primary">
                              {item.title}
                            </h3>
                          </div>
                          <p className="text-xs text-vyuh-text-secondary max-w-2xl leading-relaxed">
                            {item.description}
                          </p>
                        </div>
                      </div>
                      <Link
                        href={item.href}
                        className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono font-medium rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline hover:border-vyuh-border-strong text-vyuh-text-primary shrink-0 self-start sm:self-center transition-colors"
                      >
                        <span>{item.cta}</span>
                        <ArrowRight className="h-3 w-3 text-vyuh-accent" aria-hidden="true" />
                      </Link>
                    </div>
                  );
                })}
              </div>
            </section>
          )}

          {/* Bottom Split: Official Resources + Live Backend Telemetry */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 space-y-3">
              <div className="flex items-center space-x-2 pb-2 border-b border-vyuh-border-subtle">
                <PhoneCall className="h-4 w-4 text-vyuh-accent" aria-hidden="true" />
                <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary">
                  Official Cybercrime Assistance Resources
                </h2>
              </div>
              <p className="text-xs text-vyuh-text-secondary leading-relaxed">
                VYUH assists with evidence preservation and threat analysis, but does not replace
                official banking fraud desks or law enforcement. If money has been debited or an
                account compromised:
              </p>
              <ul className="space-y-1.5 text-xs text-vyuh-text-secondary font-mono">
                <li>
                  &bull; India National Cybercrime Helpline:{" "}
                  <strong className="text-vyuh-text-primary">1930</strong>
                </li>
                <li>
                  &bull; National Cybercrime Reporting Portal:{" "}
                  <span className="text-vyuh-text-code">cybercrime.gov.in</span>
                </li>
                <li>&bull; Contact your bank immediately to freeze affected UPI IDs or cards.</li>
              </ul>
            </div>

            <ServiceStatusPanel />
          </div>
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

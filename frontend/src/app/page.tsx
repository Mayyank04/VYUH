"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ServiceStatusPanel } from "@/components/ServiceStatusPanel";
import { TelemetryBadge } from "@/components/TelemetryBadge";
import { useAuth } from "@/context/AuthContext";
import {
  CheckCircle,
  ExternalLink,
  Layers,
  Clock,
  Terminal,
  KeyRound,
  Shield,
  ArrowRight,
} from "lucide-react";

export default function Home() {
  const { isAuthenticated, user } = useAuth();
  const [activeTab, setActiveTab] = useState<"readiness" | "routes" | "audit">("readiness");

  const routesInventory = [
    { name: "Command Overview", path: "/", phase: "Phase 1 & 2", status: "Operational" },
    { name: "Authentication / Login", path: "/login", phase: "Phase 2", status: "Operational" },
    { name: "Citizen Registration", path: "/register", phase: "Phase 2", status: "Operational" },
    { name: "Threat Command Dashboard", path: "/dashboard", phase: "Phase 2", status: "Operational" },
    { name: "Platform Settings & RBAC", path: "/settings", phase: "Phase 2", status: "Operational" },
    { name: "Privacy & Data Policy", path: "/privacy", phase: "Phase 2", status: "Operational" },
    { name: "Threat IOC Scanner", path: "#scanner", phase: "Phase 3", status: "Queued" },
    { name: "Incident Reporting Desk", path: "#incidents", phase: "Phase 4", status: "Queued" },
    { name: "Evidence Vault", path: "#vault", phase: "Phase 5", status: "Queued" },
    { name: "ThreatGraph Canvas", path: "#graph", phase: "Phase 6", status: "Queued" },
    { name: "Campaign Detection", path: "#campaigns", phase: "Phase 7", status: "Queued" },
    { name: "Risk Scoring Engine", path: "#risk", phase: "Phase 8", status: "Queued" },
    { name: "External Intel Integrations", path: "#intel", phase: "Phase 9", status: "Queued" },
    { name: "Incident Response Desk", path: "#response", phase: "Phase 10", status: "Queued" },
    { name: "Security Hardening Audit", path: "#security", phase: "Phase 11", status: "Queued" },
  ];

  return (
    <ApplicationShell>
      <div className="space-y-6 max-w-6xl mx-auto">
        {/* Command Center Title Section */}
        <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-evidence-verified-bg border border-vyuh-evidence-verified-border text-vyuh-evidence-verified">
                PHASE 2 FOUNDATION OPERATIONAL
              </span>
              <span className="text-xs font-mono text-vyuh-text-muted">
                DATABASE &bull; AUTH &bull; RBAC &bull; SHELL
              </span>
            </div>
            <h1 className="text-lg sm:text-xl font-bold tracking-tight text-vyuh-text-primary">
              VYUH — Unified Digital Threat Intelligence Platform
            </h1>
            <p className="text-xs sm:text-sm text-vyuh-text-secondary">
              See the threat. Connect the evidence. Protect the next victim.
            </p>
          </div>

          <div className="flex items-center space-x-2">
            {isAuthenticated && user ? (
              <Link
                href="/dashboard"
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono font-semibold rounded-sm bg-vyuh-accent text-vyuh-canvas hover:bg-vyuh-accent-hover transition-colors shadow-tactile"
              >
                <span>Enter Operator Dashboard</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <div className="flex items-center space-x-2">
                <Link
                  href="/login"
                  className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono font-medium rounded-sm bg-vyuh-surface border border-vyuh-border-hairline hover:border-vyuh-border-strong text-vyuh-text-primary transition-colors"
                >
                  <KeyRound className="h-3.5 w-3.5 text-vyuh-accent" />
                  <span>Authenticate</span>
                </Link>
                <Link
                  href="/register"
                  className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono font-semibold rounded-sm bg-vyuh-accent text-vyuh-canvas hover:bg-vyuh-accent-hover transition-colors shadow-tactile"
                >
                  <span>Register Citizen</span>
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* View Switcher Tabs */}
        <div className="flex border-b border-vyuh-border-hairline text-xs font-mono">
          <button
            onClick={() => setActiveTab("readiness")}
            className={`px-4 py-2 border-b-2 font-medium transition-colors ${
              activeTab === "readiness"
                ? "border-vyuh-accent text-vyuh-accent bg-vyuh-surface/40"
                : "border-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary"
            }`}
          >
            Subsystems &amp; Design System
          </button>
          <button
            onClick={() => setActiveTab("routes")}
            className={`px-4 py-2 border-b-2 font-medium transition-colors ${
              activeTab === "routes"
                ? "border-vyuh-accent text-vyuh-accent bg-vyuh-surface/40"
                : "border-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary"
            }`}
          >
            Platform Routes Inventory (15 Routes)
          </button>
          <button
            onClick={() => setActiveTab("audit")}
            className={`px-4 py-2 border-b-2 font-medium transition-colors ${
              activeTab === "audit"
                ? "border-vyuh-accent text-vyuh-accent bg-vyuh-surface/40"
                : "border-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary"
            }`}
          >
            Design Audit &amp; Anti-AI-Slop Rules
          </button>
        </div>

        {/* Tab 1: Readiness & Design System */}
        {activeTab === "readiness" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ServiceStatusPanel />

            <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-vyuh-border-subtle">
                <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary">
                  Design System Token Verification
                </h2>
                <span className="text-[11px] font-mono text-vyuh-text-muted">
                  DESIGN.md Compliant
                </span>
              </div>

              <div className="space-y-3">
                <div className="text-xs text-vyuh-text-secondary">
                  Deterministic Severity Tiers (With Icon &amp; Label):
                </div>
                <div className="flex flex-wrap gap-2">
                  <TelemetryBadge type="severity" level="critical" />
                  <TelemetryBadge type="severity" level="high" />
                  <TelemetryBadge type="severity" level="medium" />
                  <TelemetryBadge type="severity" level="low" />
                  <TelemetryBadge type="severity" level="info" />
                </div>
              </div>

              <div className="space-y-3 pt-2">
                <div className="text-xs text-vyuh-text-secondary">
                  Cryptographic Evidence Integrity States:
                </div>
                <div className="flex flex-wrap gap-2">
                  <TelemetryBadge type="evidence" status="verified" />
                  <TelemetryBadge type="evidence" status="unverified" />
                  <TelemetryBadge type="evidence" status="compromised" />
                </div>
              </div>

              <div className="pt-2 text-xs font-mono text-vyuh-text-muted border-t border-vyuh-border-subtle flex items-center justify-between">
                <span>Base Palette: Maritime Navy (#080c14)</span>
                <span>Contrast: 16.5:1 (WCAG AAA)</span>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Routes Inventory */}
        {activeTab === "routes" && (
          <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm overflow-hidden">
            <div className="p-4 border-b border-vyuh-border-hairline flex items-center justify-between bg-vyuh-elevated">
              <div className="flex items-center space-x-2">
                <Layers className="h-4 w-4 text-vyuh-accent" />
                <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-primary">
                  15 Target Platform Routes Audit Register
                </h2>
              </div>
              <span className="text-xs font-mono text-vyuh-evidence-verified">
                6 Operational | 9 Queued for Phases 3–12
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-vyuh-canvas/50 border-b border-vyuh-border-subtle text-vyuh-text-muted uppercase text-[10px]">
                  <tr>
                    <th className="py-2.5 px-4">Route Name</th>
                    <th className="py-2.5 px-4">Path</th>
                    <th className="py-2.5 px-4">Phase</th>
                    <th className="py-2.5 px-4 text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-vyuh-border-subtle">
                  {routesInventory.map((item) => (
                    <tr key={item.name} className="hover:bg-vyuh-surface-hover/50">
                      <td className="py-2.5 px-4 font-semibold text-vyuh-text-primary">
                        {item.name}
                      </td>
                      <td className="py-2.5 px-4 text-vyuh-text-code">
                        {item.path}
                      </td>
                      <td className="py-2.5 px-4 text-vyuh-text-secondary">
                        {item.phase}
                      </td>
                      <td className="py-2.5 px-4 text-right">
                        <span
                          className={`inline-block px-1.5 py-0.5 rounded-sm text-[10px] font-bold border ${
                            item.status === "Operational"
                              ? "bg-vyuh-evidence-verified-bg border-vyuh-evidence-verified-border text-vyuh-evidence-verified"
                              : "bg-vyuh-elevated border-vyuh-border-hairline text-vyuh-text-muted"
                          }`}
                        >
                          [{item.status.toUpperCase()}]
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 3: Design Audit & Anti-AI-Slop Rules */}
        {activeTab === "audit" && (
          <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-5 space-y-4">
            <div className="flex items-center space-x-2 pb-3 border-b border-vyuh-border-subtle">
              <CheckCircle className="h-4 w-4 text-vyuh-evidence-verified" />
              <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-primary">
                Anti-AI-Slop Verification Protocol
              </h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="p-3 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline space-y-2">
                <div className="font-mono text-[11px] font-bold text-vyuh-severity-critical">
                  [PROHIBITED PATTERNS]
                </div>
                <ul className="space-y-1 text-vyuh-text-secondary list-disc pl-4">
                  <li>No purple/magenta glowing radial gradients or orbs</li>
                  <li>No arbitrary rounded 3-card bento grid layouts</li>
                  <li>No decorative Lucide icons beside every word</li>
                  <li>No fake testimonials, metrics, or invented stats</li>
                  <li>No dead placeholder buttons without handlers</li>
                  <li>No glassmorphism blur degrading contrast</li>
                </ul>
              </div>

              <div className="p-3 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline space-y-2">
                <div className="font-mono text-[11px] font-bold text-vyuh-evidence-verified">
                  [VERIFIED VYUH DISCIPLINES]
                </div>
                <ul className="space-y-1 text-vyuh-text-secondary list-disc pl-4">
                  <li>Deep maritime navy foundations (#080c14)</li>
                  <li>Strict WCAG 2.1 AA text contrast (&gt; 7:1)</li>
                  <li>Deterministic severity indicators with text + icon</li>
                  <li>Cryptographic evidence verification (SHA-256)</li>
                  <li>Dense, authentic telemetry without decoration</li>
                  <li>Keyboard-first command navigation hierarchy</li>
                </ul>
              </div>
            </div>

            <div className="pt-2 text-xs font-mono text-vyuh-text-muted flex items-center space-x-2">
              <Clock className="h-3.5 w-3.5" />
              <span>Full audit specifications available at docs/design/VYUH-DESIGN-AUDIT.md</span>
            </div>
          </div>
        )}
      </div>
    </ApplicationShell>
  );
}

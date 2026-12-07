"use client";

import React, { useState } from "react";
import { scanMessage } from "@/lib/scannerApi";
import type { ScanResult } from "@/types/scanner";
import { Badge, BadgeTone } from "@/components/ui/Badge";
import { AlertBanner } from "@/components/ui/AlertBanner";
import { Loader2, Search, Share2 } from "lucide-react";

const SYNTHETIC_SAMPLES = [
  {
    label: "Synthetic KYC SMS Lure",
    text: "URGENT: Your bank KYC is suspended. Update within 2 hours at http://verify-kyc-portal.example/kyc-update or send Rs 1 to demo-upi@example to avoid account block.",
  },
  {
    label: "Synthetic Delivery Notice",
    text: "Your parcel #IN-88412 could not be delivered due to incomplete address. Confirm delivery details at http://parcel-reschedule-track.example/confirm",
  },
];

interface DemoNode {
  id: string;
  label: string;
  type: string;
  note: string;
  dampened?: boolean;
  connections: string[];
}

const SYNTHETIC_GRAPH_NODES: DemoNode[] = [
  {
    id: "dom",
    label: "verify-kyc-portal[.]example",
    type: "Domain (High Specificity)",
    note: "Shared across 3 synthetic reports (DEMO01, DEMO02, DEMO03). Primary campaign pivot.",
    connections: ["inc1", "inc2", "upi"],
  },
  {
    id: "upi",
    label: "demo-upi@example",
    type: "UPI Identifier",
    note: "Payment handle referenced in synthetic KYC lure and linked to DEMO01 and DEMO03.",
    connections: ["dom", "inc1"],
  },
  {
    id: "inc1",
    label: "VYUH-2026-DEMO01",
    type: "Incident Report",
    note: "Synthetic citizen report containing SMS capture and payment-lure URL.",
    connections: ["dom", "upi", "gen"],
  },
  {
    id: "gen",
    label: "gmail[.]com",
    type: "Generic Provider (Dampened)",
    note: "Flagged as commodity infrastructure so unrelated reports sharing gmail.com do not falsely cluster.",
    dampened: true,
    connections: ["inc1"],
  },
];

const RISK_TONE: Record<string, BadgeTone> = {
  critical: "critical",
  high: "high",
  moderate: "medium",
  low: "low",
  informational: "info",
};

export function InteractiveProductDemo() {
  const [activeTab, setActiveTab] = useState<"scanner" | "graph">("scanner");
  const [messageText, setMessageText] = useState(SYNTHETIC_SAMPLES[0].text);
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<ScanResult | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string>("dom");

  const handleRunScan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!messageText.trim()) return;
    setScanning(true);
    setScanError(null);
    try {
      const result = await scanMessage(messageText.trim());
      setScanResult(result);
    } catch (err) {
      setScanError(
        err instanceof Error
          ? err.message
          : "Unable to reach the scanner service. Please verify the backend API is running."
      );
    } finally {
      setScanning(false);
    }
  };

  const selectedNode =
    SYNTHETIC_GRAPH_NODES.find((n) => n.id === selectedNodeId) || SYNTHETIC_GRAPH_NODES[0];

  return (
    <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-md shadow-card overflow-hidden">
      {/* Demo Header & Mode Tabs */}
      <div className="border-b border-vyuh-border-subtle bg-vyuh-base px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setActiveTab("scanner")}
            className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${
              activeTab === "scanner"
                ? "bg-vyuh-surface text-vyuh-text-primary border border-vyuh-border-hairline shadow-tactile"
                : "text-vyuh-text-secondary hover:text-vyuh-text-primary"
            }`}
          >
            Live Message Scanner
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("graph")}
            className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${
              activeTab === "graph"
                ? "bg-vyuh-surface text-vyuh-text-primary border border-vyuh-border-hairline shadow-tactile"
                : "text-vyuh-text-secondary hover:text-vyuh-text-primary"
            }`}
          >
            Sample ThreatGraph
          </button>
        </div>
        <span className="text-[11px] font-mono text-vyuh-text-muted">
          Synthetic Demo Data Only
        </span>
      </div>

      {activeTab === "scanner" ? (
        <div className="p-5 space-y-4">
          <form onSubmit={handleRunScan} className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label
                htmlFor="demo-message-input"
                className="text-xs font-medium text-vyuh-text-primary"
              >
                Suspicious message text (evaluated locally via VYUH Scanner API)
              </label>
              <div className="flex flex-wrap gap-1.5">
                {SYNTHETIC_SAMPLES.map((s) => (
                  <button
                    key={s.label}
                    type="button"
                    onClick={() => setMessageText(s.text)}
                    className="text-[11px] px-2 py-1 rounded border border-vyuh-border-subtle bg-vyuh-base hover:bg-vyuh-surface-hover text-vyuh-text-secondary transition-colors"
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            </div>

            <textarea
              id="demo-message-input"
              rows={3}
              value={messageText}
              onChange={(e) => setMessageText(e.target.value)}
              className="w-full p-3 text-sm rounded border border-vyuh-border-hairline bg-vyuh-canvas text-vyuh-text-primary focus:border-vyuh-border-focus focus:outline-none"
              placeholder="Paste a suspicious SMS or message..."
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="text-[11px] text-vyuh-text-muted">
                Static heuristic analysis only. Never opens links or guarantees safety.
              </span>
              <button
                type="submit"
                disabled={scanning || !messageText.trim()}
                className="h-9 inline-flex items-center gap-2 px-4 rounded bg-vyuh-accent hover:bg-vyuh-accent-hover disabled:opacity-50 text-white text-xs font-medium transition-colors"
              >
                {scanning ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                    <span>Scanning...</span>
                  </>
                ) : (
                  <>
                    <Search className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Run Live Scan</span>
                  </>
                )}
              </button>
            </div>
          </form>

          {scanError && <AlertBanner tone="error" message={scanError} />}

          {scanResult && (
            <div className="border border-vyuh-border-subtle bg-vyuh-base rounded p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge tone={RISK_TONE[scanResult.risk_level] || "info"} showIcon>
                    {scanResult.risk_level.toUpperCase()}
                  </Badge>
                  <span className="text-xs font-mono text-vyuh-text-code">
                    Score: {scanResult.risk_score} / 100
                  </span>
                </div>
                <span className="text-xs text-vyuh-text-muted">
                  Confidence: {scanResult.confidence}
                </span>
              </div>

              <p className="text-xs text-vyuh-text-secondary leading-relaxed">
                {scanResult.summary}
              </p>

              {scanResult.findings.length > 0 && (
                <div className="space-y-1.5 pt-1">
                  <div className="text-[11px] font-medium text-vyuh-text-primary">
                    Triggered Rules ({scanResult.findings.length})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {scanResult.findings.slice(0, 4).map((f, i) => (
                      <span
                        key={i}
                        className="text-[11px] px-2 py-0.5 rounded bg-vyuh-surface border border-vyuh-border-subtle text-vyuh-text-secondary"
                      >
                        {f.title} (+{f.score_contribution})
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      ) : (
        <div className="p-5 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-medium text-vyuh-text-primary">
              <Share2 className="h-4 w-4 text-vyuh-accent" aria-hidden="true" />
              <span>Interactive Synthetic Entity Trail (Click any node)</span>
            </div>
            <span className="text-[11px] text-vyuh-text-muted">
              Associations show overlap, not legal attribution
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {SYNTHETIC_GRAPH_NODES.map((node) => {
              const active = node.id === selectedNodeId;
              return (
                <button
                  key={node.id}
                  type="button"
                  onClick={() => setSelectedNodeId(node.id)}
                  className={`text-left p-3 rounded border transition-colors ${
                    active
                      ? "bg-vyuh-accent-subtle border-vyuh-accent text-vyuh-text-primary"
                      : "bg-vyuh-canvas border-vyuh-border-subtle hover:border-vyuh-border-strong text-vyuh-text-secondary"
                  }`}
                >
                  <div className="text-xs font-mono font-medium text-vyuh-text-primary truncate">
                    {node.label}
                  </div>
                  <div className="text-[11px] text-vyuh-text-muted mt-0.5">{node.type}</div>
                </button>
              );
            })}
          </div>

          <div className="border border-vyuh-border-subtle bg-vyuh-base rounded p-4 space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-mono font-semibold text-vyuh-text-code">
                {selectedNode.label}
              </span>
              <Badge tone={selectedNode.dampened ? "neutral" : "info"}>
                {selectedNode.dampened ? "Dampened" : "Active Pivot"}
              </Badge>
            </div>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              {selectedNode.note}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

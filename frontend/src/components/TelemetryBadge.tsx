"use client";

import React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, XCircle } from "lucide-react";

export type SeverityLevel = "critical" | "high" | "medium" | "low" | "info";
export type EvidenceStatus = "verified" | "unverified" | "compromised";

interface TelemetryBadgeProps {
  type: "severity" | "evidence";
  level?: SeverityLevel;
  status?: EvidenceStatus;
  label?: string;
}

export function TelemetryBadge({ type, level = "info", status = "unverified", label }: TelemetryBadgeProps) {
  if (type === "severity") {
    const config = {
      critical: {
        bg: "bg-vyuh-severity-critical-bg",
        border: "border-vyuh-severity-critical-border",
        text: "text-vyuh-severity-critical",
        icon: AlertCircle,
        defaultLabel: "CRITICAL",
      },
      high: {
        bg: "bg-vyuh-severity-high-bg",
        border: "border-vyuh-severity-high-border",
        text: "text-vyuh-severity-high",
        icon: AlertTriangle,
        defaultLabel: "HIGH",
      },
      medium: {
        bg: "bg-vyuh-severity-medium-bg",
        border: "border-vyuh-severity-medium-border",
        text: "text-vyuh-severity-medium",
        icon: AlertTriangle,
        defaultLabel: "MEDIUM",
      },
      low: {
        bg: "bg-vyuh-severity-low-bg",
        border: "border-vyuh-severity-low-border",
        text: "text-vyuh-severity-low",
        icon: Info,
        defaultLabel: "LOW",
      },
      info: {
        bg: "bg-vyuh-severity-info-bg",
        border: "border-vyuh-severity-info-border",
        text: "text-vyuh-severity-info",
        icon: Info,
        defaultLabel: "INFO",
      },
    }[level];

    const Icon = config.icon;

    return (
      <span
        className={`inline-flex items-center space-x-1 px-1.5 py-0.5 rounded-sm text-[10px] font-mono font-bold border ${config.bg} ${config.border} ${config.text}`}
      >
        <Icon className="h-3 w-3" aria-hidden="true" />
        <span>[{label || config.defaultLabel}]</span>
      </span>
    );
  }

  const evidenceConfig = {
    verified: {
      bg: "bg-vyuh-evidence-verified-bg",
      border: "border-vyuh-evidence-verified-border",
      text: "text-vyuh-evidence-verified",
      icon: CheckCircle2,
      defaultLabel: "VERIFIED",
    },
    unverified: {
      bg: "bg-vyuh-evidence-unverified-bg",
      border: "border-vyuh-evidence-unverified-border",
      text: "text-vyuh-evidence-unverified",
      icon: AlertTriangle,
      defaultLabel: "UNVERIFIED",
    },
    compromised: {
      bg: "bg-vyuh-severity-critical-bg",
      border: "border-vyuh-severity-critical-border",
      text: "text-vyuh-severity-critical",
      icon: XCircle,
      defaultLabel: "COMPROMISED",
    },
  }[status];

  const Icon = evidenceConfig.icon;

  return (
    <span
      className={`inline-flex items-center space-x-1 px-1.5 py-0.5 rounded-sm text-[10px] font-mono font-bold border ${evidenceConfig.bg} ${evidenceConfig.border} ${evidenceConfig.text}`}
    >
      <Icon className="h-3 w-3" aria-hidden="true" />
      <span>{label || evidenceConfig.defaultLabel}</span>
    </span>
  );
}

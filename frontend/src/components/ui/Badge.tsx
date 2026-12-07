"use client";

import React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, ShieldAlert } from "lucide-react";

export type BadgeTone = "critical" | "high" | "medium" | "low" | "info" | "success" | "warning" | "neutral";

interface BadgeProps {
  tone?: BadgeTone;
  children: React.ReactNode;
  showIcon?: boolean;
  className?: string;
}

const TONE_CLASSES: Record<BadgeTone, string> = {
  critical: "bg-vyuh-severity-critical-bg border-vyuh-severity-critical-border text-vyuh-severity-critical",
  high: "bg-vyuh-severity-high-bg border-vyuh-severity-high-border text-vyuh-severity-high",
  medium: "bg-vyuh-severity-medium-bg border-vyuh-severity-medium-border text-vyuh-severity-medium",
  low: "bg-vyuh-severity-low-bg border-vyuh-severity-low-border text-vyuh-severity-low",
  info: "bg-vyuh-severity-info-bg border-vyuh-severity-info-border text-vyuh-severity-info",
  success: "bg-vyuh-evidence-verified-bg border-vyuh-evidence-verified-border text-vyuh-evidence-verified",
  warning: "bg-vyuh-evidence-unverified-bg border-vyuh-evidence-unverified-border text-vyuh-evidence-unverified",
  neutral: "bg-vyuh-base border-vyuh-border-hairline text-vyuh-text-secondary",
};

const TONE_ICONS: Record<BadgeTone, React.ElementType | null> = {
  critical: ShieldAlert,
  high: AlertTriangle,
  medium: AlertCircle,
  low: Info,
  info: Info,
  success: CheckCircle2,
  warning: AlertTriangle,
  neutral: null,
};

export function Badge({ tone = "neutral", children, showIcon = false, className = "" }: BadgeProps) {
  const Icon = showIcon ? TONE_ICONS[tone] : null;
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-medium rounded border ${TONE_CLASSES[tone]} ${className}`}
    >
      {Icon && <Icon className="h-3 w-3 shrink-0" aria-hidden="true" />}
      <span>{children}</span>
    </span>
  );
}

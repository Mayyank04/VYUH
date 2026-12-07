"use client";

import React from "react";
import { AlertCircle, CheckCircle2, Info, AlertTriangle } from "lucide-react";

interface AlertBannerProps {
  tone?: "error" | "success" | "warning" | "info";
  title?: string;
  message: string;
  action?: React.ReactNode;
}

const STYLES = {
  error: "bg-vyuh-severity-critical-bg border-vyuh-severity-critical-border text-vyuh-severity-critical",
  success: "bg-vyuh-evidence-verified-bg border-vyuh-evidence-verified-border text-vyuh-evidence-verified",
  warning: "bg-vyuh-evidence-unverified-bg border-vyuh-evidence-unverified-border text-vyuh-evidence-unverified",
  info: "bg-vyuh-severity-info-bg border-vyuh-severity-info-border text-vyuh-text-secondary",
};

const ICONS = {
  error: AlertCircle,
  success: CheckCircle2,
  warning: AlertTriangle,
  info: Info,
};

export function AlertBanner({ tone = "info", title, message, action }: AlertBannerProps) {
  const Icon = ICONS[tone];
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={`border rounded-md p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs sm:text-sm ${STYLES[tone]}`}
    >
      <div className="flex items-start gap-2.5">
        <Icon className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
        <div className="space-y-0.5">
          {title && <div className="font-semibold">{title}</div>}
          <div>{message}</div>
        </div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

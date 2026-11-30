"use client";

import React from "react";
import { Shield, Activity, Terminal } from "lucide-react";

interface HeaderProps {
  operationalStatus?: string;
  activePhase?: string;
}

export function CommandCenterHeader({
  operationalStatus = "SYSTEM STANDBY",
  activePhase = "PHASE 1 OPERATIONAL",
}: HeaderProps) {
  return (
    <header className="border-b border-vyuh-border-hairline bg-vyuh-elevated px-4 py-2.5 flex items-center justify-between">
      <div className="flex items-center space-x-3">
        <div className="flex items-center space-x-2">
          <div className="h-6 w-6 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline flex items-center justify-center text-vyuh-accent">
            <Shield className="h-3.5 w-3.5" aria-hidden="true" />
          </div>
          <span className="font-mono text-sm font-bold tracking-wider text-vyuh-text-primary">
            VYUH
          </span>
        </div>
        <span className="text-vyuh-border-strong" aria-hidden="true">|</span>
        <span className="text-xs font-mono text-vyuh-text-secondary hidden sm:inline">
          THREAT INTELLIGENCE &amp; EVIDENCE COMMAND
        </span>
      </div>

      <div className="flex items-center space-x-3 text-xs font-mono">
        <div className="flex items-center space-x-1.5 px-2 py-1 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-secondary">
          <Activity className="h-3 w-3 text-vyuh-evidence-verified" aria-hidden="true" />
          <span className="text-[11px] font-semibold text-vyuh-text-primary">{operationalStatus}</span>
        </div>
        <div className="hidden md:flex items-center space-x-1.5 px-2 py-1 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-accent">
          <Terminal className="h-3 w-3" aria-hidden="true" />
          <span className="text-[11px] font-semibold">{activePhase}</span>
        </div>
      </div>
    </header>
  );
}

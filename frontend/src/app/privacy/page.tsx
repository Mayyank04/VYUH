"use client";

import React from "react";
import { ApplicationShell } from "@/components/ApplicationShell";
import { Lock, ShieldCheck, Database, EyeOff, FileText, CheckCircle2 } from "lucide-react";

export default function PrivacyPage() {
  return (
    <ApplicationShell>
      <div className="space-y-6 max-w-4xl mx-auto">
        {/* Header */}
        <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-4 sm:p-5 space-y-1">
          <div className="flex items-center space-x-2 text-[10px] font-mono font-bold text-vyuh-accent">
            <Lock className="h-3.5 w-3.5" />
            <span>TRANSPARENCY &amp; DATA PRIVACY CHARTER</span>
          </div>
          <h1 className="text-lg sm:text-xl font-bold tracking-tight text-vyuh-text-primary">
            Data Minimization, Security &amp; Forensic Privacy Policy
          </h1>
          <p className="text-xs text-vyuh-text-secondary font-mono">
            VYUH is engineered as a local-first, privacy-conscious digital threat intelligence platform.
          </p>
        </div>

        {/* Core Declarations Grid */}
        <div className="space-y-4">
          {/* Section 1 */}
          <div className="border border-vyuh-border-hairline bg-vyuh-surface p-5 rounded-sm space-y-2">
            <div className="flex items-center space-x-2 text-xs font-mono font-semibold text-vyuh-text-primary">
              <Database className="h-4 w-4 text-vyuh-accent" />
              <h2>1. What Data VYUH Collects &amp; Stores</h2>
            </div>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              We strictly adhere to data minimization principles. In Phase 2, the system stores only:
            </p>
            <ul className="text-xs text-vyuh-text-secondary space-y-1.5 list-disc pl-5 font-mono">
              <li><strong className="text-vyuh-text-primary">Account Credentials:</strong> Email address, normalized RFC representation, display name, and an Argon2id cryptographic password hash. Plaintext passwords are never retained or logged.</li>
              <li><strong className="text-vyuh-text-primary">Server-Side Sessions:</strong> Cryptographically generated session token SHA-256 hashes, creation and expiration timestamps. Raw session tokens exist only inside HttpOnly browser cookies.</li>
              <li><strong className="text-vyuh-text-primary">Security Audit Logs:</strong> Timestamped security events (registration, logins, session revocations, role checks) containing actor IDs and event outcomes to detect brute-force abuse.</li>
            </ul>
          </div>

          {/* Section 2 */}
          <div className="border border-vyuh-border-hairline bg-vyuh-surface p-5 rounded-sm space-y-2">
            <div className="flex items-center space-x-2 text-xs font-mono font-semibold text-vyuh-text-primary">
              <EyeOff className="h-4 w-4 text-vyuh-evidence-verified" />
              <h2>2. Zero External Telemetry Commitment</h2>
            </div>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              VYUH operates with zero unprompted outbound network telemetry. No analytical trackers, third-party user tracking pixels, commercial ad networks, or external AI services are invoked without explicit operator configuration. All database transactions and session validations occur within your local host or authorized enterprise infrastructure.
            </p>
          </div>

          {/* Section 3 */}
          <div className="border border-vyuh-border-hairline bg-vyuh-surface p-5 rounded-sm space-y-2">
            <div className="flex items-center space-x-2 text-xs font-mono font-semibold text-vyuh-text-primary">
              <ShieldCheck className="h-4 w-4 text-vyuh-accent" />
              <h2>3. Future Evidence Vault &amp; PII Scrubbing (Roadmap)</h2>
            </div>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              In future phases (Phase 4 Incident Reporting and Phase 5 Evidence Vault), all citizen-submitted fraud evidence will undergo automated PII redaction (removing personal phone numbers, bank accounts, and addresses) before being indexed into the shared ThreatGraph. Only cryptographic indicator hashes (SHA-256) will be correlated across investigations.
            </p>
          </div>

          {/* Section 4 */}
          <div className="border border-vyuh-border-hairline bg-vyuh-surface p-5 rounded-sm space-y-2">
            <div className="flex items-center space-x-2 text-xs font-mono font-semibold text-vyuh-text-primary">
              <FileText className="h-4 w-4 text-vyuh-text-muted" />
              <h2>4. Current Limitations &amp; Retention Schedules</h2>
            </div>
            <div className="text-xs text-vyuh-text-secondary space-y-1.5 font-mono">
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="h-3.5 w-3.5 text-vyuh-accent shrink-0 mt-0.5" />
                <span>Sessions automatically expire after 7 days of inactivity.</span>
              </div>
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="h-3.5 w-3.5 text-vyuh-accent shrink-0 mt-0.5" />
                <span>Self-service account deletion will be introduced with database cascading soft-delete in Phase 11.</span>
              </div>
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="h-3.5 w-3.5 text-vyuh-accent shrink-0 mt-0.5" />
                <span>Audit logs are preserved for operational security review and cannot be modified through the application interface.</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </ApplicationShell>
  );
}

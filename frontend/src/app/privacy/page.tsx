"use client";

import React from "react";
import { ApplicationShell } from "@/components/ApplicationShell";
import { Lock, ShieldCheck, Database, EyeOff, FileText, CheckCircle2 } from "lucide-react";

export default function PrivacyPage() {
  return (
    <ApplicationShell>
      <div className="space-y-6 max-w-4xl mx-auto pb-8">
        {/* Header */}
        <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-4 sm:p-5 space-y-1">
          <div className="flex items-center space-x-2 text-[10px] font-mono font-bold text-vyuh-accent">
            <Lock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>TRANSPARENCY &amp; DATA PRIVACY CHARTER</span>
          </div>
          <h1 className="text-lg sm:text-xl font-bold tracking-tight text-vyuh-text-primary">
            Data Minimization, Security &amp; Evidence Privacy Policy
          </h1>
          <p className="text-xs text-vyuh-text-secondary font-mono">
            VYUH is built around privacy-conscious data handling, role isolation, and explicit consent.
          </p>
        </div>

        <div className="space-y-4">
          {/* Section 1 */}
          <div className="border border-vyuh-border-hairline bg-vyuh-surface p-5 rounded-sm space-y-2">
            <div className="flex items-center space-x-2 text-xs font-mono font-semibold text-vyuh-text-primary">
              <Database className="h-4 w-4 text-vyuh-accent" aria-hidden="true" />
              <h2>1. What Data VYUH Collects &amp; Stores</h2>
            </div>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              VYUH collects only the information needed to authenticate your account, analyze
              submitted indicators, and preserve incident evidence:
            </p>
            <ul className="text-xs text-vyuh-text-secondary space-y-1.5 list-disc pl-5 font-mono">
              <li>
                <strong className="text-vyuh-text-primary">Account Credentials:</strong> Email
                address, normalized email, display name, and an Argon2id password hash. Plaintext
                passwords are never stored or logged.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Server-Side Sessions:</strong> SHA-256
                hashes of session tokens, creation timestamps, and expiration times. Raw session
                tokens are transmitted only via HttpOnly cookies.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Incident Reports:</strong> Structured
                fraud details, timestamps, and defanged technical indicators. Payment card numbers
                and Aadhaar patterns are scrubbed before persistence.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Encrypted Evidence:</strong> Uploaded
                screenshots, emails, and documents stored with AES-256-GCM encryption and an
                append-only SHA-256 hash-linked custody ledger.
              </li>
            </ul>
          </div>

          {/* Section 2 */}
          <div className="border border-vyuh-border-hairline bg-vyuh-surface p-5 rounded-sm space-y-2">
            <div className="flex items-center space-x-2 text-xs font-mono font-semibold text-vyuh-text-primary">
              <EyeOff className="h-4 w-4 text-vyuh-evidence-verified" aria-hidden="true" />
              <h2>2. Who Can Access Your Data &amp; External Intelligence</h2>
            </div>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              Citizens can view only their own incident reports, uploaded evidence, and handed-off
              victim guidance. Authorized analysts and administrators access triage, ThreatGraph,
              Campaign Detection, Risk Scoring, and Response Desk workflows under role-based access
              controls and audit logging.
            </p>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              External threat-intelligence lookups are <strong>disabled by default</strong> and
              never run automatically. When explicitly triggered by an analyst, only sanitized
              technical indicators are queried—never raw victim narratives or personal details.
            </p>
          </div>

          {/* Section 3 */}
          <div className="border border-vyuh-border-hairline bg-vyuh-surface p-5 rounded-sm space-y-2">
            <div className="flex items-center space-x-2 text-xs font-mono font-semibold text-vyuh-text-primary">
              <ShieldCheck className="h-4 w-4 text-vyuh-accent" aria-hidden="true" />
              <h2>3. What Scanning Can and Cannot Establish</h2>
            </div>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              The Threat Scanner evaluates URLs and messages locally using deterministic static
              heuristics without opening target links. A low risk score indicates no known
              heuristic rules matched—it is <strong>not a guarantee of safety</strong>. Similarly,
              ThreatGraph links and campaign clusters reflect shared technical indicators for
              analyst review, not legal attribution.
            </p>
          </div>

          {/* Section 4 */}
          <div className="border border-vyuh-border-hairline bg-vyuh-surface p-5 rounded-sm space-y-2">
            <div className="flex items-center space-x-2 text-xs font-mono font-semibold text-vyuh-text-primary">
              <FileText className="h-4 w-4 text-vyuh-text-muted" aria-hidden="true" />
              <h2>4. Retention, Deletion Requests &amp; Honest Scope</h2>
            </div>
            <div className="text-xs text-vyuh-text-secondary space-y-1.5 font-mono">
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="h-3.5 w-3.5 text-vyuh-accent shrink-0 mt-0.5" aria-hidden="true" />
                <span>Sessions automatically expire after 7 days unless revoked earlier.</span>
              </div>
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="h-3.5 w-3.5 text-vyuh-accent shrink-0 mt-0.5" aria-hidden="true" />
                <span>
                  Citizens can submit evidence deletion requests directly from their report detail
                  view; analysts review requests while preserving audit trail integrity.
                </span>
              </div>
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="h-3.5 w-3.5 text-vyuh-accent shrink-0 mt-0.5" aria-hidden="true" />
                <span>
                  VYUH does not promise absolute anonymity, guaranteed physical media erasure on
                  shared infrastructure, or automated external takedowns.
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </ApplicationShell>
  );
}

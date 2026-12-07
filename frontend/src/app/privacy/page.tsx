"use client";

import React from "react";
import Link from "next/link";
import { ApplicationShell } from "@/components/ApplicationShell";
import { Lock } from "lucide-react";

const PRIVACY_SECTIONS = [
  {
    title: "1. Data Collected",
    body: "VYUH collects only the information required to authenticate users, run threat scans, process incident reports, preserve uploaded evidence, and maintain security audit logs.",
  },
  {
    title: "2. Account Information",
    body: "Registration stores your email address, normalized email, display name, role (defaulting to citizen), and an Argon2id password hash. Plaintext passwords are never stored or logged. Session tokens are stored as SHA-256 hashes and transmitted via HttpOnly cookies.",
  },
  {
    title: "3. Incident Report Information",
    body: "Incident submissions store category, summary, timestamps, channel details, optional loss estimates, and extracted technical indicators (defanged for display).",
  },
  {
    title: "4. Uploaded Evidence",
    body: "Supporting files (such as screenshots, EML files, PDFs, or text captures) are validated by extension and magic bytes, then stored with metadata, SHA-256 digests, and an append-only chain-of-custody log.",
  },
  {
    title: "5. Sensitive-Data Minimisation",
    body: "Before incident persistence, VYUH scans text fields to redact recognized payment card numbers and Aadhaar patterns. You should still avoid entering unnecessary personal or banking secrets.",
  },
  {
    title: "6. Storage and Encryption",
    body: "Evidence files are encrypted at rest using AES-256-GCM authenticated encryption before being written to local storage (development) or private S3-compatible object storage (production).",
  },
  {
    title: "7. Access Controls",
    body: "Server-side role-based access control (RBAC) restricts citizen users to their own reports, evidence, and handed-off victim guidance.",
  },
  {
    title: "8. Analyst Access",
    body: "Authorized analysts and administrators can review submitted reports, verify evidence integrity, explore ThreatGraph relationships, review campaigns, and coordinate Response Desk cases. All privileged actions are recorded in audit logs.",
  },
  {
    title: "9. External Intelligence Consent",
    body: "External intelligence integrations (URLhaus, ThreatFox, AbuseIPDB) are disabled by default. When explicitly enabled and manually triggered by an analyst, only sanitized technical indicators are sent, never raw victim narratives.",
  },
  {
    title: "10. Data Retention",
    body: "Authenticated sessions expire after 7 days unless revoked earlier. Incident and evidence retention schedules follow the operating organization's configured retention policy ([PLACEHOLDER: Insert organization retention schedule]).",
  },
  {
    title: "11. Deletion Requests",
    body: "Citizens can submit an evidence deletion request from their report detail view. Analysts review requests while preserving audit trail integrity. Standard filesystem or object-storage deletion removes active access, but VYUH does not promise guaranteed physical media erasure across backup or cloud infrastructure.",
  },
  {
    title: "12. Third-Party Infrastructure",
    body: "When deployed to cloud infrastructure (such as Vercel for frontend delivery, a persistent Python host for the FastAPI backend, Managed PostgreSQL, and S3-compatible object storage), those infrastructure providers process encrypted or operational data under their respective security controls.",
  },
  {
    title: "13. Security Limitations",
    body: "No software system can guarantee absolute anonymity or complete immunity from compromise. Heuristic scans are not a guarantee of safety, and ThreatGraph links do not constitute legal attribution.",
  },
  {
    title: "14. User Rights and Contact Process",
    body: "You may request review, correction, or deletion of your account or evidence through your account settings or by contacting the platform operator: [PLACEHOLDER: Privacy Officer / privacy-contact@example.com].",
  },
];

export default function PrivacyPage() {
  return (
    <ApplicationShell>
      <div className="max-w-4xl mx-auto space-y-6 pb-10">
        <div className="border border-vyuh-border-subtle bg-vyuh-elevated rounded-md p-5 sm:p-6 space-y-2">
          <div className="flex items-center gap-2 text-xs font-medium text-vyuh-accent">
            <Lock className="h-4 w-4" aria-hidden="true" />
            <span>PRIVACY POLICY &amp; DATA MINIMISATION CHARTER</span>
          </div>
          <h1 className="font-serif text-2xl sm:text-3xl font-medium tracking-tight text-vyuh-text-primary">
            How VYUH Handles Your Information
          </h1>
          <p className="text-sm text-vyuh-text-secondary">
            Accurate overview of data collection, encryption, access controls, and limitations.
          </p>
        </div>

        <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-md divide-y divide-vyuh-border-subtle">
          {PRIVACY_SECTIONS.map((sec) => (
            <section key={sec.title} className="p-5 space-y-1.5">
              <h2 className="text-sm font-semibold text-vyuh-text-primary">{sec.title}</h2>
              <p className="text-sm text-vyuh-text-secondary leading-relaxed">{sec.body}</p>
            </section>
          ))}
        </div>

        <div className="text-xs text-vyuh-text-muted flex items-center justify-between pt-2">
          <Link href="/terms" className="text-vyuh-accent hover:underline">
            View Terms of Service
          </Link>
          <Link href="/" className="hover:text-vyuh-text-primary">
            Return to Home
          </Link>
        </div>
      </div>
    </ApplicationShell>
  );
}

"use client";

import React from "react";
import Link from "next/link";
import { ApplicationShell } from "@/components/ApplicationShell";
import { AlertBanner } from "@/components/ui/AlertBanner";
import { FileText } from "lucide-react";

const TERMS_SECTIONS = [
  {
    title: "1. Acceptance and Eligibility",
    body: "By accessing or using VYUH, you agree to these Terms of Service. You must be legally eligible to enter into a binding agreement under the laws applicable in your jurisdiction, or use the platform under authorized organizational supervision.",
  },
  {
    title: "2. Account Responsibilities",
    body: "You are responsible for maintaining the confidentiality of your login credentials and for all activity occurring under your account. Notify an administrator immediately if you suspect unauthorized access.",
  },
  {
    title: "3. Acceptable Use",
    body: "VYUH is intended solely for lawful cyber-fraud triage, incident documentation, evidence preservation, and authorized threat-intelligence analysis.",
  },
  {
    title: "4. Prohibited Activities",
    body: "You may not upload active malware with the intent to exploit platform infrastructure, submit fabricated reports to harass individuals, probe unauthorized accounts or organizations, or attempt to bypass authentication, RBAC, or CSRF controls.",
  },
  {
    title: "5. User-Submitted Information",
    body: "You retain responsibility for the accuracy of incident descriptions you submit. While VYUH applies automated redaction for recognized payment card and Aadhaar patterns, you should avoid submitting unnecessary sensitive personal data.",
  },
  {
    title: "6. Evidence Submission",
    body: "Uploaded evidence files are encrypted with AES-256-GCM and tracked in an append-only SHA-256 hash-linked custody ledger. Do not upload materials you do not have the legal right to share for investigation.",
  },
  {
    title: "7. Intellectual Property",
    body: "The VYUH software, interface, and documentation are provided under the repository license terms ([PLACEHOLDER: Confirm organization/project license and ownership entity before commercial deployment]).",
  },
  {
    title: "8. Service Limitations",
    body: "Threat Scanner verdicts and Risk Engine scores are deterministic heuristic indicators and are not a guarantee of safety, legal attribution, or complete threat detection. VYUH does not perform automated external takedowns or emergency dispatch.",
  },
  {
    title: "9. Third-Party Services",
    body: "Optional external threat-intelligence integrations (such as URLhaus, ThreatFox, or AbuseIPDB) are disabled by default and governed by those providers' respective terms when explicitly enabled by an administrator.",
  },
  {
    title: "10. Availability",
    body: "VYUH is provided on an as-available basis without an uptime SLA unless covered by a separate written agreement ([PLACEHOLDER: Insert SLA terms if offered]).",
  },
  {
    title: "11. Account Suspension and Termination",
    body: "Administrators may suspend or deactivate accounts that violate these terms, compromise platform security, or abuse reporting workflows.",
  },
  {
    title: "12. Liability Limitations",
    body: "To the maximum extent permitted by law, VYUH contributors and operators are not liable for indirect, incidental, or consequential damages arising from reliance on heuristic threat assessments or service interruptions.",
  },
  {
    title: "13. Changes to Terms",
    body: "These terms may be updated as the platform evolves. Material changes should be communicated prior to taking effect for active users.",
  },
  {
    title: "14. Contact Information",
    body: "Operator Entity: [PLACEHOLDER: Legal Entity Name] | Address: [PLACEHOLDER: Registered Business Address] | Contact Email: [PLACEHOLDER: legal-contact@example.com].",
  },
];

export default function TermsOfServicePage() {
  return (
    <ApplicationShell>
      <div className="max-w-4xl mx-auto space-y-6 pb-10">
        <div className="border border-vyuh-border-subtle bg-vyuh-elevated rounded-md p-5 sm:p-6 space-y-2">
          <div className="flex items-center gap-2 text-xs font-medium text-vyuh-accent">
            <FileText className="h-4 w-4" aria-hidden="true" />
            <span>TERMS OF SERVICE</span>
          </div>
          <h1 className="font-serif text-2xl sm:text-3xl font-medium tracking-tight text-vyuh-text-primary">
            VYUH Terms of Service
          </h1>
          <p className="text-xs text-vyuh-text-muted">
            Effective Date: [PLACEHOLDER: Insert Effective Date]
          </p>
        </div>

        <AlertBanner
          tone="warning"
          title="Legal Review Required Before Commercial or Public Launch"
          message="This Terms of Service document contains placeholder legal entity details and must be reviewed and finalized by qualified legal counsel before real public or commercial operation."
        />

        <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-md divide-y divide-vyuh-border-subtle">
          {TERMS_SECTIONS.map((sec) => (
            <section key={sec.title} className="p-5 space-y-1.5">
              <h2 className="text-sm font-semibold text-vyuh-text-primary">{sec.title}</h2>
              <p className="text-sm text-vyuh-text-secondary leading-relaxed">{sec.body}</p>
            </section>
          ))}
        </div>

        <div className="text-xs text-vyuh-text-muted flex items-center justify-between pt-2">
          <Link href="/privacy" className="text-vyuh-accent hover:underline">
            View Privacy Policy
          </Link>
          <Link href="/" className="hover:text-vyuh-text-primary">
            Return to Home
          </Link>
        </div>
      </div>
    </ApplicationShell>
  );
}

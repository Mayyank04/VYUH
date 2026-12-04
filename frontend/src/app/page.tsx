"use client";

import React from "react";
import Link from "next/link";
import { ApplicationShell } from "@/components/ApplicationShell";
import { useAuth } from "@/context/AuthContext";
import {
  AlertTriangle,
  ArrowRight,
  FileCheck2,
  FileSpreadsheet,
  KeyRound,
  Lock,
  Radio,
  Search,
  Share2,
  Shield,
  Users,
} from "lucide-react";

const WORKFLOW_CHAIN = [
  "Suspicious message or URL",
  "Threat analysis",
  "Incident report",
  "Encrypted evidence",
  "ThreatGraph",
  "Campaign review",
  "Human-led response",
];

const WORKFLOW_STAGES = [
  {
    step: "01",
    title: "Threat Scanner",
    audience: "Public & Citizens",
    href: "/scanner",
    icon: Search,
    summary:
      "Inspects suspicious URLs and scam messages locally using deterministic static heuristics. Extracts and defangs indicators without opening links or making outbound network requests.",
  },
  {
    step: "02",
    title: "Privacy-First Incident Reporting",
    audience: "Citizens",
    href: "/reports",
    icon: FileSpreadsheet,
    summary:
      "Guided 4-step intake desk that automatically redacts payment card numbers and Aadhaar identifiers before storage, issuing a trackable reference ID.",
  },
  {
    step: "03",
    title: "Encrypted Evidence Vault",
    audience: "Citizens & Analysts",
    href: "/reports",
    icon: FileCheck2,
    summary:
      "Stores uploaded screenshots, emails, and text captures with AES-256-GCM encryption at rest, SHA-256 integrity checks, and an append-only hash-linked custody ledger.",
  },
  {
    step: "04",
    title: "ThreatGraph & Campaign Detection",
    audience: "Security Analysts",
    href: "/analyst/threatgraph",
    icon: Share2,
    summary:
      "Resolves canonical indicators across reports, dampens commodity providers such as gmail.com, and surfaces explainable campaign candidates for analyst review.",
  },
  {
    step: "05",
    title: "Risk Engine & Response Desk",
    audience: "Analysts & Leads",
    href: "/analyst/response",
    icon: Radio,
    summary:
      "Computes repeatable factor-attributed risk scores, supports strictly manual opt-in external intelligence, and coordinates human-approved remediation and victim guidance.",
  },
];

const FAQ_ITEMS = [
  {
    q: "Does a low Threat Scanner score guarantee a link or message is safe?",
    a: "No. Static heuristic rules identify known suspicious patterns without opening the URL. A low score only means no configured rules matched; always verify sender identity independently.",
  },
  {
    q: "Who can view my incident reports and uploaded evidence?",
    a: "Citizens can view only their own reports and evidence. Authorized security analysts and administrators access triage, ThreatGraph, and response workflows under role-based access controls.",
  },
  {
    q: "Does VYUH send my data to external APIs automatically?",
    a: "No. External threat-intelligence lookups are disabled by default and only run when an analyst manually triggers a lookup for a sanitized technical indicator.",
  },
  {
    q: "What happens after I submit an incident report?",
    a: "You receive a unique reference ID (for example, VYUH-YYYY-XXXXXX) and can attach supporting evidence and track review status updates from your dashboard.",
  },
];

export default function Home() {
  const { isAuthenticated, user } = useAuth();

  return (
    <ApplicationShell>
      <div className="max-w-6xl mx-auto space-y-10 pb-10">
        {/* Hero: Split Editorial Introduction */}
        <section
          aria-labelledby="hero-heading"
          className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-6 sm:p-8 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start"
        >
          <div className="lg:col-span-7 space-y-5">
            <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
              <span className="px-2 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-strong text-vyuh-accent font-semibold">
                VYUH PLATFORM
              </span>
              <span className="text-vyuh-text-muted">
                Privacy-Conscious &bull; Explainable &bull; Human-Led
              </span>
            </div>

            <div className="space-y-2.5">
              <h1
                id="hero-heading"
                className="text-2xl sm:text-3xl font-bold tracking-tight text-vyuh-text-primary leading-tight"
              >
                See the threat. Connect the evidence. Protect the next victim.
              </h1>
              <p className="text-sm text-vyuh-text-secondary leading-relaxed max-w-2xl">
                VYUH is a unified digital threat intelligence and incident protection platform.
                Citizens can check suspicious messages and report fraud safely, while security
                analysts connect recurring indicators across incidents, verify cryptographic
                evidence, and coordinate human-led response.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                href="/scanner"
                className="inline-flex items-center space-x-2 px-4 py-2.5 text-xs font-mono font-semibold rounded-sm bg-vyuh-accent text-vyuh-canvas hover:bg-vyuh-accent-hover transition-colors shadow-tactile"
              >
                <Search className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Scan Suspicious URL or Message</span>
              </Link>

              {isAuthenticated && user ? (
                <Link
                  href="/dashboard"
                  className="inline-flex items-center space-x-2 px-4 py-2.5 text-xs font-mono font-medium rounded-sm bg-vyuh-surface border border-vyuh-border-hairline hover:border-vyuh-border-strong text-vyuh-text-primary transition-colors"
                >
                  <span>Open Workspace</span>
                  <ArrowRight className="h-3.5 w-3.5 text-vyuh-accent" aria-hidden="true" />
                </Link>
              ) : (
                <>
                  <Link
                    href="/register"
                    className="inline-flex items-center space-x-2 px-4 py-2.5 text-xs font-mono font-medium rounded-sm bg-vyuh-surface border border-vyuh-border-hairline hover:border-vyuh-border-strong text-vyuh-text-primary transition-colors"
                  >
                    <span>Create Citizen Account</span>
                  </Link>
                  <Link
                    href="/login"
                    className="inline-flex items-center space-x-1.5 px-3 py-2.5 text-xs font-mono text-vyuh-text-secondary hover:text-vyuh-text-primary transition-colors"
                  >
                    <KeyRound className="h-3.5 w-3.5 text-vyuh-accent" aria-hidden="true" />
                    <span>Sign In</span>
                  </Link>
                </>
              )}
            </div>
          </div>

          {/* Right Panel: Who Uses VYUH */}
          <div className="lg:col-span-5 border border-vyuh-border-hairline bg-vyuh-surface rounded-sm divide-y divide-vyuh-border-subtle">
            <div className="px-4 py-3 flex items-center justify-between">
              <span className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary">
                Operational Roles
              </span>
              <Users className="h-3.5 w-3.5 text-vyuh-accent" aria-hidden="true" />
            </div>

            <div className="p-4 space-y-1.5">
              <div className="text-xs font-mono font-semibold text-vyuh-text-primary">
                Citizens &amp; Affected Individuals
              </div>
              <p className="text-xs text-vyuh-text-secondary leading-relaxed">
                Check suspicious links or texts, submit structured fraud reports with automated
                sensitive-data scrubbing, upload evidence, and track status updates.
              </p>
            </div>

            <div className="p-4 space-y-1.5">
              <div className="text-xs font-mono font-semibold text-vyuh-text-primary">
                Analysts &amp; Response Coordinators
              </div>
              <p className="text-xs text-vyuh-text-secondary leading-relaxed">
                Triage reports, verify evidence integrity, map cross-incident entities in
                ThreatGraph, review campaign candidates, and coordinate approved remediation.
              </p>
            </div>

            <div className="px-4 py-3 bg-vyuh-elevated flex items-center justify-between text-[11px] font-mono text-vyuh-text-muted">
              <span>Zero automated external actions</span>
              <Link href="/privacy" className="text-vyuh-accent hover:underline">
                Privacy Charter &rarr;
              </Link>
            </div>
          </div>
        </section>

        {/* Visual Storytelling Chain */}
        <section
          aria-labelledby="chain-heading"
          className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 sm:p-5 space-y-3"
        >
          <h2
            id="chain-heading"
            className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-secondary"
          >
            End-to-End Investigation Pipeline
          </h2>
          <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
            {WORKFLOW_CHAIN.map((item, idx) => (
              <React.Fragment key={item}>
                <span className="px-2.5 py-1 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-primary">
                  {item}
                </span>
                {idx < WORKFLOW_CHAIN.length - 1 && (
                  <ArrowRight
                    className="h-3.5 w-3.5 text-vyuh-accent shrink-0"
                    aria-hidden="true"
                  />
                )}
              </React.Fragment>
            ))}
          </div>
        </section>

        {/* How VYUH Works: 5-Stage Pipeline */}
        <section aria-labelledby="workflow-heading" className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2 border-b border-vyuh-border-hairline pb-3">
            <div>
              <h2
                id="workflow-heading"
                className="text-base font-semibold text-vyuh-text-primary tracking-tight"
              >
                How the Platform Works
              </h2>
              <p className="text-xs text-vyuh-text-secondary">
                Connected capabilities from initial citizen triage to analyst-verified response coordination.
              </p>
            </div>
            <span className="text-[11px] font-mono text-vyuh-text-muted">
              5 Integrated Subsystems
            </span>
          </div>

          <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm divide-y divide-vyuh-border-subtle">
            {WORKFLOW_STAGES.map((stage) => {
              const Icon = stage.icon;
              return (
                <div
                  key={stage.step}
                  className="p-4 sm:p-5 grid grid-cols-1 md:grid-cols-12 gap-3 md:gap-6 items-start hover:bg-vyuh-surface-hover/50 transition-colors"
                >
                  <div className="md:col-span-4 flex items-start space-x-3">
                    <span className="text-xs font-mono font-bold text-vyuh-accent pt-0.5 tabular-nums">
                      {stage.step}
                    </span>
                    <div className="space-y-0.5">
                      <div className="flex items-center space-x-2">
                        <Icon className="h-3.5 w-3.5 text-vyuh-text-secondary" aria-hidden="true" />
                        <h3 className="text-sm font-semibold text-vyuh-text-primary">
                          {stage.title}
                        </h3>
                      </div>
                      <div className="text-[11px] font-mono text-vyuh-text-muted">
                        {stage.audience}
                      </div>
                    </div>
                  </div>

                  <p className="md:col-span-6 text-xs text-vyuh-text-secondary leading-relaxed">
                    {stage.summary}
                  </p>

                  <div className="md:col-span-2 flex md:justify-end">
                    <Link
                      href={stage.href}
                      className="inline-flex items-center space-x-1 text-xs font-mono text-vyuh-accent hover:text-vyuh-accent-hover transition-colors"
                    >
                      <span>Open</span>
                      <ArrowRight className="h-3 w-3" aria-hidden="true" />
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Privacy, Security & Responsible-Use Disclaimer */}
        <section
          aria-labelledby="trust-heading"
          className="grid grid-cols-1 md:grid-cols-2 gap-6"
        >
          <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-5 space-y-3">
            <div className="flex items-center space-x-2">
              <Lock className="h-4 w-4 text-vyuh-accent" aria-hidden="true" />
              <h2 id="trust-heading" className="text-sm font-semibold text-vyuh-text-primary">
                Privacy &amp; Security Architecture
              </h2>
            </div>
            <ul className="space-y-2 text-xs text-vyuh-text-secondary leading-relaxed list-disc pl-4">
              <li>
                <strong className="text-vyuh-text-primary">Strict Role Isolation:</strong> Citizens
                only access their own reports, uploaded evidence, and handed-off guidance.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Automated Secret Scrubbing:</strong>{" "}
                Payment card numbers and Aadhaar identifiers are redacted before report persistence.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Opt-In External Intelligence:</strong>{" "}
                Third-party reputation lookups are disabled by default and never transmit raw victim
                narratives.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Encrypted Evidence &amp; Custody:</strong>{" "}
                Artifacts are encrypted with AES-256-GCM and tracked in an append-only SHA-256
                hash-linked custody ledger.
              </li>
            </ul>
            <div className="pt-1">
              <Link
                href="/privacy"
                className="text-xs font-mono text-vyuh-accent hover:underline"
              >
                Read full Privacy &amp; Data Minimization Charter &rarr;
              </Link>
            </div>
          </div>

          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-3">
            <div className="flex items-center space-x-2">
              <AlertTriangle className="h-4 w-4 text-vyuh-evidence-unverified" aria-hidden="true" />
              <h2 className="text-sm font-semibold text-vyuh-text-primary">
                Responsible-Use &amp; Scope Notice
              </h2>
            </div>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              VYUH is a threat-analysis and incident-coordination tool. Static URL and message
              scans surface heuristic risk signals and are <strong>not a guarantee of safety</strong>.
              Heuristic risk scores and ThreatGraph links indicate technical overlap for analyst
              review rather than legal attribution.
            </p>
            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              VYUH does not provide automated takedowns, bank freezes, or emergency law enforcement
              dispatch. If you are experiencing active financial fraud in India, contact the
              National Cybercrime Helpline at <strong className="font-mono text-vyuh-text-primary">1930</strong>{" "}
              or report at <span className="font-mono text-vyuh-text-code">cybercrime.gov.in</span>.
            </p>
            <div className="pt-1 flex items-center space-x-2 text-[11px] font-mono text-vyuh-text-muted">
              <Shield className="h-3.5 w-3.5 text-vyuh-accent" aria-hidden="true" />
              <span>Human-in-the-loop governance enforced across all response workflows.</span>
            </div>
          </div>
        </section>

        {/* Frequently Asked Questions */}
        <section aria-labelledby="faq-heading" className="space-y-4">
          <h2
            id="faq-heading"
            className="text-base font-semibold text-vyuh-text-primary tracking-tight border-b border-vyuh-border-hairline pb-3"
          >
            Frequently Asked Questions
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {FAQ_ITEMS.map((item) => (
              <div
                key={item.q}
                className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 space-y-1.5"
              >
                <h3 className="text-xs font-semibold text-vyuh-text-primary">{item.q}</h3>
                <p className="text-xs text-vyuh-text-secondary leading-relaxed">{item.a}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Footer */}
        <footer className="border-t border-vyuh-border-hairline pt-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 text-xs font-mono text-vyuh-text-muted">
          <div>
            VYUH &mdash; Unified Digital Threat Intelligence &amp; Protection Platform
          </div>
          <nav aria-label="Footer links" className="flex flex-wrap items-center gap-4">
            <Link href="/scanner" className="hover:text-vyuh-text-primary transition-colors">
              Scanner
            </Link>
            <Link href="/reports" className="hover:text-vyuh-text-primary transition-colors">
              Report Fraud
            </Link>
            <Link href="/privacy" className="hover:text-vyuh-text-primary transition-colors">
              Privacy Charter
            </Link>
            <Link href="/login" className="hover:text-vyuh-text-primary transition-colors">
              Sign In
            </Link>
            <Link href="/register" className="hover:text-vyuh-text-primary transition-colors">
              Register
            </Link>
          </nav>
        </footer>
      </div>
    </ApplicationShell>
  );
}

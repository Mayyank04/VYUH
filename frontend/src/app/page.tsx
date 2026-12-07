"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  FileSpreadsheet,
  Gauge,
  Lock,
  Menu,
  Moon,
  Radio,
  Search,
  Share2,
  Shield,
  Sun,
  X,
} from "lucide-react";

const SIX_STAGES = [
  {
    step: "01",
    title: "Identify suspicious activity",
    audience: "Citizens & Public",
    href: "/scanner",
    icon: Search,
    description:
      "Paste a suspicious URL or SMS/WhatsApp message into the Threat Scanner. Deterministic static rules surface phishing signals and extract defanged indicators without opening the link.",
  },
  {
    step: "02",
    title: "Report incidents safely",
    audience: "Citizens",
    href: "/reports",
    icon: FileSpreadsheet,
    description:
      "A guided 4-step intake form collects what happened in plain language, automatically scrubs payment card numbers and Aadhaar patterns before saving, and issues a trackable reference ID.",
  },
  {
    step: "03",
    title: "Preserve cryptographic evidence",
    audience: "Citizens & Analysts",
    href: "/reports",
    icon: FileCheck2,
    description:
      "Screenshots, emails, and message captures are encrypted at rest with AES-256-GCM and tracked in an append-only SHA-256 hash-linked custody ledger.",
  },
  {
    step: "04",
    title: "Connect related threats",
    audience: "Security Analysts",
    href: "/analyst/threatgraph",
    icon: Share2,
    description:
      "ThreatGraph normalizes domains, URLs, phone numbers, and UPI handles across reports, dampens commodity providers like gmail.com, and surfaces campaign candidates.",
  },
  {
    step: "05",
    title: "Understand risk transparently",
    audience: "Security Analysts",
    href: "/analyst/risk",
    icon: Gauge,
    description:
      "The Risk Engine computes a repeatable 0–100 score across severity, impact, exposure, and corroboration—always separating risk score from confidence and missing-data notes.",
  },
  {
    step: "06",
    title: "Coordinate human-led response",
    audience: "Analysts & Leads",
    href: "/analyst/response",
    icon: Radio,
    description:
      "Response Desk organizes playbooks, non-self-approvals, manual external reporting logs, and victim protection guidance such as India Cybercrime Helpline 1930.",
  },
];

const FAQ_ITEMS = [
  {
    q: "Does a low Threat Scanner score guarantee a link or message is safe?",
    a: "No. Static heuristic rules identify known suspicious patterns without opening the URL. A low score only means no configured rules matched; always verify sender identity independently.",
  },
  {
    q: "Who can view my incident reports and uploaded evidence?",
    a: "Citizens can view only their own reports and evidence. Authorized analysts and administrators access triage, ThreatGraph, and response workflows under role-based access controls.",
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
  const { theme, toggleTheme } = useTheme();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  return (
    <div className="min-h-screen bg-vyuh-canvas text-vyuh-text-primary flex flex-col">
      {/* Top Navigation */}
      <header className="sticky top-0 z-40 border-b border-vyuh-border-subtle bg-vyuh-elevated/95">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link href="/" className="flex items-center gap-2.5 shrink-0">
            <div className="h-8 w-8 rounded-md bg-vyuh-accent text-white flex items-center justify-center shadow-tactile">
              <Shield className="h-4 w-4" aria-hidden="true" />
            </div>
            <span className="font-semibold text-base tracking-tight text-vyuh-text-primary">
              VYUH
            </span>
          </Link>

          <nav
            aria-label="Primary navigation"
            className="hidden lg:flex items-center gap-6 text-sm text-vyuh-text-secondary"
          >
            <a href="#product" className="hover:text-vyuh-text-primary transition-colors">
              Product
            </a>
            <a href="#how-it-works" className="hover:text-vyuh-text-primary transition-colors">
              How it works
            </a>
            <a href="#for-citizens" className="hover:text-vyuh-text-primary transition-colors">
              For citizens
            </a>
            <a href="#for-analysts" className="hover:text-vyuh-text-primary transition-colors">
              For analysts
            </a>
            <a href="#security-privacy" className="hover:text-vyuh-text-primary transition-colors">
              Security &amp; privacy
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
              className="h-9 w-9 inline-flex items-center justify-center rounded-md border border-vyuh-border-hairline bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition-colors"
            >
              {theme === "light" ? (
                <Moon className="h-4 w-4" aria-hidden="true" />
              ) : (
                <Sun className="h-4 w-4" aria-hidden="true" />
              )}
            </button>

            <div className="hidden sm:flex items-center gap-2">
              {isAuthenticated && user ? (
                <Link
                  href="/dashboard"
                  className="h-9 inline-flex items-center gap-1.5 px-4 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-sm font-medium transition-colors shadow-tactile"
                >
                  <span>Open Workspace</span>
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              ) : (
                <>
                  <Link
                    href="/login"
                    className="h-9 inline-flex items-center px-3.5 rounded-md border border-vyuh-border-hairline bg-vyuh-surface hover:bg-vyuh-surface-hover text-sm font-medium text-vyuh-text-primary transition-colors"
                  >
                    Login
                  </Link>
                  <Link
                    href="/register"
                    className="h-9 inline-flex items-center px-4 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-sm font-medium transition-colors shadow-tactile"
                  >
                    Get started
                  </Link>
                </>
              )}
            </div>

            <button
              type="button"
              onClick={() => setMobileNavOpen(!mobileNavOpen)}
              aria-label="Toggle navigation menu"
              className="lg:hidden h-9 w-9 inline-flex items-center justify-center rounded-md border border-vyuh-border-hairline bg-vyuh-surface text-vyuh-text-secondary"
            >
              {mobileNavOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {mobileNavOpen && (
          <div className="lg:hidden border-t border-vyuh-border-subtle bg-vyuh-elevated px-4 py-4 space-y-3">
            <nav className="flex flex-col space-y-2 text-sm text-vyuh-text-secondary">
              <a href="#product" onClick={() => setMobileNavOpen(false)} className="py-1.5">
                Product
              </a>
              <a href="#how-it-works" onClick={() => setMobileNavOpen(false)} className="py-1.5">
                How it works
              </a>
              <a href="#for-citizens" onClick={() => setMobileNavOpen(false)} className="py-1.5">
                For citizens
              </a>
              <a href="#for-analysts" onClick={() => setMobileNavOpen(false)} className="py-1.5">
                For analysts
              </a>
              <a href="#security-privacy" onClick={() => setMobileNavOpen(false)} className="py-1.5">
                Security &amp; privacy
              </a>
            </nav>
            <div className="pt-2 border-t border-vyuh-border-subtle flex items-center gap-2">
              {isAuthenticated && user ? (
                <Link
                  href="/dashboard"
                  className="flex-1 h-10 inline-flex items-center justify-center rounded-md bg-vyuh-accent text-white text-sm font-medium"
                >
                  Open Workspace
                </Link>
              ) : (
                <>
                  <Link
                    href="/login"
                    className="flex-1 h-10 inline-flex items-center justify-center rounded-md border border-vyuh-border-hairline bg-vyuh-surface text-sm font-medium"
                  >
                    Login
                  </Link>
                  <Link
                    href="/register"
                    className="flex-1 h-10 inline-flex items-center justify-center rounded-md bg-vyuh-accent text-white text-sm font-medium"
                  >
                    Get started
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        {/* Hero Section */}
        <section id="product" className="border-b border-vyuh-border-subtle bg-vyuh-elevated">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 sm:py-20 grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
            <div className="lg:col-span-6 space-y-6">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-vyuh-border-hairline bg-vyuh-canvas text-xs font-medium text-vyuh-text-secondary">
                <span className="h-2 w-2 rounded-full bg-vyuh-accent" aria-hidden="true" />
                <span>Unified Digital Threat Intelligence &amp; Protection</span>
              </div>

              <h1 className="text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight text-vyuh-text-primary leading-[1.12]">
                Every digital threat leaves a trail. Make it visible.
              </h1>

              <p className="text-base sm:text-lg text-vyuh-text-secondary leading-relaxed max-w-xl">
                VYUH helps people identify suspicious digital activity, report incidents and connect
                threat intelligence so investigations can protect the next potential victim.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <Link
                  href="/scanner"
                  className="h-11 inline-flex items-center gap-2 px-5 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-sm font-medium transition-colors shadow-tactile"
                >
                  <Search className="h-4 w-4" aria-hidden="true" />
                  <span>Check a suspicious message</span>
                </Link>
                <a
                  href="#how-it-works"
                  className="h-11 inline-flex items-center gap-2 px-5 rounded-md border border-vyuh-border-hairline bg-vyuh-surface hover:bg-vyuh-surface-hover text-sm font-medium text-vyuh-text-primary transition-colors"
                >
                  <span>Explore VYUH</span>
                  <ArrowRight className="h-4 w-4 text-vyuh-text-muted" aria-hidden="true" />
                </a>
              </div>

              <p className="text-xs text-vyuh-text-muted">
                Privacy-conscious &bull; Explainable heuristics &bull; Human-led response
              </p>
            </div>

            {/* Realistic Product Interface Preview (Explicitly Illustrative Synthetic Example) */}
            <div className="lg:col-span-6">
              <div className="border border-vyuh-border-hairline bg-vyuh-canvas rounded-lg shadow-elevated overflow-hidden">
                <div className="px-4 py-2.5 border-b border-vyuh-border-subtle bg-vyuh-base flex items-center justify-between text-xs">
                  <span className="font-medium text-vyuh-text-primary">
                    Product Preview &mdash; Threat Analysis &amp; Graph Trail
                  </span>
                  <span className="font-mono text-[11px] text-vyuh-text-muted">
                    Illustrative Synthetic Sample
                  </span>
                </div>

                <div className="p-5 space-y-4">
                  {/* Step 1: Message Assessment */}
                  <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-md p-4 space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-medium text-vyuh-text-secondary">
                        1. Suspicious SMS Triage
                      </span>
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-vyuh-severity-high-bg border border-vyuh-severity-high-border text-vyuh-severity-high">
                        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                        High Risk Signal
                      </span>
                    </div>
                    <p className="text-xs font-mono text-vyuh-text-primary bg-vyuh-base border border-vyuh-border-subtle rounded p-2.5">
                      &ldquo;Urgent: Your KYC will expire in 2 hours. Verify now at
                      hxxp://verify-kyc-portal[.]example/kyc-update&rdquo;
                    </p>
                    <div className="flex flex-wrap gap-2 text-[11px] text-vyuh-text-secondary">
                      <span className="px-2 py-0.5 rounded bg-vyuh-base border border-vyuh-border-subtle">
                        Urgency pressure lure
                      </span>
                      <span className="px-2 py-0.5 rounded bg-vyuh-base border border-vyuh-border-subtle">
                        KYC impersonation keyword
                      </span>
                      <span className="px-2 py-0.5 rounded bg-vyuh-base border border-vyuh-border-subtle">
                        Extracted: verify-kyc-portal[.]example
                      </span>
                    </div>
                  </div>

                  {/* Step 2: Connected Investigation Trail */}
                  <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-md p-4 space-y-2.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-vyuh-text-secondary">
                        2. ThreatGraph Cross-Incident Trail
                      </span>
                      <span className="text-[11px] font-mono text-vyuh-accent">
                        Shared Pivot Detected
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
                      <span className="px-2.5 py-1 rounded bg-vyuh-base border border-vyuh-border-hairline text-vyuh-text-primary">
                        VYUH-2026-DEMO01
                      </span>
                      <ArrowRight className="h-3.5 w-3.5 text-vyuh-text-muted" aria-hidden="true" />
                      <span className="px-2.5 py-1 rounded bg-vyuh-accent-subtle border border-vyuh-accent/30 text-vyuh-accent font-medium">
                        verify-kyc-portal[.]example
                      </span>
                      <ArrowRight className="h-3.5 w-3.5 text-vyuh-text-muted" aria-hidden="true" />
                      <span className="px-2.5 py-1 rounded bg-vyuh-base border border-vyuh-border-hairline text-vyuh-text-primary">
                        Campaign Review
                      </span>
                    </div>
                    <p className="text-[11px] text-vyuh-text-muted">
                      Generic providers (e.g. gmail.com) are dampened automatically so analysts focus
                      on high-specificity shared infrastructure.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* How VYUH Works: 6-Stage Storytelling */}
        <section id="how-it-works" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 space-y-8">
          <div className="max-w-2xl space-y-2">
            <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight text-vyuh-text-primary">
              From a single suspicious message to coordinated protection
            </h2>
            <p className="text-sm sm:text-base text-vyuh-text-secondary leading-relaxed">
              Every step preserves evidence integrity, explains why an indicator was flagged, and
              keeps human judgment in control.
            </p>
          </div>

          <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg divide-y divide-vyuh-border-subtle shadow-card">
            {SIX_STAGES.map((stage) => {
              const Icon = stage.icon;
              return (
                <div
                  key={stage.step}
                  className="p-5 sm:p-6 grid grid-cols-1 md:grid-cols-12 gap-4 items-start hover:bg-vyuh-surface-hover/50 transition-colors"
                >
                  <div className="md:col-span-4 flex items-start gap-3.5">
                    <span className="text-xs font-mono font-semibold text-vyuh-accent pt-1 tabular-nums">
                      {stage.step}
                    </span>
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <Icon className="h-4 w-4 text-vyuh-text-secondary" aria-hidden="true" />
                        <h3 className="text-sm sm:text-base font-semibold text-vyuh-text-primary">
                          {stage.title}
                        </h3>
                      </div>
                      <span className="inline-block text-xs text-vyuh-text-muted">
                        {stage.audience}
                      </span>
                    </div>
                  </div>
                  <p className="md:col-span-6 text-sm text-vyuh-text-secondary leading-relaxed">
                    {stage.description}
                  </p>
                  <div className="md:col-span-2 flex md:justify-end">
                    <Link
                      href={stage.href}
                      className="inline-flex items-center gap-1.5 text-xs font-medium text-vyuh-accent hover:text-vyuh-accent-hover transition-colors"
                    >
                      <span>Open module</span>
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Citizen & Analyst Workflows (Editorial Two-Column Split) */}
        <section className="border-y border-vyuh-border-subtle bg-vyuh-base/60">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div
              id="for-citizens"
              className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg p-6 sm:p-8 space-y-5 shadow-card"
            >
              <div className="space-y-1.5">
                <span className="text-xs font-semibold uppercase tracking-wider text-vyuh-accent">
                  For Citizens
                </span>
                <h2 className="text-xl sm:text-2xl font-semibold text-vyuh-text-primary">
                  Clear guidance without technical jargon
                </h2>
                <p className="text-sm text-vyuh-text-secondary leading-relaxed">
                  Designed for anyone who received a suspicious SMS, phishing link, or UPI payment
                  scam and wants to check it safely and report it.
                </p>
              </div>
              <ul className="space-y-2.5 text-sm text-vyuh-text-secondary">
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0 mt-0.5" aria-hidden="true" />
                  <span>Check suspicious links and messages locally without opening them.</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0 mt-0.5" aria-hidden="true" />
                  <span>Submit guided reports with automatic card and Aadhaar redaction.</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0 mt-0.5" aria-hidden="true" />
                  <span>Upload encrypted evidence, track status, and view helpline resources.</span>
                </li>
              </ul>
              <div className="pt-2">
                <Link
                  href="/scanner"
                  className="inline-flex items-center gap-2 text-sm font-medium text-vyuh-accent hover:underline"
                >
                  <span>Try the Threat Scanner</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </div>
            </div>

            <div
              id="for-analysts"
              className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg p-6 sm:p-8 space-y-5 shadow-card"
            >
              <div className="space-y-1.5">
                <span className="text-xs font-semibold uppercase tracking-wider text-vyuh-accent">
                  For Security Analysts
                </span>
                <h2 className="text-xl sm:text-2xl font-semibold text-vyuh-text-primary">
                  Explainable cross-incident investigation
                </h2>
                <p className="text-sm text-vyuh-text-secondary leading-relaxed">
                  Built for CERT teams and fraud investigators who need provenance, cryptographic
                  custody, and deterministic campaign clustering.
                </p>
              </div>
              <ul className="space-y-2.5 text-sm text-vyuh-text-secondary">
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0 mt-0.5" aria-hidden="true" />
                  <span>Explore entity relationships and shortest paths in ThreatGraph.</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0 mt-0.5" aria-hidden="true" />
                  <span>Review, split, or merge campaign candidates with full audit trails.</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0 mt-0.5" aria-hidden="true" />
                  <span>Coordinate Response Desk approvals, manual logs, and victim guidance.</span>
                </li>
              </ul>
              <div className="pt-2">
                <Link
                  href="/login"
                  className="inline-flex items-center gap-2 text-sm font-medium text-vyuh-accent hover:underline"
                >
                  <span>Sign in to Analyst Workspace</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* Security & Privacy Principles + Responsible Use */}
        <section
          id="security-privacy"
          className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 grid grid-cols-1 lg:grid-cols-2 gap-8"
        >
          <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg p-6 space-y-4 shadow-card">
            <div className="flex items-center gap-2.5">
              <Lock className="h-5 w-5 text-vyuh-accent" aria-hidden="true" />
              <h2 className="text-lg font-semibold text-vyuh-text-primary">
                Privacy &amp; Security Principles
              </h2>
            </div>
            <ul className="space-y-2.5 text-sm text-vyuh-text-secondary leading-relaxed">
              <li>
                <strong className="text-vyuh-text-primary">Strict Role Isolation:</strong> Citizens
                access only their own reports, evidence, and handed-off guidance.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Encrypted Evidence &amp; Custody:</strong>{" "}
                Files are encrypted with AES-256-GCM and tracked in an append-only SHA-256
                hash-linked ledger.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Opt-In External Intelligence:</strong>{" "}
                External lookups are disabled by default and never transmit victim narratives.
              </li>
              <li>
                <strong className="text-vyuh-text-primary">Explainable Assessments:</strong> Every
                finding and risk factor cites deterministic rules—never black-box scores.
              </li>
            </ul>
            <Link
              href="/privacy"
              className="inline-flex items-center gap-1 text-sm font-medium text-vyuh-accent hover:underline"
            >
              <span>Read the full Privacy Charter</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>

          <div className="border border-vyuh-border-subtle bg-vyuh-base rounded-lg p-6 space-y-4">
            <div className="flex items-center gap-2.5">
              <AlertTriangle className="h-5 w-5 text-vyuh-evidence-unverified" aria-hidden="true" />
              <h2 className="text-lg font-semibold text-vyuh-text-primary">
                Responsible-Use &amp; Honest Scope
              </h2>
            </div>
            <p className="text-sm text-vyuh-text-secondary leading-relaxed">
              VYUH is a threat-analysis and incident-coordination platform. Static URL and message
              scans surface heuristic risk signals and are <strong>not a guarantee of safety</strong>.
              ThreatGraph associations reflect technical indicator overlap for analyst review, not
              legal attribution.
            </p>
            <p className="text-sm text-vyuh-text-secondary leading-relaxed">
              VYUH does not execute automated takedowns or bank freezes. If you are experiencing
              active financial fraud in India, call{" "}
              <strong className="font-mono text-vyuh-text-primary">1930</strong> or report at{" "}
              <span className="font-mono text-vyuh-text-code">cybercrime.gov.in</span> immediately.
            </p>
          </div>
        </section>

        {/* FAQ */}
        <section className="border-t border-vyuh-border-subtle bg-vyuh-base/40">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 space-y-6">
            <h2 className="text-2xl font-semibold tracking-tight text-vyuh-text-primary">
              Frequently Asked Questions
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {FAQ_ITEMS.map((item) => (
                <div
                  key={item.q}
                  className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg p-5 space-y-2 shadow-tactile"
                >
                  <h3 className="text-sm font-semibold text-vyuh-text-primary">{item.q}</h3>
                  <p className="text-sm text-vyuh-text-secondary leading-relaxed">{item.a}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Final CTA */}
        <section className="border-t border-vyuh-border-subtle bg-vyuh-elevated">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-14 text-center space-y-5">
            <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight text-vyuh-text-primary">
              Ready to check a suspicious message or report an incident?
            </h2>
            <p className="text-sm sm:text-base text-vyuh-text-secondary max-w-xl mx-auto">
              Start with an instant local heuristic scan or create a citizen account to document
              evidence safely.
            </p>
            <div className="flex flex-wrap items-center justify-center gap-3">
              <Link
                href="/scanner"
                className="h-11 inline-flex items-center gap-2 px-5 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-sm font-medium transition-colors shadow-tactile"
              >
                <Search className="h-4 w-4" aria-hidden="true" />
                <span>Check a suspicious message</span>
              </Link>
              <Link
                href="/register"
                className="h-11 inline-flex items-center gap-2 px-5 rounded-md border border-vyuh-border-hairline bg-vyuh-surface hover:bg-vyuh-surface-hover text-sm font-medium text-vyuh-text-primary transition-colors"
              >
                <span>Create Citizen Account</span>
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-vyuh-border-subtle bg-vyuh-canvas">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-vyuh-text-muted">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-vyuh-accent" aria-hidden="true" />
            <span>
              VYUH &mdash; See the threat. Connect the evidence. Protect the next victim.
            </span>
          </div>
          <nav aria-label="Footer links" className="flex flex-wrap items-center gap-5">
            <Link href="/scanner" className="hover:text-vyuh-text-primary transition-colors">
              Threat Scanner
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
        </div>
      </footer>
    </div>
  );
}

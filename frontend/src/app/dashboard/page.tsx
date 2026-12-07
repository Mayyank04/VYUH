"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ServiceStatusPanel } from "@/components/ServiceStatusPanel";
import { PageHeader } from "@/components/ui/PageHeader";
import { Badge, BadgeTone } from "@/components/ui/Badge";
import { EmptyState } from "@/components/ui/EmptyState";
import { AlertBanner } from "@/components/ui/AlertBanner";
import { CardSkeleton, TableSkeleton } from "@/components/ui/Skeleton";
import { useAuth } from "@/context/AuthContext";
import { fetchMyReports, fetchAnalystQueue } from "@/lib/incidentApi";
import { fetchCampaignStats } from "@/lib/campaignApi";
import { fetchAnalystEvidenceInventory } from "@/lib/evidenceApi";
import { fetchResponseOverview } from "@/lib/responseApi";
import type { IncidentReportListItem } from "@/types/incident";
import type { CampaignStats } from "@/types/campaign";
import type { ResponseDashboardOverview } from "@/types/response";
import {
  ArrowRight,
  FileCheck2,
  FileSpreadsheet,
  Gauge,
  Globe,
  PhoneCall,
  Radio,
  Search,
  Share2,
  ShieldAlert,
  Workflow,
} from "lucide-react";

const STATUS_LABELS: Record<string, { label: string; tone: BadgeTone }> = {
  submitted: { label: "Submitted", tone: "info" },
  triage: { label: "In Triage", tone: "medium" },
  under_review: { label: "Under Review", tone: "medium" },
  needs_information: { label: "Needs Info", tone: "warning" },
  escalated: { label: "Escalated", tone: "high" },
  resolved: { label: "Resolved", tone: "success" },
  closed: { label: "Closed", tone: "neutral" },
};

export default function DashboardPage() {
  const { user } = useAuth();
  const isAnalyst = user?.role === "analyst" || user?.role === "administrator";

  const [myReports, setMyReports] = useState<IncidentReportListItem[]>([]);
  const [analystQueue, setAnalystQueue] = useState<IncidentReportListItem[]>([]);
  const [analystQueueTotal, setAnalystQueueTotal] = useState<number>(0);
  const [campaignStats, setCampaignStats] = useState<CampaignStats | null>(null);
  const [evidenceTotal, setEvidenceTotal] = useState<number>(0);
  const [responseOverview, setResponseOverview] = useState<ResponseDashboardOverview | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboardData = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    setError(null);
    try {
      if (isAnalyst) {
        const [queueRes, campRes, evRes, respRes] = await Promise.all([
          fetchAnalystQueue(1, 5),
          fetchCampaignStats(),
          fetchAnalystEvidenceInventory(1, 1),
          fetchResponseOverview(),
        ]);
        setAnalystQueue(queueRes.items);
        setAnalystQueueTotal(queueRes.total);
        setCampaignStats(campRes);
        setEvidenceTotal(evRes.total);
        setResponseOverview(respRes);
      } else {
        const res = await fetchMyReports(1, 5);
        setMyReports(res.items);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load workspace data.");
    } finally {
      setLoading(false);
    }
  }, [user, isAnalyst]);

  useEffect(() => {
    loadDashboardData();
  }, [loadDashboardData]);

  const citizenActions = [
    {
      step: "1",
      title: "Check a suspicious message or link",
      description:
        "Paste an unknown SMS, WhatsApp text, or URL into our scanner to inspect phishing signals safely without opening the link.",
      href: "/scanner",
      cta: "Open Threat Scanner",
      icon: Search,
    },
    {
      step: "2",
      title: "Report an online fraud incident",
      description:
        "Follow our guided 4-step form to document what happened. Card numbers and Aadhaar patterns are scrubbed automatically.",
      href: "/reports",
      cta: "Report an Incident",
      icon: FileSpreadsheet,
    },
    {
      step: "3",
      title: "Track an existing report & upload evidence",
      description:
        "Open any submitted report below to attach screenshots or message captures and check analyst review updates.",
      href: "#my-reports",
      cta: "View My Reports",
      icon: FileCheck2,
    },
  ];

  const analystTools = [
    { title: "Incident Triage Queue", href: "/analyst/reports", icon: ShieldAlert },
    { title: "Evidence Vault", href: "/analyst/evidence", icon: FileCheck2 },
    { title: "ThreatGraph", href: "/analyst/threatgraph", icon: Share2 },
    { title: "Campaigns", href: "/analyst/campaigns", icon: Workflow },
    { title: "Risk Intelligence", href: "/analyst/risk", icon: Gauge },
    { title: "External Intelligence", href: "/analyst/intelligence", icon: Globe },
    { title: "Response Desk", href: "/analyst/response", icon: Radio },
  ];

  return (
    <ProtectedRoute>
      <ApplicationShell>
        <div className="max-w-6xl mx-auto space-y-8 pb-8">
          <PageHeader
            title={`Welcome, ${user?.display_name || "User"}`}
            description={
              isAnalyst
                ? "Review pending incident reports, inspect ThreatGraph connections, and coordinate verified response cases."
                : "What can you do here? Check a suspicious message, report an online fraud incident, or track your submitted reports."
            }
            badge={
              <Badge tone="info" showIcon>
                {user?.role.toUpperCase()}
              </Badge>
            }
            actions={
              <Link
                href="/scanner"
                className="h-9 inline-flex items-center gap-2 px-4 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-xs font-medium transition-colors shadow-tactile"
              >
                <Search className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Check a message or link</span>
              </Link>
            }
          />

          {error && (
            <AlertBanner
              tone="error"
              title="Unable to load dashboard data"
              message={error}
              action={
                <button
                  type="button"
                  onClick={loadDashboardData}
                  className="px-3 py-1.5 rounded bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-primary text-xs font-medium"
                >
                  Retry
                </button>
              }
            />
          )}

          {isAnalyst ? (
            <>
              {/* Live Analyst Telemetry Summary */}
              {loading ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  <CardSkeleton />
                  <CardSkeleton />
                  <CardSkeleton />
                  <CardSkeleton />
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  <Link
                    href="/analyst/reports"
                    className="border border-vyuh-border-subtle bg-vyuh-surface hover:border-vyuh-border-strong rounded-lg p-5 space-y-1 shadow-tactile transition-colors"
                  >
                    <div className="text-xs font-medium text-vyuh-text-secondary">
                      Incident Reports
                    </div>
                    <div className="text-2xl font-semibold tabular-nums text-vyuh-text-primary">
                      {analystQueueTotal}
                    </div>
                    <div className="text-xs text-vyuh-accent">Open triage queue &rarr;</div>
                  </Link>

                  <Link
                    href="/analyst/campaigns"
                    className="border border-vyuh-border-subtle bg-vyuh-surface hover:border-vyuh-border-strong rounded-lg p-5 space-y-1 shadow-tactile transition-colors"
                  >
                    <div className="text-xs font-medium text-vyuh-text-secondary">
                      Campaign Candidates
                    </div>
                    <div className="text-2xl font-semibold tabular-nums text-vyuh-text-primary">
                      {campaignStats?.total_campaigns ?? 0}
                    </div>
                    <div className="text-xs text-vyuh-text-muted">
                      {campaignStats?.confirmed_campaigns ?? 0} confirmed
                    </div>
                  </Link>

                  <Link
                    href="/analyst/evidence"
                    className="border border-vyuh-border-subtle bg-vyuh-surface hover:border-vyuh-border-strong rounded-lg p-5 space-y-1 shadow-tactile transition-colors"
                  >
                    <div className="text-xs font-medium text-vyuh-text-secondary">
                      Evidence Items
                    </div>
                    <div className="text-2xl font-semibold tabular-nums text-vyuh-text-primary">
                      {evidenceTotal}
                    </div>
                    <div className="text-xs text-vyuh-accent">Inspect vault &rarr;</div>
                  </Link>

                  <Link
                    href="/analyst/response"
                    className="border border-vyuh-border-subtle bg-vyuh-surface hover:border-vyuh-border-strong rounded-lg p-5 space-y-1 shadow-tactile transition-colors"
                  >
                    <div className="text-xs font-medium text-vyuh-text-secondary">
                      Response Cases
                    </div>
                    <div className="text-2xl font-semibold tabular-nums text-vyuh-text-primary">
                      {responseOverview?.open_cases ?? 0}
                    </div>
                    <div className="text-xs text-vyuh-text-muted">
                      {responseOverview?.awaiting_approval_count ?? 0} awaiting approval
                    </div>
                  </Link>
                </div>
              )}

              {/* Recent Incident Queue Table */}
              <section className="space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-vyuh-text-primary">
                    Recent Incident Queue
                  </h2>
                  <Link
                    href="/analyst/reports"
                    className="text-xs font-medium text-vyuh-accent hover:underline"
                  >
                    View all reports &rarr;
                  </Link>
                </div>

                {loading ? (
                  <TableSkeleton rows={4} />
                ) : analystQueue.length === 0 ? (
                  <EmptyState
                    icon={<ShieldAlert className="h-5 w-5" />}
                    title="No incident reports in queue"
                    description="New citizen submissions will appear here for analyst triage."
                  />
                ) : (
                  <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg overflow-hidden shadow-tactile">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left border-collapse text-sm">
                        <thead>
                          <tr className="border-b border-vyuh-border-subtle bg-vyuh-base text-xs font-medium text-vyuh-text-secondary">
                            <th className="py-3 px-4">Reference</th>
                            <th className="py-3 px-4">Category</th>
                            <th className="py-3 px-4">Status</th>
                            <th className="py-3 px-4">Submitted</th>
                            <th className="py-3 px-4 text-right">Action</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-vyuh-border-subtle">
                          {analystQueue.map((inc) => {
                            const st = STATUS_LABELS[inc.status] || {
                              label: inc.status,
                              tone: "neutral" as BadgeTone,
                            };
                            return (
                              <tr
                                key={inc.id}
                                className="hover:bg-vyuh-surface-hover/60 transition-colors"
                              >
                                <td className="py-3 px-4 font-mono text-xs font-medium text-vyuh-text-code">
                                  {inc.report_reference}
                                </td>
                                <td className="py-3 px-4 text-xs text-vyuh-text-primary capitalize">
                                  {inc.category.replace(/_/g, " ")}
                                </td>
                                <td className="py-3 px-4">
                                  <Badge tone={st.tone}>{st.label}</Badge>
                                </td>
                                <td className="py-3 px-4 text-xs text-vyuh-text-muted tabular-nums">
                                  {new Date(inc.submitted_at).toLocaleDateString()}
                                </td>
                                <td className="py-3 px-4 text-right">
                                  <Link
                                    href={`/analyst/reports/${inc.id}`}
                                    className="text-xs font-medium text-vyuh-accent hover:underline"
                                  >
                                    Investigate &rarr;
                                  </Link>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </section>

              {/* Analyst Quick Workspaces */}
              <section className="space-y-3">
                <h2 className="text-sm font-semibold text-vyuh-text-primary">
                  Investigation Workspaces
                </h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                  {analystTools.map((tool) => {
                    const Icon = tool.icon;
                    return (
                      <Link
                        key={tool.href}
                        href={tool.href}
                        className="border border-vyuh-border-subtle bg-vyuh-surface hover:border-vyuh-border-strong rounded-md p-3.5 flex items-center justify-between gap-2 transition-colors shadow-tactile"
                      >
                        <div className="flex items-center gap-2.5 min-w-0">
                          <Icon className="h-4 w-4 text-vyuh-accent shrink-0" aria-hidden="true" />
                          <span className="text-xs font-medium text-vyuh-text-primary truncate">
                            {tool.title}
                          </span>
                        </div>
                        <ArrowRight className="h-3.5 w-3.5 text-vyuh-text-muted shrink-0" aria-hidden="true" />
                      </Link>
                    );
                  })}
                </div>
              </section>
            </>
          ) : (
            <>
              {/* Citizen 3 Primary Actions */}
              <section aria-labelledby="citizen-actions-heading" className="space-y-3">
                <h2
                  id="citizen-actions-heading"
                  className="text-sm font-semibold text-vyuh-text-primary"
                >
                  What you can do here
                </h2>
                <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg divide-y divide-vyuh-border-subtle shadow-card">
                  {citizenActions.map((item) => {
                    const Icon = item.icon;
                    return (
                      <div
                        key={item.step}
                        className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                      >
                        <div className="flex items-start gap-3.5">
                          <span className="h-7 w-7 rounded-full bg-vyuh-accent-subtle text-vyuh-accent flex items-center justify-center text-xs font-semibold shrink-0">
                            {item.step}
                          </span>
                          <div className="space-y-1">
                            <div className="flex items-center gap-2">
                              <Icon
                                className="h-4 w-4 text-vyuh-text-secondary"
                                aria-hidden="true"
                              />
                              <h3 className="text-sm font-semibold text-vyuh-text-primary">
                                {item.title}
                              </h3>
                            </div>
                            <p className="text-xs sm:text-sm text-vyuh-text-secondary max-w-2xl leading-relaxed">
                              {item.description}
                            </p>
                          </div>
                        </div>
                        <Link
                          href={item.href}
                          className="h-9 inline-flex items-center gap-1.5 px-3.5 rounded-md border border-vyuh-border-hairline bg-vyuh-base hover:bg-vyuh-surface-hover text-xs font-medium text-vyuh-text-primary shrink-0 self-start sm:self-center transition-colors"
                        >
                          <span>{item.cta}</span>
                          <ArrowRight className="h-3.5 w-3.5 text-vyuh-accent" aria-hidden="true" />
                        </Link>
                      </div>
                    );
                  })}
                </div>
              </section>

              {/* Citizen's Actual Reports */}
              <section id="my-reports" className="space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-vyuh-text-primary">
                    My Submitted Reports
                  </h2>
                  <Link
                    href="/reports"
                    className="text-xs font-medium text-vyuh-accent hover:underline"
                  >
                    Open full reporting desk &rarr;
                  </Link>
                </div>

                {loading ? (
                  <TableSkeleton rows={3} />
                ) : myReports.length === 0 ? (
                  <EmptyState
                    icon={<FileSpreadsheet className="h-5 w-5" />}
                    title="You have not submitted any reports yet"
                    description="If you received a phishing link, scam SMS, or fraudulent UPI request, submit a report to preserve evidence and receive a tracking reference."
                    action={
                      <Link
                        href="/reports"
                        className="h-9 inline-flex items-center gap-1.5 px-4 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-xs font-medium transition-colors"
                      >
                        <span>Report an Incident</span>
                      </Link>
                    }
                  />
                ) : (
                  <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg overflow-hidden shadow-tactile">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left border-collapse text-sm">
                        <thead>
                          <tr className="border-b border-vyuh-border-subtle bg-vyuh-base text-xs font-medium text-vyuh-text-secondary">
                            <th className="py-3 px-4">Reference ID</th>
                            <th className="py-3 px-4">Category</th>
                            <th className="py-3 px-4">Status</th>
                            <th className="py-3 px-4">Submitted</th>
                            <th className="py-3 px-4 text-right">Details</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-vyuh-border-subtle">
                          {myReports.map((rep) => {
                            const st = STATUS_LABELS[rep.status] || {
                              label: rep.status,
                              tone: "neutral" as BadgeTone,
                            };
                            return (
                              <tr
                                key={rep.id}
                                className="hover:bg-vyuh-surface-hover/60 transition-colors"
                              >
                                <td className="py-3 px-4 font-mono text-xs font-medium text-vyuh-text-code">
                                  {rep.report_reference}
                                </td>
                                <td className="py-3 px-4 text-xs text-vyuh-text-primary capitalize">
                                  {rep.category.replace(/_/g, " ")}
                                </td>
                                <td className="py-3 px-4">
                                  <Badge tone={st.tone}>{st.label}</Badge>
                                </td>
                                <td className="py-3 px-4 text-xs text-vyuh-text-muted tabular-nums">
                                  {new Date(rep.submitted_at).toLocaleDateString()}
                                </td>
                                <td className="py-3 px-4 text-right">
                                  <Link
                                    href={`/reports/${rep.id}`}
                                    className="text-xs font-medium text-vyuh-accent hover:underline"
                                  >
                                    Track &amp; Evidence &rarr;
                                  </Link>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </section>
            </>
          )}

          {/* Bottom Split: Official Resources & Live Service Health */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg p-5 space-y-3 shadow-tactile">
              <div className="flex items-center gap-2 pb-2.5 border-b border-vyuh-border-subtle">
                <PhoneCall className="h-4 w-4 text-vyuh-accent" aria-hidden="true" />
                <h2 className="text-sm font-semibold text-vyuh-text-primary">
                  Official Cybercrime Assistance
                </h2>
              </div>
              <p className="text-xs sm:text-sm text-vyuh-text-secondary leading-relaxed">
                If money has been debited or an account was compromised, contact official channels
                immediately in addition to documenting evidence in VYUH:
              </p>
              <ul className="space-y-1.5 text-xs sm:text-sm text-vyuh-text-secondary">
                <li>
                  &bull; India National Cybercrime Helpline:{" "}
                  <strong className="font-mono text-vyuh-text-primary">1930</strong>
                </li>
                <li>
                  &bull; National Reporting Portal:{" "}
                  <span className="font-mono text-vyuh-text-code">cybercrime.gov.in</span>
                </li>
                <li>&bull; Contact your bank immediately to freeze affected cards or UPI IDs.</li>
              </ul>
            </div>

            <ServiceStatusPanel />
          </div>
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

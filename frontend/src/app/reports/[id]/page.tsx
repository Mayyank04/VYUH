"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { CitizenEvidenceSection } from "@/components/evidence/CitizenEvidenceSection";
import { fetchMyReportDetail } from "@/lib/incidentApi";
import { IncidentPriority, IncidentReportDetail, IncidentStatus } from "@/types/incident";
import {
  AlertTriangle,
  ArrowLeft,
  Check,
  Clock,
  Copy,
  ExternalLink,
  FileSpreadsheet,
  HelpCircle,
  Lock,
  Shield,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";

export default function CitizenReportDetailPage() {
  const params = useParams();
  const router = useRouter();
  const reportId = params?.id as string;

  const [report, setReport] = useState<IncidentReportDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  useEffect(() => {
    if (!reportId) return;
    setIsLoading(true);
    fetchMyReportDetail(reportId)
      .then(setReport)
      .catch((err: unknown) => {
        setErrorMessage(err instanceof Error ? err.message : "Failed to load report.");
      })
      .finally(() => setIsLoading(false));
  }, [reportId]);

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const getStatusBadge = (st: IncidentStatus) => {
    const label = `[${st.replace("_", " ").toUpperCase()}]`;
    if (st === "resolved" || st === "closed") {
      return <span className="font-mono text-xs px-2 py-0.5 rounded-sm bg-vyuh-verdict-clean/20 text-vyuh-verdict-clean border border-vyuh-verdict-clean/40 font-bold">{label}</span>;
    }
    if (st === "under_review" || st === "escalated") {
      return <span className="font-mono text-xs px-2 py-0.5 rounded-sm bg-vyuh-verdict-high/20 text-vyuh-verdict-high border border-vyuh-verdict-high/40 font-bold">{label}</span>;
    }
    if (st === "triage" || st === "needs_information") {
      return <span className="font-mono text-xs px-2 py-0.5 rounded-sm bg-vyuh-verdict-suspicious/20 text-vyuh-verdict-suspicious border border-vyuh-verdict-suspicious/40 font-bold">{label}</span>;
    }
    return <span className="font-mono text-xs px-2 py-0.5 rounded-sm bg-vyuh-accent/15 text-vyuh-accent border border-vyuh-accent/40 font-bold">{label}</span>;
  };

  const getPriorityBadge = (prio: IncidentPriority) => {
    const label = `[${prio.toUpperCase()}]`;
    if (prio === "urgent") {
      return <span className="font-mono text-xs px-2 py-0.5 rounded-sm bg-vyuh-verdict-critical/20 text-vyuh-verdict-critical border border-vyuh-verdict-critical/40 font-bold">{label}</span>;
    }
    if (prio === "high") {
      return <span className="font-mono text-xs px-2 py-0.5 rounded-sm bg-vyuh-verdict-high/20 text-vyuh-verdict-high border border-vyuh-verdict-high/40 font-bold">{label}</span>;
    }
    return <span className="font-mono text-xs px-2 py-0.5 rounded-sm bg-vyuh-surface text-vyuh-text-secondary border border-vyuh-border-hairline font-bold">{label}</span>;
  };

  return (
    <ProtectedRoute>
      <ApplicationShell>
        <div className="space-y-6 max-w-5xl mx-auto">
          {/* Back link */}
          <Link
            href="/reports"
            className="text-xs font-mono text-vyuh-text-secondary hover:text-vyuh-text-primary transition inline-flex items-center space-x-1.5"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>RETURN TO REPORTING DESK</span>
          </Link>

          {isLoading && (
            <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-12 text-center text-xs font-mono text-vyuh-text-muted">
              Loading incident report details...
            </div>
          )}

          {errorMessage && (
            <div className="p-4 rounded-sm bg-vyuh-verdict-critical/15 border border-vyuh-verdict-critical/40 text-vyuh-verdict-critical text-xs font-mono flex items-center space-x-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          {report && (
            <div className="space-y-6">
              {/* Header Card */}
              <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center space-x-2">
                    <span className="font-mono text-lg font-bold text-vyuh-accent">
                      {report.report_reference}
                    </span>
                    <span className="text-xs font-mono px-2 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-secondary uppercase">
                      {report.category.replace("_", " ")}
                    </span>
                  </div>

                  <div className="flex items-center space-x-2">
                    {getStatusBadge(report.status)}
                    {getPriorityBadge(report.priority)}
                  </div>
                </div>

                <h1 className="text-xl font-bold text-vyuh-text-primary">{report.title}</h1>

                <div className="border-t border-vyuh-border-hairline pt-3 text-xs text-vyuh-text-secondary leading-relaxed font-mono">
                  {report.report_summary}
                </div>
              </div>

              {/* Narrative & Context Card */}
              <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-4">
                <h2 className="text-xs font-mono font-bold text-vyuh-text-muted uppercase tracking-wider">
                  Incident Narrative & Submitted Details
                </h2>

                <div className="p-3.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-xs font-mono text-vyuh-text-code leading-relaxed whitespace-pre-wrap">
                  {report.description}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 text-xs font-mono pt-2">
                  <div className="p-2.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline">
                    <span className="text-vyuh-text-muted block text-[10px]">INGRESS CHANNEL</span>
                    <span className="text-vyuh-text-primary uppercase font-bold">{report.channel.replace("_", " ")}</span>
                  </div>

                  <div className="p-2.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline">
                    <span className="text-vyuh-text-muted block text-[10px]">SUSPECT SENDER / CALLER</span>
                    <span className="text-vyuh-text-primary font-bold">{report.suspected_sender || "Not Specified"}</span>
                  </div>

                  <div className="p-2.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline">
                    <span className="text-vyuh-text-muted block text-[10px]">TARGET SERVICE</span>
                    <span className="text-vyuh-text-primary font-bold">{report.affected_service || "Not Specified"}</span>
                  </div>

                  <div className="p-2.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline">
                    <span className="text-vyuh-text-muted block text-[10px]">FINANCIAL LOSS</span>
                    <span className={report.financial_loss_occurred ? "text-vyuh-verdict-critical font-bold" : "text-vyuh-text-secondary"}>
                      {report.financial_loss_occurred
                        ? `INR ${report.estimated_loss_amount?.toLocaleString() || "Reported"}`
                        : "None Reported"}
                    </span>
                  </div>

                  <div className="p-2.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline">
                    <span className="text-vyuh-text-muted block text-[10px]">ONGOING STATUS</span>
                    <span className={report.ongoing ? "text-vyuh-verdict-critical font-bold" : "text-vyuh-text-secondary"}>
                      {report.ongoing ? "Active Threat" : "Concluded"}
                    </span>
                  </div>

                  <div className="p-2.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline">
                    <span className="text-vyuh-text-muted block text-[10px]">SUBMISSION DATE (UTC)</span>
                    <span className="text-vyuh-text-primary font-bold">{new Date(report.submitted_at).toUTCString()}</span>
                  </div>
                </div>
              </div>

              {/* Extracted Indicators Table (Defanged & Safe) */}
              <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-xs font-mono font-bold text-vyuh-text-muted uppercase tracking-wider">
                    Extracted Observable Indicators ({report.indicators.length})
                  </h2>
                  <span className="text-[11px] font-mono text-vyuh-evidence-verified">
                    [DEFANGED FOR SAFE HANDLING]
                  </span>
                </div>

                {report.indicators.length === 0 ? (
                  <div className="text-center py-4 text-xs font-mono text-vyuh-text-muted">
                    No network or identity indicators extracted from report text.
                  </div>
                ) : (
                  <div className="border border-vyuh-border-hairline rounded-sm overflow-hidden">
                    <table className="w-full text-left text-xs font-mono">
                      <thead className="bg-vyuh-surface border-b border-vyuh-border-hairline text-vyuh-text-muted text-[11px]">
                        <tr>
                          <th className="py-2.5 px-3">TYPE</th>
                          <th className="py-2.5 px-3">DEFANGED VALUE</th>
                          <th className="py-2.5 px-3">SOURCE</th>
                          <th className="py-2.5 px-3 text-right">ACTION</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-vyuh-border-hairline bg-vyuh-elevated">
                        {report.indicators.map((ind, idx) => (
                          <tr key={idx} className="hover:bg-vyuh-surface/40 transition">
                            <td className="py-2 px-3">
                              <span className="text-[10px] uppercase font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-secondary">
                                {ind.indicator_type}
                              </span>
                            </td>
                            <td className="py-2 px-3 text-vyuh-text-code select-all">
                              {/* NON-CLICKABLE TEXT: never rendered as <a> */}
                              {ind.defanged_value}
                            </td>
                            <td className="py-2 px-3 text-vyuh-text-muted text-[11px]">
                              [{ind.source_field}]
                            </td>
                            <td className="py-2 px-3 text-right">
                              <button
                                type="button"
                                onClick={() => handleCopy(ind.defanged_value, String(idx))}
                                className="text-[11px] font-mono px-2 py-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition inline-flex items-center space-x-1"
                              >
                                {copiedId === String(idx) ? (
                                  <>
                                    <Check className="w-3 h-3 text-vyuh-evidence-verified" />
                                    <span>COPIED</span>
                                  </>
                                ) : (
                                  <>
                                    <Copy className="w-3 h-3" />
                                    <span>COPY</span>
                                  </>
                                )}
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {/* Secure Evidence Vault */}
              <CitizenEvidenceSection reportId={report.id} />

              {/* Lifecycle Timeline */}
              <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-3">
                <h2 className="text-xs font-mono font-bold text-vyuh-text-muted uppercase tracking-wider">
                  Lifecycle Milestones & Status History
                </h2>

                <div className="space-y-2">
                  {report.timeline.map((evt, idx) => (
                    <div
                      key={idx}
                      className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3 flex items-start space-x-3 text-xs font-mono"
                    >
                      <Clock className="w-4 h-4 text-vyuh-accent shrink-0 mt-0.5" />
                      <div className="space-y-0.5 flex-1">
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-vyuh-text-primary">[{evt.event_type}]</span>
                          <span className="text-[11px] text-vyuh-text-muted">
                            {new Date(evt.event_time).toLocaleString()}
                          </span>
                        </div>
                        <p className="text-vyuh-text-secondary text-[11px]">{evt.description}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Support & Official Reporting Escalation Notice */}
              <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 space-y-2 text-xs">
                <div className="flex items-center space-x-2 text-vyuh-text-primary font-bold font-mono">
                  <Shield className="w-4 h-4 text-vyuh-accent" />
                  <span>NEXT STEPS & EMERGENCY ESCALATION</span>
                </div>
                <p className="text-vyuh-text-secondary leading-relaxed">
                  Cybersecurity analysts at VYUH utilize submitted indicators to protect the community from emerging phishing and fraud campaigns.
                  If you have suffered financial loss or identity theft, please take official action:
                </p>
                <div className="flex flex-wrap items-center gap-4 pt-1 font-mono text-xs">
                  <span className="text-vyuh-text-primary font-bold">
                    📞 National Cyber Crime Helpline: <strong className="text-vyuh-accent">1930</strong>
                  </span>
                  <a
                    href="https://cybercrime.gov.in"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-vyuh-accent hover:underline inline-flex items-center space-x-1"
                  >
                    <span>Official Portal: cybercrime.gov.in</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              </div>
            </div>
          )}
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

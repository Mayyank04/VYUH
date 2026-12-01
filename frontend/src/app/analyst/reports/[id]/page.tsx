"use client";

import React, { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { AnalystEvidenceSection } from "@/components/evidence/AnalystEvidenceSection";
import { RiskDossierPanel } from "@/components/risk/RiskDossierPanel";
import { useAuth } from "@/context/AuthContext";
import {
  addAnalystNote,
  assignReportAnalyst,
  fetchAnalystReportDetail,
  updateReportPriority,
  updateReportStatus,
} from "@/lib/incidentApi";
import {
  IncidentIndicator,
  IncidentNote,
  IncidentPriority,
  IncidentReportDetail,
  IncidentStatus,
  ReportNoteType,
} from "@/types/incident";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  Filter,
  Layers,
  Lock,
  RefreshCw,
  Send,
  Shield,
  ShieldAlert,
  UserCheck,
  UserX,
} from "lucide-react";

export default function AnalystReportDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuth();
  const reportId = params?.id as string;

  const [report, setReport] = useState<IncidentReportDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  // Status transition state
  const [newStatus, setNewStatus] = useState<IncidentStatus | "">("");
  const [statusReason, setStatusReason] = useState("");
  const [isUpdatingStatus, setIsUpdatingStatus] = useState(false);

  // Priority update state
  const [newPriority, setNewPriority] = useState<IncidentPriority | "">("");
  const [priorityReason, setPriorityReason] = useState("");
  const [isUpdatingPriority, setIsUpdatingPriority] = useState(false);

  // Note creation state
  const [noteType, setNoteType] = useState<ReportNoteType>("internal_triage");
  const [noteContent, setNoteContent] = useState("");
  const [isAddingNote, setIsAddingNote] = useState(false);

  // Assignment state
  const [isUpdatingAssignment, setIsUpdatingAssignment] = useState(false);

  // Copy helper
  const [copiedIndicatorId, setCopiedIndicatorId] = useState<string | null>(null);

  const loadReport = useCallback(async () => {
    if (!reportId) return;
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const data = await fetchAnalystReportDetail(reportId);
      setReport(data);
      setNewStatus(data.status);
      setNewPriority(data.priority);
    } catch (err: unknown) {
      setErrorMessage(
        err instanceof Error ? err.message : "Failed to load incident report detail"
      );
    } finally {
      setIsLoading(false);
    }
  }, [reportId]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const handleCopyText = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedIndicatorId(id);
    setTimeout(() => setCopiedIndicatorId(null), 2000);
  };

  const handleStatusSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!report || !newStatus || newStatus === report.status) return;
    if (!statusReason.trim()) {
      setErrorMessage("A rationale is required for status transitions.");
      return;
    }

    setIsUpdatingStatus(true);
    setErrorMessage(null);
    try {
      const updated = await updateReportStatus(report.id, newStatus as IncidentStatus, statusReason.trim());
      setReport(updated);
      setStatusReason("");
      setActionSuccess(`Status transitioned to ${newStatus.toUpperCase()}`);
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to update status");
    } finally {
      setIsUpdatingStatus(false);
    }
  };

  const handlePrioritySubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!report || !newPriority || newPriority === report.priority) return;
    if (!priorityReason.trim()) {
      setErrorMessage("An operational justification is required to override priority.");
      return;
    }

    setIsUpdatingPriority(true);
    setErrorMessage(null);
    try {
      const updated = await updateReportPriority(report.id, newPriority as IncidentPriority, priorityReason.trim());
      setReport(updated);
      setPriorityReason("");
      setActionSuccess(`Priority updated to ${newPriority.toUpperCase()}`);
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to update priority");
    } finally {
      setIsUpdatingPriority(false);
    }
  };

  const handleNoteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!report || !noteContent.trim()) return;

    setIsAddingNote(true);
    setErrorMessage(null);
    try {
      const newNote = await addAnalystNote(report.id, noteType, noteContent.trim());
      setReport((prev) =>
        prev
          ? {
              ...prev,
              notes: [...prev.notes, newNote],
            }
          : prev
      );
      setNoteContent("");
      setActionSuccess("Internal analyst note recorded.");
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to add analyst note");
    } finally {
      setIsAddingNote(false);
    }
  };

  const handleToggleAssignment = async () => {
    if (!report) return;
    setIsUpdatingAssignment(true);
    setErrorMessage(null);

    const isAssignedToMe = report.assigned_analyst_name === user?.display_name;
    const targetAnalystId = isAssignedToMe ? null : user?.id || null;
    const reason = isAssignedToMe
      ? "Analyst self-unassigned report from active queue"
      : "Analyst claimed report for investigation";

    try {
      const updated = await assignReportAnalyst(report.id, targetAnalystId, reason);
      setReport(updated);
      setActionSuccess(isAssignedToMe ? "Report unassigned" : "Report assigned to you");
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to update assignment");
    } finally {
      setIsUpdatingAssignment(false);
    }
  };

  const getStatusBadge = (status: IncidentStatus) => {
    switch (status) {
      case "submitted":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-mono font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <Clock className="w-3.5 h-3.5" />
            SUBMITTED
          </span>
        );
      case "triage":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-mono font-medium bg-purple-500/10 text-purple-400 border border-purple-500/20">
            <Filter className="w-3.5 h-3.5" />
            TRIAGE
          </span>
        );
      case "under_review":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-mono font-medium bg-blue-500/10 text-blue-400 border border-blue-500/20">
            <Shield className="w-3.5 h-3.5" />
            UNDER_REVIEW
          </span>
        );
      case "needs_information":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-mono font-medium bg-orange-500/10 text-orange-400 border border-orange-500/20">
            <AlertCircle className="w-3.5 h-3.5" />
            NEEDS_INFORMATION
          </span>
        );
      case "escalated":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-mono font-medium bg-rose-500/10 text-rose-400 border border-rose-500/20">
            <AlertTriangle className="w-3.5 h-3.5" />
            ESCALATED
          </span>
        );
      case "resolved":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-mono font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <CheckCircle2 className="w-3.5 h-3.5" />
            RESOLVED
          </span>
        );
      case "closed":
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-mono font-medium bg-slate-500/10 text-slate-400 border border-slate-500/20">
            CLOSED
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2.5 py-1 rounded text-xs font-mono bg-slate-500/10 text-slate-400 border border-slate-500/20">
            {status}
          </span>
        );
    }
  };

  const getPriorityBadge = (priority: IncidentPriority) => {
    switch (priority) {
      case "urgent":
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-mono font-bold bg-rose-500/20 text-rose-300 border border-rose-500/40">
            <AlertTriangle className="w-3 h-3 text-rose-400" />
            URGENT
          </span>
        );
      case "high":
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-mono font-semibold bg-amber-500/15 text-amber-300 border border-amber-500/30">
            HIGH
          </span>
        );
      case "normal":
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-mono bg-blue-500/10 text-blue-300 border border-blue-500/20">
            NORMAL
          </span>
        );
      case "low":
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-mono bg-slate-500/10 text-slate-400 border border-slate-500/20">
            LOW
          </span>
        );
    }
  };

  const getNoteTypeBadge = (type: ReportNoteType) => {
    switch (type) {
      case "investigation":
        return (
          <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
            INVESTIGATION
          </span>
        );
      case "internal_triage":
        return (
          <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-purple-500/10 text-purple-400 border border-purple-500/20">
            TRIAGE
          </span>
        );
      case "collaboration":
        return (
          <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
            COLLAB
          </span>
        );
      case "resolution_summary":
        return (
          <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            RESOLUTION
          </span>
        );
      default:
        return (
          <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-slate-500/10 text-slate-400 border border-slate-500/20">
            INTERNAL
          </span>
        );
    }
  };

  return (
    <ProtectedRoute requiredRole="analyst">
      <ApplicationShell>
        <div className="space-y-6 max-w-7xl mx-auto pb-12">
          {/* Top navigation & back link */}
          <div className="flex items-center justify-between gap-4">
            <Link
              href="/analyst/reports"
              className="inline-flex items-center gap-1.5 text-xs text-vyuh-text-secondary hover:text-vyuh-accent transition-colors font-mono"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              BACK TO TRIAGE QUEUE
            </Link>

            <button
              type="button"
              onClick={loadReport}
              disabled={isLoading}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-medium bg-vyuh-surface-elevated hover:bg-vyuh-border text-vyuh-text-primary border border-vyuh-border transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-3 h-3 ${isLoading ? "animate-spin" : ""}`} />
              Reload Report
            </button>
          </div>

          {/* Feedback alerts */}
          {errorMessage && (
            <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-lg flex items-center gap-2.5 text-xs text-rose-300">
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          {actionSuccess && (
            <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-lg flex items-center gap-2.5 text-xs text-emerald-300">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
              <span>{actionSuccess}</span>
            </div>
          )}

          {isLoading ? (
            <div className="p-16 text-center space-y-3 bg-vyuh-surface border border-vyuh-border rounded-lg">
              <RefreshCw className="w-6 h-6 text-vyuh-accent animate-spin mx-auto" />
              <p className="text-xs font-mono text-vyuh-text-secondary">
                RETRIEVING INVESTIGATION DOSSIER...
              </p>
            </div>
          ) : !report ? (
            <div className="p-16 text-center space-y-3 bg-vyuh-surface border border-vyuh-border rounded-lg">
              <ShieldAlert className="w-8 h-8 text-rose-400 mx-auto" />
              <p className="text-sm font-medium text-vyuh-text-primary">Incident report not found</p>
              <p className="text-xs text-vyuh-text-secondary">
                The requested reference does not exist or has been removed.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              {/* Left Column: Investigation Dossier (8 cols) */}
              <div className="lg:col-span-8 space-y-6">
                {/* Dossier Header */}
                <div className="bg-vyuh-surface border border-vyuh-border rounded-lg p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-vyuh-border pb-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs text-vyuh-text-secondary uppercase tracking-wider">
                          DOSSIER
                        </span>
                        <span className="font-mono text-base font-bold text-vyuh-accent">
                          {report.report_reference}
                        </span>
                      </div>
                      <h1 className="text-lg md:text-xl font-bold text-vyuh-text-primary">
                        {report.title}
                      </h1>
                    </div>

                    <div className="flex items-center gap-2">
                      {getStatusBadge(report.status)}
                      {getPriorityBadge(report.priority)}
                    </div>
                  </div>

                  {/* Metadata Chips */}
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs font-mono bg-vyuh-canvas/50 p-3 rounded border border-vyuh-border/60">
                    <div>
                      <span className="text-vyuh-text-secondary text-[11px] block">CATEGORY</span>
                      <span className="text-vyuh-text-primary font-medium">{report.category}</span>
                    </div>
                    <div>
                      <span className="text-vyuh-text-secondary text-[11px] block">CHANNEL</span>
                      <span className="text-vyuh-text-primary font-medium">{report.channel}</span>
                    </div>
                    <div>
                      <span className="text-vyuh-text-secondary text-[11px] block">ACTIVE THREAT</span>
                      <span className={report.ongoing ? "text-rose-400 font-bold" : "text-vyuh-text-secondary"}>
                        {report.ongoing ? "YES (ACTIVE)" : "NO"}
                      </span>
                    </div>
                    <div>
                      <span className="text-vyuh-text-secondary text-[11px] block">REPORTER ID</span>
                      <span className="text-vyuh-text-primary truncate block" title={report.reporter_user_id || "Anonymous"}>
                        {report.reporter_user_id ? report.reporter_user_id.slice(0, 12) + "..." : "Anonymous Citizen"}
                      </span>
                    </div>
                  </div>

                  {/* Citizen Narrative */}
                  <div className="space-y-1.5">
                    <span className="text-xs font-mono text-vyuh-text-secondary uppercase tracking-wider">
                      Report Narrative & Observations
                    </span>
                    <div className="p-3 bg-vyuh-canvas rounded border border-vyuh-border text-xs text-vyuh-text-primary whitespace-pre-wrap leading-relaxed font-sans">
                      {report.description}
                    </div>
                  </div>

                  {/* Attack Ingress Details */}
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3 pt-2 text-xs">
                    <div className="p-3 rounded bg-vyuh-canvas border border-vyuh-border">
                      <span className="text-[11px] font-mono text-vyuh-text-secondary block">
                        SUSPECT SENDER / PHONE
                      </span>
                      <span className="font-mono text-vyuh-text-primary font-medium">
                        {report.suspected_sender || "—"}
                      </span>
                    </div>
                    <div className="p-3 rounded bg-vyuh-canvas border border-vyuh-border">
                      <span className="text-[11px] font-mono text-vyuh-text-secondary block">
                        AFFECTED SERVICE / BRAND
                      </span>
                      <span className="text-vyuh-text-primary font-medium">
                        {report.affected_service || "—"}
                      </span>
                    </div>
                    <div className="p-3 rounded bg-vyuh-canvas border border-vyuh-border">
                      <span className="text-[11px] font-mono text-vyuh-text-secondary block">
                        FINANCIAL LOSS
                      </span>
                      <span className={`font-mono font-medium ${report.financial_loss_occurred ? "text-amber-400" : "text-vyuh-text-secondary"}`}>
                        {report.financial_loss_occurred
                          ? `${report.estimated_loss_amount || 0} ${report.currency || "INR"}`
                          : "None Reported"}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Extracted Indicators Table */}
                <div className="bg-vyuh-surface border border-vyuh-border rounded-lg overflow-hidden">
                  <div className="px-4 py-3 border-b border-vyuh-border flex items-center justify-between bg-vyuh-canvas/50">
                    <div className="flex items-center gap-2">
                      <Shield className="w-4 h-4 text-vyuh-accent" />
                      <span className="text-xs font-mono tracking-wider text-vyuh-text-primary uppercase font-medium">
                        Extracted Indicators ({report.indicators?.length || 0})
                      </span>
                    </div>
                    <span className="text-[11px] font-mono text-vyuh-text-secondary">
                      DEFANGED STATIC ARTIFACTS
                    </span>
                  </div>

                  {!report.indicators || report.indicators.length === 0 ? (
                    <div className="p-8 text-center text-xs text-vyuh-text-secondary">
                      No extractable indicators identified in this report.
                    </div>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left border-collapse text-xs">
                        <thead>
                          <tr className="border-b border-vyuh-border bg-vyuh-canvas/30 text-[11px] font-mono uppercase text-vyuh-text-secondary">
                            <th className="py-2.5 px-4 font-medium">Type</th>
                            <th className="py-2.5 px-4 font-medium">Defanged Value</th>
                            <th className="py-2.5 px-3 font-medium">Source Field</th>
                            <th className="py-2.5 px-3 font-medium">Confidence</th>
                            <th className="py-2.5 px-3 font-medium text-right">Copy</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-vyuh-border font-mono">
                          {report.indicators.map((ind: IncidentIndicator) => (
                            <tr key={ind.id} className="hover:bg-vyuh-canvas/40 transition-colors">
                              <td className="py-2.5 px-4 whitespace-nowrap">
                                <span className="px-1.5 py-0.5 rounded text-[11px] bg-vyuh-canvas border border-vyuh-border text-vyuh-accent">
                                  {ind.indicator_type}
                                </span>
                              </td>
                              <td className="py-2.5 px-4 text-vyuh-text-primary max-w-xs truncate select-all">
                                {ind.defanged_value}
                              </td>
                              <td className="py-2.5 px-3 text-vyuh-text-secondary text-[11px] whitespace-nowrap">
                                {ind.source_field}
                              </td>
                              <td className="py-2.5 px-3 whitespace-nowrap">
                                <span className="text-[11px] text-emerald-400">
                                  {ind.confidence}
                                </span>
                              </td>
                              <td className="py-2.5 px-3 text-right whitespace-nowrap">
                                <button
                                  type="button"
                                  onClick={() => handleCopyText(ind.defanged_value, ind.id)}
                                  className="inline-flex items-center gap-1 text-[11px] text-vyuh-text-secondary hover:text-vyuh-accent p-1 transition-colors"
                                  title="Copy defanged indicator"
                                >
                                  {copiedIndicatorId === ind.id ? (
                                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                                  ) : (
                                    <Copy className="w-3.5 h-3.5" />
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

                {/* Secure Evidence Vault & Custody Ledger */}
                <AnalystEvidenceSection reportId={report.id} />

                {/* Phase 8 Composite Risk Dossier */}
                <RiskDossierPanel subjectType="incident" subjectId={report.id} />

                {/* Candidate Duplicates Panel */}
                <div className="bg-vyuh-surface border border-vyuh-border rounded-lg overflow-hidden">
                  <div className="px-4 py-3 border-b border-vyuh-border flex items-center justify-between bg-vyuh-canvas/50">
                    <div className="flex items-center gap-2">
                      <Layers className="w-4 h-4 text-amber-400" />
                      <span className="text-xs font-mono tracking-wider text-vyuh-text-primary uppercase font-medium">
                        Candidate Duplicate Reports ({report.duplicate_candidates?.length || 0})
                      </span>
                    </div>
                    <span className="text-[11px] font-mono text-vyuh-text-secondary">
                      CROSS-INCIDENT CORRELATION
                    </span>
                  </div>

                  {!report.duplicate_candidates || report.duplicate_candidates.length === 0 ? (
                    <div className="p-6 text-center text-xs text-vyuh-text-secondary font-mono">
                      No potential duplicates detected based on current indicators.
                    </div>
                  ) : (
                    <div className="divide-y divide-vyuh-border">
                      {report.duplicate_candidates.map((dup) => (
                        <div
                          key={dup.report_id}
                          className="p-3.5 flex items-center justify-between gap-3 hover:bg-vyuh-canvas/30 transition-colors"
                        >
                          <div className="space-y-1">
                            <div className="flex items-center gap-2">
                              <Link
                                href={`/analyst/reports/${dup.report_id}`}
                                className="font-mono text-xs font-bold text-vyuh-accent hover:underline flex items-center gap-1"
                              >
                                {dup.report_reference}
                                <ExternalLink className="w-3 h-3" />
                              </Link>
                            </div>
                            <p className="text-[11px] font-mono text-vyuh-text-secondary">
                              Matching signals: {dup.matching_signals?.join(", ") || "Shared observables"}
                            </p>
                          </div>

                          <div className="text-right shrink-0">
                            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-mono font-medium bg-amber-500/10 text-amber-300 border border-amber-500/20">
                              {dup.shared_indicators_count} shared indicator{dup.shared_indicators_count !== 1 ? "s" : ""}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Audit Timeline */}
                <div className="bg-vyuh-surface border border-vyuh-border rounded-lg p-5 space-y-4">
                  <div className="flex items-center gap-2 border-b border-vyuh-border pb-3">
                    <Clock className="w-4 h-4 text-vyuh-accent" />
                    <span className="text-xs font-mono tracking-wider text-vyuh-text-primary uppercase font-medium">
                      Incident Lifecycle Audit Trail ({report.timeline?.length || 0})
                    </span>
                  </div>

                  {!report.timeline || report.timeline.length === 0 ? (
                    <p className="text-xs text-vyuh-text-secondary font-mono">No timeline events recorded.</p>
                  ) : (
                    <div className="relative pl-6 space-y-4 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-vyuh-border">
                      {report.timeline.map((event) => (
                        <div key={event.id} className="relative group">
                          {/* Dot indicator */}
                          <div className="absolute -left-6 top-1 w-2.5 h-2.5 rounded-full bg-vyuh-accent border-2 border-vyuh-canvas" />

                          <div className="space-y-1">
                            <div className="flex flex-wrap items-center gap-2 text-xs">
                              <span className="font-mono font-bold text-vyuh-text-primary uppercase">
                                {event.event_type.replace(/_/g, " ")}
                              </span>
                              <span className="text-[11px] font-mono text-vyuh-text-secondary ml-auto">
                                {new Date(event.event_time).toLocaleString()}
                              </span>
                            </div>

                            {event.description && (
                              <p className="text-xs text-vyuh-text-secondary bg-vyuh-canvas p-2 rounded border border-vyuh-border/60">
                                {event.description}
                              </p>
                            )}

                            {event.actor_name && (
                              <p className="text-[11px] font-mono text-vyuh-text-secondary">
                                Recorded by: <span className="text-vyuh-text-primary">{event.actor_name}</span>
                              </p>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Right Column: Triage & Analyst Action Station (4 cols) */}
              <div className="lg:col-span-4 space-y-6">
                {/* Analyst Assignment Card */}
                <div className="bg-vyuh-surface border border-vyuh-border rounded-lg p-4 space-y-3">
                  <div className="flex items-center justify-between border-b border-vyuh-border pb-2.5">
                    <span className="text-xs font-mono uppercase tracking-wider text-vyuh-text-secondary">
                      ASSIGNMENT STATUS
                    </span>
                    {report.assigned_analyst_name ? (
                      <span className="inline-flex items-center gap-1 text-emerald-400 text-xs font-mono">
                        <UserCheck className="w-3.5 h-3.5" />
                        ASSIGNED
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-slate-500 text-xs font-mono">
                        <UserX className="w-3.5 h-3.5" />
                        UNASSIGNED
                      </span>
                    )}
                  </div>

                  <div className="space-y-2">
                    <p className="text-xs text-vyuh-text-primary">
                      Current Assignee:{" "}
                      <span className="font-mono font-medium text-vyuh-accent">
                        {report.assigned_analyst_name || "None"}
                      </span>
                    </p>

                    <button
                      type="button"
                      onClick={handleToggleAssignment}
                      disabled={isUpdatingAssignment}
                      className="w-full py-1.5 px-3 rounded text-xs font-medium bg-vyuh-surface-elevated hover:bg-vyuh-border border border-vyuh-border text-vyuh-text-primary transition-all disabled:opacity-50 flex items-center justify-center gap-1.5"
                    >
                      {report.assigned_analyst_name === user?.display_name ? (
                        <>
                          <UserX className="w-3.5 h-3.5 text-rose-400" />
                          Unassign From Me
                        </>
                      ) : (
                        <>
                          <UserCheck className="w-3.5 h-3.5 text-emerald-400" />
                          Claim This Incident
                        </>
                      )}
                    </button>
                  </div>
                </div>

                {/* Status Transition Panel */}
                <div className="bg-vyuh-surface border border-vyuh-border rounded-lg p-4 space-y-3">
                  <div className="flex items-center gap-2 border-b border-vyuh-border pb-2.5">
                    <Filter className="w-4 h-4 text-vyuh-accent" />
                    <span className="text-xs font-mono uppercase tracking-wider text-vyuh-text-primary font-medium">
                      Lifecycle Governance
                    </span>
                  </div>

                  <form onSubmit={handleStatusSubmit} className="space-y-3">
                    <div className="space-y-1">
                      <label htmlFor="new-status-select" className="text-[11px] font-mono text-vyuh-text-secondary block">
                        TARGET STATUS
                      </label>
                      <select
                        id="new-status-select"
                        value={newStatus}
                        onChange={(e) => setNewStatus(e.target.value as IncidentStatus)}
                        className="w-full bg-vyuh-canvas border border-vyuh-border rounded px-2.5 py-1.5 text-xs text-vyuh-text-primary focus:outline-none focus:border-vyuh-accent"
                      >
                        <option value="submitted">SUBMITTED</option>
                        <option value="triage">TRIAGE</option>
                        <option value="under_review">UNDER REVIEW</option>
                        <option value="needs_information">NEEDS INFORMATION</option>
                        <option value="escalated">ESCALATED</option>
                        <option value="resolved">RESOLVED</option>
                        <option value="closed">CLOSED</option>
                      </select>
                    </div>

                    <div className="space-y-1">
                      <label htmlFor="status-rationale-input" className="text-[11px] font-mono text-vyuh-text-secondary block">
                        AUDIT RATIONALE (MANDATORY)
                      </label>
                      <input
                        id="status-rationale-input"
                        type="text"
                        placeholder="e.g. Initial static triage verified phishing campaign"
                        value={statusReason}
                        onChange={(e) => setStatusReason(e.target.value)}
                        className="w-full bg-vyuh-canvas border border-vyuh-border rounded px-2.5 py-1.5 text-xs text-vyuh-text-primary placeholder:text-vyuh-text-secondary focus:outline-none focus:border-vyuh-accent"
                      />
                    </div>

                    <button
                      type="submit"
                      disabled={isUpdatingStatus || !newStatus || newStatus === report.status || !statusReason.trim()}
                      className="w-full py-1.5 px-3 rounded text-xs font-medium bg-vyuh-accent text-vyuh-canvas hover:brightness-110 transition-all disabled:opacity-40 font-mono"
                    >
                      {isUpdatingStatus ? "UPDATING STATUS..." : "APPLY STATUS TRANSITION"}
                    </button>
                  </form>
                </div>

                {/* Priority Override Panel */}
                <div className="bg-vyuh-surface border border-vyuh-border rounded-lg p-4 space-y-3">
                  <div className="flex items-center gap-2 border-b border-vyuh-border pb-2.5">
                    <AlertTriangle className="w-4 h-4 text-amber-400" />
                    <span className="text-xs font-mono uppercase tracking-wider text-vyuh-text-primary font-medium">
                      Priority Override
                    </span>
                  </div>

                  <form onSubmit={handlePrioritySubmit} className="space-y-3">
                    <div className="space-y-1">
                      <label htmlFor="priority-select" className="text-[11px] font-mono text-vyuh-text-secondary block">
                        OPERATIONAL PRIORITY
                      </label>
                      <select
                        id="priority-select"
                        value={newPriority}
                        onChange={(e) => setNewPriority(e.target.value as IncidentPriority)}
                        className="w-full bg-vyuh-canvas border border-vyuh-border rounded px-2.5 py-1.5 text-xs text-vyuh-text-primary focus:outline-none focus:border-vyuh-accent"
                      >
                        <option value="low">LOW</option>
                        <option value="normal">NORMAL</option>
                        <option value="high">HIGH</option>
                        <option value="urgent">URGENT</option>
                      </select>
                    </div>

                    <div className="space-y-1">
                      <label htmlFor="priority-rationale-input" className="text-[11px] font-mono text-vyuh-text-secondary block">
                        OVERRIDE JUSTIFICATION
                      </label>
                      <input
                        id="priority-rationale-input"
                        type="text"
                        placeholder="e.g. Mass target spoofing national telecom"
                        value={priorityReason}
                        onChange={(e) => setPriorityReason(e.target.value)}
                        className="w-full bg-vyuh-canvas border border-vyuh-border rounded px-2.5 py-1.5 text-xs text-vyuh-text-primary placeholder:text-vyuh-text-secondary focus:outline-none focus:border-vyuh-accent"
                      />
                    </div>

                    <button
                      type="submit"
                      disabled={isUpdatingPriority || !newPriority || newPriority === report.priority || !priorityReason.trim()}
                      className="w-full py-1.5 px-3 rounded text-xs font-medium bg-amber-500/20 text-amber-300 border border-amber-500/40 hover:bg-amber-500/30 transition-all disabled:opacity-40 font-mono"
                    >
                      {isUpdatingPriority ? "OVERRIDING..." : "OVERRIDE PRIORITY"}
                    </button>
                  </form>
                </div>

                {/* Internal Analyst Notes */}
                <div className="bg-vyuh-surface border border-vyuh-border rounded-lg p-4 space-y-4">
                  <div className="border-b border-vyuh-border pb-2.5">
                    <div className="flex items-center gap-2">
                      <Lock className="w-4 h-4 text-vyuh-accent" />
                      <span className="text-xs font-mono uppercase tracking-wider text-vyuh-text-primary font-medium">
                        Internal Analyst Notes ({report.notes?.length || 0})
                      </span>
                    </div>
                    <span className="text-[10px] text-vyuh-text-secondary block mt-0.5">
                      Confidential. Never exposed to citizen reporters.
                    </span>
                  </div>

                  {/* Notes Feed */}
                  <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
                    {!report.notes || report.notes.length === 0 ? (
                      <p className="text-xs text-vyuh-text-secondary font-mono text-center py-4">
                        No internal notes recorded.
                      </p>
                    ) : (
                      report.notes.map((note: IncidentNote) => (
                        <div
                          key={note.id}
                          className="p-3 rounded bg-vyuh-canvas border border-vyuh-border space-y-1.5 text-xs"
                        >
                          <div className="flex items-center justify-between gap-2">
                            {getNoteTypeBadge(note.note_type)}
                            <span className="text-[10px] font-mono text-vyuh-text-secondary">
                              {new Date(note.created_at).toLocaleDateString()}
                            </span>
                          </div>
                          <p className="text-vyuh-text-primary leading-relaxed whitespace-pre-wrap font-sans">
                            {note.content}
                          </p>
                          <div className="text-[10px] font-mono text-vyuh-text-secondary pt-1 border-t border-vyuh-border/40">
                            By: {note.author_name || "Analyst"}
                          </div>
                        </div>
                      ))
                    )}
                  </div>

                  {/* Add Note Form */}
                  <form onSubmit={handleNoteSubmit} className="space-y-2.5 pt-2 border-t border-vyuh-border">
                    <div className="space-y-1">
                      <label htmlFor="note-type-select" className="text-[11px] font-mono text-vyuh-text-secondary block">
                        NOTE TYPE
                      </label>
                      <select
                        id="note-type-select"
                        value={noteType}
                        onChange={(e) => setNoteType(e.target.value as ReportNoteType)}
                        className="w-full bg-vyuh-canvas border border-vyuh-border rounded px-2.5 py-1 text-xs text-vyuh-text-primary focus:outline-none focus:border-vyuh-accent"
                      >
                        <option value="internal_triage">Internal Triage</option>
                        <option value="investigation">Investigation Lead</option>
                        <option value="collaboration">External Collaboration</option>
                        <option value="resolution_summary">Resolution Summary</option>
                      </select>
                    </div>

                    <div className="space-y-1">
                      <label htmlFor="note-content-input" className="text-[11px] font-mono text-vyuh-text-secondary block">
                        NOTE CONTENT
                      </label>
                      <textarea
                        id="note-content-input"
                        rows={3}
                        placeholder="Record investigation findings, threat attribution notes, or coordination logs..."
                        value={noteContent}
                        onChange={(e) => setNoteContent(e.target.value)}
                        className="w-full bg-vyuh-canvas border border-vyuh-border rounded p-2 text-xs text-vyuh-text-primary placeholder:text-vyuh-text-secondary focus:outline-none focus:border-vyuh-accent resize-none"
                      />
                    </div>

                    <button
                      type="submit"
                      disabled={isAddingNote || !noteContent.trim()}
                      className="w-full py-1.5 px-3 rounded text-xs font-medium bg-vyuh-surface-elevated hover:bg-vyuh-border border border-vyuh-border text-vyuh-text-primary transition-all disabled:opacity-40 flex items-center justify-center gap-1.5 font-mono"
                    >
                      <Send className="w-3 h-3 text-vyuh-accent" />
                      {isAddingNote ? "RECORDING..." : "RECORD INTERNAL NOTE"}
                    </button>
                  </form>
                </div>
              </div>
            </div>
          )}
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

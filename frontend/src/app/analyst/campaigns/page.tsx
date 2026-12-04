"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronRight,
  ExternalLink,
  Eye,
  GitFork,
  GitMerge,
  Info,
  Play,
  RefreshCw,
  Search,
  Shield,
  ShieldAlert,
  Workflow,
  X,
} from "lucide-react";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { CampaignMergeModal } from "@/components/campaign/CampaignMergeModal";
import { CampaignMiniGraph } from "@/components/campaign/CampaignMiniGraph";
import { CampaignReviewModal } from "@/components/campaign/CampaignReviewModal";
import { CampaignSplitModal } from "@/components/campaign/CampaignSplitModal";
import { RiskDossierPanel } from "@/components/risk/RiskDossierPanel";
import {
  fetchCampaignStats,
  getCampaignDetail,
  getCampaignGraph,
  listCampaigns,
  mergeCampaigns,
  removeIncidentMembership,
  reviewCampaign,
  splitCampaign,
  triggerCampaignDetection,
} from "@/lib/campaignApi";
import {
  CampaignDetail,
  CampaignGraphResponse,
  CampaignStats,
  CampaignStatus,
  CampaignSummary,
} from "@/types/campaign";

export default function AnalystCampaignWorkstationPage() {
  // State: Data
  const [stats, setStats] = useState<CampaignStats | null>(null);
  const [campaigns, setCampaigns] = useState<CampaignSummary[]>([]);
  const [totalCampaigns, setTotalCampaigns] = useState(0);
  const [listError, setListError] = useState<string | null>(null);
  const [selectedCampaignId, setSelectedCampaignId] = useState<string | null>(null);
  const [campaignDetail, setCampaignDetail] = useState<CampaignDetail | null>(null);
  const [graphData, setGraphData] = useState<CampaignGraphResponse | null>(null);

  // State: UI & Filters
  const [activeTab, setActiveTab] = useState<"explanations" | "incidents" | "infrastructure" | "graph" | "timeline" | "risk">("explanations");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const [isLoadingList, setIsLoadingList] = useState(true);
  const [isLoadingDetail, setIsLoadingDetail] = useState(false);
  const [isDetecting, setIsDetecting] = useState(false);
  const [notification, setNotification] = useState<string | null>(null);

  // Modals
  const [reviewModalTarget, setReviewModalTarget] = useState<CampaignStatus | null>(null);
  const [showSplitModal, setShowSplitModal] = useState(false);
  const [showMergeModal, setShowMergeModal] = useState(false);

  // 1. Fetch Stats
  const loadStats = useCallback(async () => {
    try {
      const s = await fetchCampaignStats();
      setStats(s);
    } catch {
      // Ignored
    }
  }, []);

  // 2. Fetch Campaign List
  const loadCampaigns = useCallback(async () => {
    try {
      setIsLoadingList(true);
      const res = await listCampaigns({
        page: currentPage,
        page_size: 15,
        status: statusFilter,
        q: searchQuery.trim() || undefined,
      });
      setListError(null);
      setCampaigns(res.items);
      setTotalCampaigns(res.total);

      // Auto-select first candidate if none selected
      if (!selectedCampaignId && res.items.length > 0) {
        setSelectedCampaignId(res.items[0].id);
      }
    } catch (err) {
      setListError(err instanceof Error ? err.message : "Failed to load campaigns.");
    } finally {
      setIsLoadingList(false);
    }
  }, [currentPage, statusFilter, searchQuery, selectedCampaignId]);

  // 3. Fetch Selected Campaign Detail & Graph
  const loadCampaignDetail = useCallback(async (campId: string) => {
    try {
      setIsLoadingDetail(true);
      const detail = await getCampaignDetail(campId);
      setCampaignDetail(detail);

      // Also fetch graph layout
      try {
        const g = await getCampaignGraph(campId);
        setGraphData(g);
      } catch {
        setGraphData(null);
      }
    } catch {
      setCampaignDetail(null);
    } finally {
      setIsLoadingDetail(false);
    }
  }, []);

  // Initial load
  useEffect(() => {
    loadStats();
    loadCampaigns();
  }, [loadStats, loadCampaigns]);

  // When selection changes
  useEffect(() => {
    if (selectedCampaignId) {
      loadCampaignDetail(selectedCampaignId);
    } else {
      setCampaignDetail(null);
      setGraphData(null);
    }
  }, [selectedCampaignId, loadCampaignDetail]);

  // Trigger Manual Detection
  const handleTriggerDetection = async () => {
    try {
      setIsDetecting(true);
      setNotification(null);
      const run = await triggerCampaignDetection({ time_window_days: 90 });
      setNotification(
        `Detection run complete (${run.run_reference}): Generated ${run.candidates_generated} candidates, updated ${run.candidates_updated}, rejected ${run.groups_rejected_by_rules} generic groups.`
      );
      await loadStats();
      await loadCampaigns();
    } catch (err: any) {
      setNotification(err?.message || "Campaign detection failed.");
    } finally {
      setIsDetecting(false);
      setTimeout(() => setNotification(null), 8000);
    }
  };

  // Lifecycle Review action
  const handleReviewConfirm = async (status: CampaignStatus, rationale: string) => {
    if (!campaignDetail) return;
    await reviewCampaign(campaignDetail.id, status, rationale);
    setNotification(`Campaign cluster updated to ${status.toUpperCase()}.`);
    await loadStats();
    await loadCampaigns();
    await loadCampaignDetail(campaignDetail.id);
    setTimeout(() => setNotification(null), 5000);
  };

  const getStatusBadge = (status: CampaignStatus | string) => {
    switch (status) {
      case "candidate":
        return "bg-cyan-950/60 text-cyan-300 border-cyan-800";
      case "confirmed":
        return "bg-emerald-950/60 text-emerald-300 border-emerald-800";
      case "under_review":
        return "bg-amber-950/60 text-amber-300 border-amber-800";
      case "monitoring":
        return "bg-indigo-950/60 text-indigo-300 border-indigo-800";
      case "rejected":
        return "bg-rose-950/60 text-rose-300 border-rose-800";
      default:
        return "bg-vyuh-surface text-vyuh-text-muted border-vyuh-border-hairline";
    }
  };

  return (
    <ProtectedRoute requiredRole="analyst">
      <ApplicationShell>
        <div className="flex flex-col h-[calc(100vh-3.5rem)] overflow-hidden bg-vyuh-canvas text-vyuh-text-primary">
          {/* 1. Operational Telemetry Header */}
          <header className="border-b border-vyuh-border-hairline bg-vyuh-elevated px-4 py-2 flex flex-wrap items-center justify-between gap-3 shrink-0">
            <div className="flex items-center space-x-3">
              <div className="p-1.5 bg-cyan-950/40 border border-cyan-800 rounded-xs text-cyan-400">
                <Workflow className="h-4 w-4" />
              </div>
              <div>
                <h1 className="text-sm font-semibold text-vyuh-text-primary flex items-center space-x-2">
                  <span>Campaign Analysis & Clustered Threat Detection</span>
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-xs bg-cyan-950 text-cyan-300 border border-cyan-800">
                    Phase 7
                  </span>
                </h1>
                <p className="text-[11px] text-vyuh-text-secondary">
                  Explainable cross-incident pattern discovery & analyst validation
                </p>
              </div>
            </div>

            {/* Telemetry Chips */}
            <div className="flex items-center space-x-2 text-xs font-mono">
              <div className="px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex items-center space-x-1.5">
                <span className="text-vyuh-text-muted">Candidates:</span>
                <span className="text-cyan-400 font-bold">{stats?.active_candidates ?? 0}</span>
              </div>
              <div className="px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex items-center space-x-1.5">
                <span className="text-vyuh-text-muted">Confirmed:</span>
                <span className="text-emerald-400 font-bold">{stats?.confirmed_campaigns ?? 0}</span>
              </div>
              <div className="px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex items-center space-x-1.5">
                <span className="text-vyuh-text-muted">Graphed Incidents:</span>
                <span className="text-vyuh-text-primary font-bold">{stats?.total_graphed_incidents ?? 0}</span>
              </div>

              {/* Run Detection Engine Button */}
              <button
                onClick={handleTriggerDetection}
                disabled={isDetecting}
                className="px-3 py-1 bg-cyan-900/40 hover:bg-cyan-800/50 border border-cyan-700/60 text-cyan-300 rounded-xs flex items-center space-x-1.5 transition-colors disabled:opacity-50"
              >
                <Play className={`h-3 w-3 ${isDetecting ? "animate-spin" : ""}`} />
                <span>{isDetecting ? "Detecting..." : "Run Detection Engine"}</span>
              </button>
            </div>
          </header>

          {/* Notification Banner */}
          {notification && (
            <div className="bg-cyan-950/40 border-b border-cyan-800/60 px-4 py-1.5 text-xs text-cyan-300 font-mono flex items-center justify-between">
              <span>{notification}</span>
              <button onClick={() => setNotification(null)} className="text-cyan-400 hover:text-cyan-200">
                <X className="h-3 w-3" />
              </button>
            </div>
          )}

          {listError && (
            <div
              role="alert"
              className="mx-4 mt-3 p-2.5 rounded-sm bg-vyuh-severity-critical-bg border border-vyuh-severity-critical-border flex items-center justify-between text-xs text-vyuh-severity-critical"
            >
              <span>{listError}</span>
              <button
                type="button"
                onClick={() => loadCampaigns()}
                className="px-2 py-1 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-primary font-mono text-[11px]"
              >
                Retry
              </button>
            </div>
          )}
          {/* 2. Main Workstation Area: Split Queue & Dossier */}
          <div className="flex-1 flex overflow-hidden">
            {/* Left Column: Candidate Queue */}
            <div className="w-1/3 min-w-[340px] max-w-[440px] border-r border-vyuh-border-hairline flex flex-col bg-vyuh-surface/40">
              {/* Queue Filters */}
              <div className="p-3 border-b border-vyuh-border-hairline space-y-2 bg-vyuh-elevated/40">
                <div className="relative">
                  <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-vyuh-text-muted" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => {
                      setSearchQuery(e.target.value);
                      setCurrentPage(1);
                    }}
                    placeholder="Search candidate reference, title, or indicator..."
                    className="w-full pl-8 pr-3 py-1.5 text-xs bg-vyuh-surface border border-vyuh-border-hairline rounded-xs text-vyuh-text-primary placeholder:text-vyuh-text-muted focus:outline-hidden focus:border-vyuh-accent transition-colors font-mono"
                  />
                </div>

                {/* Status Filter Tabs */}
                <div className="flex items-center space-x-1 text-[11px] font-mono overflow-x-auto pb-0.5">
                  {[
                    { id: "all", label: "All" },
                    { id: "candidate", label: "Candidates" },
                    { id: "confirmed", label: "Confirmed" },
                    { id: "under_review", label: "Review" },
                    { id: "monitoring", label: "Monitored" },
                    { id: "rejected", label: "Rejected" },
                  ].map((tab) => (
                    <button
                      key={tab.id}
                      onClick={() => {
                        setStatusFilter(tab.id);
                        setCurrentPage(1);
                      }}
                      className={`px-2 py-0.5 rounded-xs transition-colors shrink-0 ${
                        statusFilter === tab.id
                          ? "bg-cyan-950 text-cyan-300 border border-cyan-800 font-semibold"
                          : "text-vyuh-text-muted hover:text-vyuh-text-secondary"
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Candidate Items List */}
              <div className="flex-1 overflow-y-auto divide-y divide-vyuh-border-hairline">
                {isLoadingList ? (
                  <div className="p-8 text-center text-xs text-vyuh-text-muted flex items-center justify-center space-x-2">
                    <RefreshCw className="h-4 w-4 animate-spin text-cyan-400" />
                    <span>Loading campaign queue...</span>
                  </div>
                ) : campaigns.length === 0 ? (
                  <div className="p-8 text-center text-xs text-vyuh-text-muted italic">
                    No campaign candidates found. Run the detection engine to evaluate active incidents.
                  </div>
                ) : (
                  campaigns.map((camp) => (
                    <div
                      key={camp.id}
                      onClick={() => setSelectedCampaignId(camp.id)}
                      className={`p-3 cursor-pointer transition-colors ${
                        selectedCampaignId === camp.id
                          ? "bg-cyan-950/30 border-l-2 border-l-cyan-400"
                          : "hover:bg-vyuh-elevated/40"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-mono text-[11px] font-bold text-vyuh-text-primary">
                          {camp.campaign_reference}
                        </span>
                        <span
                          className={`text-[9px] font-mono px-1.5 py-0.2 rounded-xs border uppercase ${getStatusBadge(
                            camp.status
                          )}`}
                        >
                          {camp.status.replace(/_/g, " ")}
                        </span>
                      </div>

                      <div className="text-xs font-semibold text-vyuh-text-primary truncate mb-1">
                        {camp.name}
                      </div>

                      <div className="flex items-center justify-between text-[11px] font-mono text-vyuh-text-secondary">
                        <span className="text-cyan-400">{camp.primary_signal_type}</span>
                        <span>{camp.incident_count} reports</span>
                      </div>
                    </div>
                  ))
                )}
              </div>

              {/* Pagination */}
              {totalCampaigns > 15 && (
                <div className="p-2 border-t border-vyuh-border-hairline bg-vyuh-elevated/40 flex items-center justify-between text-xs text-vyuh-text-secondary">
                  <span>Page {currentPage}</span>
                  <div className="space-x-1">
                    <button
                      disabled={currentPage <= 1}
                      onClick={() => setCurrentPage((p) => p - 1)}
                      className="px-2 py-0.5 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs disabled:opacity-50"
                    >
                      Prev
                    </button>
                    <button
                      disabled={currentPage * 15 >= totalCampaigns}
                      onClick={() => setCurrentPage((p) => p + 1)}
                      className="px-2 py-0.5 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs disabled:opacity-50"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </div>

            {/* Right Column: Candidate Dossier & Inspector */}
            <div className="flex-1 flex flex-col overflow-hidden bg-vyuh-canvas">
              {isLoadingDetail ? (
                <div className="flex-1 flex items-center justify-center text-xs text-vyuh-text-muted space-x-2">
                  <RefreshCw className="h-5 w-5 animate-spin text-cyan-400" />
                  <span>Loading candidate dossier...</span>
                </div>
              ) : !campaignDetail ? (
                <div className="flex-1 flex flex-col items-center justify-center text-center p-8 text-vyuh-text-muted">
                  <Workflow className="h-10 w-10 text-vyuh-text-muted/40 mb-3" />
                  <p className="text-sm font-semibold text-vyuh-text-secondary">No Campaign Selected</p>
                  <p className="text-xs max-w-sm mt-1">
                    Select a campaign candidate from the queue on the left to inspect its supporting indicators, member reports, and explainable findings.
                  </p>
                </div>
              ) : (
                <div className="flex-1 flex flex-col overflow-hidden">
                  {/* Dossier Header */}
                  <div className="p-4 border-b border-vyuh-border-hairline bg-vyuh-elevated/40 flex flex-wrap items-center justify-between gap-3 shrink-0">
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="font-mono text-xs font-bold text-cyan-400">
                          {campaignDetail.campaign_reference}
                        </span>
                        <span
                          className={`text-[10px] font-mono px-2 py-0.5 rounded-xs border uppercase font-semibold ${getStatusBadge(
                            campaignDetail.status
                          )}`}
                        >
                          {campaignDetail.status.replace(/_/g, " ")}
                        </span>
                        <span className="text-[10px] font-mono text-vyuh-text-muted">
                          Algorithm {campaignDetail.detection_algorithm_version}
                        </span>
                      </div>
                      <h2 className="text-base font-bold text-vyuh-text-primary mt-1">
                        {campaignDetail.name}
                      </h2>
                    </div>

                    {/* Analyst Review & Action Bar */}
                    <div className="flex items-center space-x-1.5 text-xs font-mono">
                      {campaignDetail.status !== "confirmed" && (
                        <button
                          onClick={() => setReviewModalTarget("confirmed")}
                          className="px-3 py-1.5 bg-emerald-950/60 hover:bg-emerald-900 border border-emerald-800 text-emerald-300 rounded-xs flex items-center space-x-1 transition-colors"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          <span>Confirm</span>
                        </button>
                      )}

                      {campaignDetail.status !== "rejected" && (
                        <button
                          onClick={() => setReviewModalTarget("rejected")}
                          className="px-3 py-1.5 bg-rose-950/60 hover:bg-rose-900 border border-rose-800 text-rose-300 rounded-xs flex items-center space-x-1 transition-colors"
                        >
                          <AlertTriangle className="h-3.5 w-3.5" />
                          <span>Reject</span>
                        </button>
                      )}

                      {campaignDetail.status !== "monitoring" && (
                        <button
                          onClick={() => setReviewModalTarget("monitoring")}
                          className="px-3 py-1.5 bg-amber-950/60 hover:bg-amber-900 border border-amber-800 text-amber-300 rounded-xs flex items-center space-x-1 transition-colors"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          <span>Monitor</span>
                        </button>
                      )}

                      <button
                        onClick={() => setShowSplitModal(true)}
                        className="px-2.5 py-1.5 bg-vyuh-surface hover:bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-secondary rounded-xs flex items-center space-x-1 transition-colors"
                        title="Split selected incidents into a new cluster"
                      >
                        <GitFork className="h-3.5 w-3.5" />
                        <span>Split</span>
                      </button>

                      <button
                        onClick={() => setShowMergeModal(true)}
                        className="px-2.5 py-1.5 bg-vyuh-surface hover:bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-secondary rounded-xs flex items-center space-x-1 transition-colors"
                        title="Merge this cluster into a surviving campaign"
                      >
                        <GitMerge className="h-3.5 w-3.5" />
                        <span>Merge</span>
                      </button>
                    </div>
                  </div>

                  {/* Navigation Tabs within Detail */}
                  <div className="flex border-b border-vyuh-border-hairline bg-vyuh-surface/60 px-4 text-xs font-mono">
                    {[
                      { id: "explanations", label: `Why Candidate Exists (${campaignDetail.explanations.length})` },
                      { id: "incidents", label: `Member Incidents (${campaignDetail.incident_memberships.length})` },
                      { id: "infrastructure", label: `Infrastructure (${campaignDetail.entity_memberships.length})` },
                      { id: "graph", label: "Cluster Graph" },
                      { id: "timeline", label: "Timeline" },
                      { id: "risk", label: "Risk Dossier" },
                    ].map((tab) => (
                      <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id as any)}
                        className={`px-3 py-2 border-b-2 transition-colors ${
                          activeTab === tab.id
                            ? "border-cyan-400 text-cyan-300 font-semibold"
                            : "border-transparent text-vyuh-text-muted hover:text-vyuh-text-secondary"
                        }`}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </div>

                  {/* Tab Body */}
                  <div className="flex-1 overflow-y-auto p-5">
                    {/* 1. Explanations Tab */}
                    {activeTab === "explanations" && (
                      <div className="space-y-4 max-w-3xl">
                        {campaignDetail.explanations.map((exp) => (
                          <div
                            key={exp.id}
                            className="p-4 bg-vyuh-elevated/40 border border-vyuh-border-hairline rounded-xs space-y-3"
                          >
                            <div className="flex items-center justify-between">
                              <span className="font-mono text-xs font-bold text-cyan-400 uppercase">
                                Rule: {exp.rule_identifier}
                              </span>
                              <div className="flex items-center space-x-2">
                                <span className="text-[10px] font-mono px-2 py-0.5 bg-cyan-950 text-cyan-300 border border-cyan-800 rounded-xs uppercase">
                                  Specificity: {exp.signal_specificity}
                                </span>
                                <span className="text-[10px] font-mono px-2 py-0.5 bg-emerald-950 text-emerald-300 border border-emerald-800 rounded-xs uppercase">
                                  Strength: {exp.signal_strength}
                                </span>
                              </div>
                            </div>

                            <p className="text-xs text-vyuh-text-primary leading-relaxed font-sans">
                              {exp.explanation_text}
                            </p>

                            {exp.limitations && (
                              <div className="p-2.5 bg-amber-950/20 border border-amber-800/40 rounded-xs text-[11px] text-amber-300 flex items-start space-x-2">
                                <Info className="h-4 w-4 shrink-0 mt-0.5 text-amber-400" />
                                <span>{exp.limitations}</span>
                              </div>
                            )}
                          </div>
                        ))}

                        {campaignDetail.analyst_rationale && (
                          <div className="p-4 bg-emerald-950/10 border border-emerald-800/30 rounded-xs space-y-1">
                            <h4 className="text-xs font-mono font-bold text-emerald-400">
                              Analyst Review Justification
                            </h4>
                            <p className="text-xs text-vyuh-text-secondary font-mono">
                              {campaignDetail.analyst_rationale}
                            </p>
                          </div>
                        )}
                      </div>
                    )}

                    {/* 2. Incidents Tab */}
                    {activeTab === "incidents" && (
                      <div className="space-y-3 max-w-4xl">
                        <div className="border border-vyuh-border-hairline rounded-xs overflow-hidden">
                          <table className="w-full text-left text-xs">
                            <thead className="bg-vyuh-elevated text-vyuh-text-secondary font-mono border-b border-vyuh-border-hairline">
                              <tr>
                                <th className="py-2 px-3">Report Reference</th>
                                <th className="py-2 px-3">Category</th>
                                <th className="py-2 px-3">Inclusion Reason</th>
                                <th className="py-2 px-3">Membership</th>
                                <th className="py-2 px-3 text-right">Actions</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-vyuh-border-hairline bg-vyuh-surface/40">
                              {campaignDetail.incident_memberships.map((m) => (
                                <tr key={m.id} className="hover:bg-vyuh-elevated/40">
                                  <td className="py-2.5 px-3 font-mono font-semibold text-cyan-400">
                                    <Link
                                      href={`/analyst/reports/${m.incident_id}`}
                                      className="hover:underline flex items-center space-x-1"
                                    >
                                      <span>{m.incident_reference || m.incident_id}</span>
                                      <ExternalLink className="h-3 w-3 text-vyuh-text-muted" />
                                    </Link>
                                  </td>
                                  <td className="py-2.5 px-3 font-mono text-[11px] uppercase text-vyuh-text-secondary">
                                    {m.category?.replace(/_/g, " ") || "General"}
                                  </td>
                                  <td className="py-2.5 px-3 text-vyuh-text-primary text-[11px]">
                                    {m.inclusion_reason}
                                  </td>
                                  <td className="py-2.5 px-3 font-mono text-[10px]">
                                    <span
                                      className={`px-1.5 py-0.5 rounded-xs uppercase ${
                                        m.membership_status === "active"
                                          ? "text-emerald-400 bg-emerald-950/40"
                                          : "text-rose-400 bg-rose-950/40"
                                      }`}
                                    >
                                      {m.membership_status}
                                    </span>
                                  </td>
                                  <td className="py-2.5 px-3 text-right">
                                    {m.membership_status === "active" && (
                                      <button
                                        onClick={async () => {
                                          const reason = window.prompt("Enter justification for removing incident:");
                                          if (reason) {
                                            await removeIncidentMembership(campaignDetail.id, m.incident_id, reason);
                                            await loadCampaignDetail(campaignDetail.id);
                                          }
                                        }}
                                        className="text-[10px] font-mono text-rose-400 hover:text-rose-300"
                                      >
                                        Remove
                                      </button>
                                    )}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}

                    {/* 3. Infrastructure Tab */}
                    {activeTab === "infrastructure" && (
                      <div className="space-y-3 max-w-4xl">
                        <div className="border border-vyuh-border-hairline rounded-xs overflow-hidden">
                          <table className="w-full text-left text-xs">
                            <thead className="bg-vyuh-elevated text-vyuh-text-secondary font-mono border-b border-vyuh-border-hairline">
                              <tr>
                                <th className="py-2 px-3">Type</th>
                                <th className="py-2 px-3">Observable Value</th>
                                <th className="py-2 px-3">Role</th>
                                <th className="py-2 px-3">Classification</th>
                                <th className="py-2 px-3 text-right">Investigate</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-vyuh-border-hairline bg-vyuh-surface/40">
                              {campaignDetail.entity_memberships.map((e) => (
                                <tr key={e.id} className="hover:bg-vyuh-elevated/40">
                                  <td className="py-2.5 px-3 font-mono text-cyan-400 uppercase text-[11px]">
                                    {e.entity_type}
                                  </td>
                                  <td className="py-2.5 px-3 font-mono text-vyuh-text-primary break-all">
                                    {e.safe_display_value || e.canonical_value}
                                  </td>
                                  <td className="py-2.5 px-3 font-mono text-[11px] text-vyuh-text-secondary">
                                    {e.entity_role.replace(/_/g, " ")}
                                  </td>
                                  <td className="py-2.5 px-3">
                                    {e.is_primary_pivot && (
                                      <span className="text-[10px] font-mono px-1.5 py-0.5 bg-amber-950 text-amber-300 border border-amber-800 rounded-xs">
                                        Primary Pivot
                                      </span>
                                    )}
                                  </td>
                                  <td className="py-2.5 px-3 text-right font-mono text-xs">
                                    <Link
                                      href={`/analyst/threatgraph?center_id=${e.entity_id}`}
                                      className="text-cyan-400 hover:text-cyan-300 inline-flex items-center space-x-1"
                                    >
                                      <span>Graph</span>
                                      <ChevronRight className="h-3 w-3" />
                                    </Link>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}

                    {/* 4. Cluster Graph Tab */}
                    {activeTab === "graph" && (
                      <div className="space-y-3">
                        {graphData ? (
                          <CampaignMiniGraph graphData={graphData} />
                        ) : (
                          <div className="p-8 text-center text-xs text-vyuh-text-muted">
                            Loading cluster graph...
                          </div>
                        )}
                      </div>
                    )}

                    {/* 5. Timeline Tab */}
                    {activeTab === "timeline" && (
                      <div className="space-y-3 max-w-2xl font-mono text-xs">
                        <div className="border-l-2 border-cyan-800/60 ml-2 pl-4 space-y-4">
                          <div className="relative">
                            <span className="absolute -left-[21px] top-1.5 w-2.5 h-2.5 rounded-full bg-cyan-500" />
                            <div className="font-bold text-vyuh-text-primary">First Incident Reported</div>
                            <div className="text-[11px] text-vyuh-text-muted">
                              {new Date(campaignDetail.first_observed_at).toLocaleString()}
                            </div>
                          </div>
                          <div className="relative">
                            <span className="absolute -left-[21px] top-1.5 w-2.5 h-2.5 rounded-full bg-cyan-500" />
                            <div className="font-bold text-vyuh-text-primary">Candidate Cluster Generated</div>
                            <div className="text-[11px] text-vyuh-text-muted">
                              {new Date(campaignDetail.created_at).toLocaleString()}
                            </div>
                          </div>
                          <div className="relative">
                            <span className="absolute -left-[21px] top-1.5 w-2.5 h-2.5 rounded-full bg-cyan-500" />
                            <div className="font-bold text-vyuh-text-primary">Latest Observation Recorded</div>
                            <div className="text-[11px] text-vyuh-text-muted">
                              {new Date(campaignDetail.last_observed_at).toLocaleString()}
                            </div>
                          </div>
                          {campaignDetail.reviewed_at && (
                            <div className="relative">
                              <span className="absolute -left-[21px] top-1.5 w-2.5 h-2.5 rounded-full bg-emerald-500" />
                              <div className="font-bold text-emerald-400">Analyst Review Completed</div>
                              <div className="text-[11px] text-vyuh-text-muted">
                                {new Date(campaignDetail.reviewed_at).toLocaleString()}
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    {/* 6. Phase 8 Campaign Risk Dossier Tab */}
                    {activeTab === "risk" && (
                      <RiskDossierPanel subjectType="campaign" subjectId={campaignDetail.id} />
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Modals */}
          {reviewModalTarget && campaignDetail && (
            <CampaignReviewModal
              campaign={campaignDetail}
              targetStatus={reviewModalTarget}
              onClose={() => setReviewModalTarget(null)}
              onConfirm={handleReviewConfirm}
            />
          )}

          {showSplitModal && campaignDetail && (
            <CampaignSplitModal
              campaign={campaignDetail}
              onClose={() => setShowSplitModal(false)}
              onSplitSuccess={async () => {
                await loadStats();
                await loadCampaigns();
                await loadCampaignDetail(campaignDetail.id);
              }}
              onSplit={splitCampaign}
            />
          )}

          {showMergeModal && campaignDetail && (
            <CampaignMergeModal
              sourceCampaign={campaignDetail}
              availableCampaigns={campaigns}
              onClose={() => setShowMergeModal(false)}
              onMergeSuccess={async () => {
                await loadStats();
                await loadCampaigns();
                setSelectedCampaignId(null);
              }}
              onMerge={mergeCampaigns}
            />
          )}
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

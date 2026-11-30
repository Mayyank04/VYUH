"use client";

import React, { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { fetchAnalystQueue, fetchIncidentCategories } from "@/lib/incidentApi";
import {
  CategoryInfo,
  IncidentPriority,
  IncidentReportListItem,
  IncidentStatus,
} from "@/types/incident";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  Clock,
  Filter,
  RefreshCw,
  Search,
  Shield,
  ShieldAlert,
  Tag,
  UserCheck,
  UserX,
} from "lucide-react";

export default function AnalystTriageQueuePage() {
  const [reports, setReports] = useState<IncidentReportListItem[]>([]);
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(15);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Filters
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [priorityFilter, setPriorityFilter] = useState<string>("");
  const [categoryFilter, setCategoryFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [activeSearch, setActiveSearch] = useState<string>("");

  const loadCategories = useCallback(async () => {
    try {
      const data = await fetchIncidentCategories();
      setCategories(data);
    } catch {
      // Fallback silently if taxonomy fetch fails
    }
  }, []);

  const loadQueue = useCallback(async (isRefresh = false) => {
    if (isRefresh) {
      setIsRefreshing(true);
    } else {
      setIsLoading(true);
    }
    setErrorMessage(null);

    try {
      const response = await fetchAnalystQueue(
        currentPage,
        pageSize,
        statusFilter || undefined,
        priorityFilter || undefined,
        categoryFilter || undefined,
        activeSearch || undefined
      );
      setReports(response.items);
      setTotalCount(response.total);
    } catch (err: unknown) {
      setErrorMessage(
        err instanceof Error ? err.message : "Failed to load analyst triage queue"
      );
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, [currentPage, pageSize, statusFilter, priorityFilter, categoryFilter, activeSearch]);

  useEffect(() => {
    loadCategories();
  }, [loadCategories]);

  useEffect(() => {
    loadQueue();
  }, [loadQueue]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setCurrentPage(1);
    setActiveSearch(searchQuery.trim());
  };

  const handleClearFilters = () => {
    setStatusFilter("");
    setPriorityFilter("");
    setCategoryFilter("");
    setSearchQuery("");
    setActiveSearch("");
    setCurrentPage(1);
  };

  const totalPages = Math.ceil(totalCount / pageSize) || 1;

  const getStatusBadge = (status: IncidentStatus) => {
    switch (status) {
      case "submitted":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-mono font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <Clock className="w-3 h-3" />
            SUBMITTED
          </span>
        );
      case "triage":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-mono font-medium bg-purple-500/10 text-purple-400 border border-purple-500/20">
            <Filter className="w-3 h-3" />
            TRIAGE
          </span>
        );
      case "under_review":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-mono font-medium bg-blue-500/10 text-blue-400 border border-blue-500/20">
            <Shield className="w-3 h-3" />
            UNDER_REVIEW
          </span>
        );
      case "needs_information":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-mono font-medium bg-orange-500/10 text-orange-400 border border-orange-500/20">
            <AlertCircle className="w-3 h-3" />
            NEEDS_INFO
          </span>
        );
      case "escalated":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-mono font-medium bg-rose-500/10 text-rose-400 border border-rose-500/20">
            <AlertTriangle className="w-3 h-3" />
            ESCALATED
          </span>
        );
      case "resolved":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-mono font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <Shield className="w-3 h-3" />
            RESOLVED
          </span>
        );
      case "closed":
        return (
          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-mono font-medium bg-slate-500/10 text-slate-400 border border-slate-500/20">
            CLOSED
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-mono bg-slate-500/10 text-slate-400 border border-slate-500/20">
            {status}
          </span>
        );
    }
  };

  const getPriorityBadge = (priority: IncidentPriority) => {
    switch (priority) {
      case "urgent":
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-mono font-bold bg-rose-500/20 text-rose-300 border border-rose-500/40 animate-pulse">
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
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-mono font-normal bg-blue-500/10 text-blue-300 border border-blue-500/20">
            NORMAL
          </span>
        );
      case "low":
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-mono font-normal bg-slate-500/10 text-slate-400 border border-slate-500/20">
            LOW
          </span>
        );
    }
  };

  const formatCategory = (cat: string) => {
    const found = categories.find((c) => c.id === cat);
    if (found) return found.title;
    return cat
      .replace(/_/g, " ")
      .toLowerCase()
      .replace(/\b\w/g, (c) => c.toUpperCase());
  };

  return (
    <ProtectedRoute requiredRole="analyst">
      <ApplicationShell>
        <div className="space-y-6 max-w-7xl mx-auto pb-12">
          {/* Header */}
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-vyuh-border pb-5">
            <div>
              <div className="flex items-center gap-2">
                <ShieldAlert className="w-6 h-6 text-vyuh-accent" />
                <h1 className="text-xl md:text-2xl font-bold tracking-tight text-vyuh-text-primary">
                  Analyst Triage Queue
                </h1>
              </div>
              <p className="text-sm text-vyuh-text-secondary mt-1">
                Active incident intake, risk evaluation, indicator analysis, and lifecycle governance.
              </p>
            </div>

            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => loadQueue(true)}
                disabled={isLoading || isRefreshing}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-vyuh-surface-elevated hover:bg-vyuh-border text-vyuh-text-primary border border-vyuh-border transition-colors disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? "animate-spin" : ""}`} />
                Refresh Queue
              </button>
            </div>
          </div>

          {/* Filter Bar */}
          <div className="bg-vyuh-surface border border-vyuh-border rounded-lg p-4 space-y-3">
            <form onSubmit={handleSearchSubmit} className="grid grid-cols-1 md:grid-cols-12 gap-3">
              {/* Search */}
              <div className="md:col-span-4 relative">
                <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-vyuh-text-secondary" />
                <input
                  type="text"
                  placeholder="Search reference, title, target, brand..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-vyuh-canvas border border-vyuh-border rounded-md pl-9 pr-3 py-1.5 text-xs text-vyuh-text-primary placeholder:text-vyuh-text-secondary focus:outline-none focus:border-vyuh-accent"
                />
              </div>

              {/* Status Filter */}
              <div className="md:col-span-2">
                <select
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="w-full bg-vyuh-canvas border border-vyuh-border rounded-md px-2.5 py-1.5 text-xs text-vyuh-text-primary focus:outline-none focus:border-vyuh-accent"
                >
                  <option value="">All Statuses</option>
                  <option value="submitted">Submitted</option>
                  <option value="triage">Triage</option>
                  <option value="under_review">Under Review</option>
                  <option value="needs_information">Needs Info</option>
                  <option value="escalated">Escalated</option>
                  <option value="resolved">Resolved</option>
                  <option value="closed">Closed</option>
                </select>
              </div>

              {/* Priority Filter */}
              <div className="md:col-span-2">
                <select
                  value={priorityFilter}
                  onChange={(e) => {
                    setPriorityFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="w-full bg-vyuh-canvas border border-vyuh-border rounded-md px-2.5 py-1.5 text-xs text-vyuh-text-primary focus:outline-none focus:border-vyuh-accent"
                >
                  <option value="">All Priorities</option>
                  <option value="urgent">Urgent</option>
                  <option value="high">High</option>
                  <option value="normal">Normal</option>
                  <option value="low">Low</option>
                </select>
              </div>

              {/* Category Filter */}
              <div className="md:col-span-3">
                <select
                  value={categoryFilter}
                  onChange={(e) => {
                    setCategoryFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="w-full bg-vyuh-canvas border border-vyuh-border rounded-md px-2.5 py-1.5 text-xs text-vyuh-text-primary focus:outline-none focus:border-vyuh-accent truncate"
                >
                  <option value="">All Fraud Categories</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.title}
                    </option>
                  ))}
                </select>
              </div>

              {/* Actions */}
              <div className="md:col-span-1 flex items-center gap-2">
                <button
                  type="submit"
                  className="w-full px-3 py-1.5 bg-vyuh-accent text-vyuh-canvas hover:brightness-110 font-medium rounded-md text-xs transition-all flex items-center justify-center"
                >
                  Filter
                </button>
              </div>
            </form>

            {/* Active filter chips & reset */}
            {(statusFilter || priorityFilter || categoryFilter || activeSearch) && (
              <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-vyuh-border/60 text-xs">
                <span className="text-vyuh-text-secondary text-[11px] font-mono">ACTIVE FILTERS:</span>
                {statusFilter && (
                  <span className="px-2 py-0.5 rounded bg-vyuh-surface-elevated border border-vyuh-border text-vyuh-text-primary font-mono text-[11px]">
                    Status: {statusFilter.toUpperCase()}
                  </span>
                )}
                {priorityFilter && (
                  <span className="px-2 py-0.5 rounded bg-vyuh-surface-elevated border border-vyuh-border text-vyuh-text-primary font-mono text-[11px]">
                    Priority: {priorityFilter.toUpperCase()}
                  </span>
                )}
                {categoryFilter && (
                  <span className="px-2 py-0.5 rounded bg-vyuh-surface-elevated border border-vyuh-border text-vyuh-text-primary font-mono text-[11px]">
                    Category: {formatCategory(categoryFilter)}
                  </span>
                )}
                {activeSearch && (
                  <span className="px-2 py-0.5 rounded bg-vyuh-surface-elevated border border-vyuh-border text-vyuh-text-primary font-mono text-[11px]">
                    Query: &quot;{activeSearch}&quot;
                  </span>
                )}
                <button
                  type="button"
                  onClick={handleClearFilters}
                  className="text-vyuh-accent hover:underline text-[11px] ml-auto font-medium"
                >
                  Clear all filters
                </button>
              </div>
            )}
          </div>

          {/* Error Message */}
          {errorMessage && (
            <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-lg flex items-center gap-2.5 text-xs text-rose-300">
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          {/* Operational Queue Table */}
          <div className="bg-vyuh-surface border border-vyuh-border rounded-lg overflow-hidden shadow-sm">
            <div className="px-4 py-3 border-b border-vyuh-border flex items-center justify-between bg-vyuh-canvas/50">
              <div className="flex items-center gap-2">
                <Tag className="w-4 h-4 text-vyuh-accent" />
                <span className="text-xs font-mono tracking-wider text-vyuh-text-secondary uppercase">
                  Triage Queue ({totalCount} reports total)
                </span>
              </div>
              <div className="text-xs font-mono text-vyuh-text-secondary">
                Page {currentPage} of {totalPages}
              </div>
            </div>

            {isLoading ? (
              <div className="p-12 text-center space-y-3">
                <RefreshCw className="w-6 h-6 text-vyuh-accent animate-spin mx-auto" />
                <p className="text-xs font-mono text-vyuh-text-secondary">
                  QUERYING INCIDENT INTELLIGENCE REPOSITORY...
                </p>
              </div>
            ) : reports.length === 0 ? (
              <div className="p-12 text-center space-y-2">
                <Shield className="w-8 h-8 text-vyuh-text-secondary/50 mx-auto" />
                <p className="text-sm font-medium text-vyuh-text-primary">No reports match triage filters</p>
                <p className="text-xs text-vyuh-text-secondary max-w-md mx-auto">
                  Adjust status or category filters above, or clear search queries to view all incoming citizen reports.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-vyuh-border bg-vyuh-canvas/30 text-[11px] font-mono uppercase tracking-wider text-vyuh-text-secondary">
                      <th className="py-2.5 px-4 font-medium">Reference ID</th>
                      <th className="py-2.5 px-3 font-medium">Status</th>
                      <th className="py-2.5 px-3 font-medium">Priority</th>
                      <th className="py-2.5 px-4 font-medium">Category / Synopsis</th>
                      <th className="py-2.5 px-3 font-medium text-center">Threat</th>
                      <th className="py-2.5 px-3 font-medium text-center">Indicators</th>
                      <th className="py-2.5 px-3 font-medium">Assigned</th>
                      <th className="py-2.5 px-4 font-medium">Submitted</th>
                      <th className="py-2.5 px-4 font-medium text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-vyuh-border text-xs">
                    {reports.map((report) => (
                      <tr
                        key={report.id}
                        className="hover:bg-vyuh-canvas/40 transition-colors group"
                      >
                        {/* Reference ID */}
                        <td className="py-3 px-4 font-mono font-medium text-vyuh-text-primary whitespace-nowrap">
                          <Link
                            href={`/analyst/reports/${report.id}`}
                            className="text-vyuh-accent hover:underline flex items-center gap-1.5"
                          >
                            {report.report_reference}
                          </Link>
                        </td>

                        {/* Status */}
                        <td className="py-3 px-3 whitespace-nowrap">
                          {getStatusBadge(report.status)}
                        </td>

                        {/* Priority */}
                        <td className="py-3 px-3 whitespace-nowrap">
                          {getPriorityBadge(report.priority)}
                        </td>

                        {/* Category & Title */}
                        <td className="py-3 px-4 max-w-xs">
                          <div className="font-medium text-vyuh-text-primary truncate">
                            {report.title}
                          </div>
                          <div className="text-[11px] text-vyuh-text-secondary font-mono truncate">
                            {formatCategory(report.category)}
                          </div>
                        </td>

                        {/* Ongoing Threat Flag */}
                        <td className="py-3 px-3 text-center whitespace-nowrap">
                          {report.ongoing ? (
                            <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-mono font-bold bg-rose-500/20 text-rose-300 border border-rose-500/40">
                              ACTIVE
                            </span>
                          ) : (
                            <span className="text-[11px] font-mono text-vyuh-text-secondary/60">
                              past
                            </span>
                          )}
                        </td>

                        {/* Indicator Count */}
                        <td className="py-3 px-3 text-center whitespace-nowrap">
                          <span
                            className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-mono ${
                              report.indicators_count > 0
                                ? "bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 font-semibold"
                                : "text-vyuh-text-secondary/60"
                            }`}
                          >
                            {report.indicators_count}
                          </span>
                        </td>

                        {/* Assigned Analyst */}
                        <td className="py-3 px-3 whitespace-nowrap text-vyuh-text-secondary">
                          {report.assigned_analyst_name ? (
                            <span className="inline-flex items-center gap-1 text-emerald-400 text-[11px] font-mono">
                              <UserCheck className="w-3 h-3" />
                              {report.assigned_analyst_name}
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-slate-500 text-[11px] font-mono">
                              <UserX className="w-3 h-3" />
                              Unassigned
                            </span>
                          )}
                        </td>

                        {/* Submitted Date */}
                        <td className="py-3 px-4 whitespace-nowrap text-[11px] font-mono text-vyuh-text-secondary">
                          {new Date(report.submitted_at).toLocaleDateString(undefined, {
                            month: "short",
                            day: "numeric",
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </td>

                        {/* Action Link */}
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <Link
                            href={`/analyst/reports/${report.id}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-xs font-medium bg-vyuh-surface-elevated hover:bg-vyuh-accent hover:text-vyuh-canvas text-vyuh-text-primary border border-vyuh-border transition-all"
                          >
                            <span>Triage</span>
                            <ArrowRight className="w-3 h-3" />
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Pagination Controls */}
            {totalPages > 1 && (
              <div className="px-4 py-3 border-t border-vyuh-border flex items-center justify-between bg-vyuh-canvas/30 text-xs">
                <span className="text-vyuh-text-secondary font-mono">
                  Showing {(currentPage - 1) * pageSize + 1} to{" "}
                  {Math.min(currentPage * pageSize, totalCount)} of {totalCount} records
                </span>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    disabled={currentPage <= 1 || isLoading}
                    className="px-2.5 py-1 rounded bg-vyuh-surface-elevated border border-vyuh-border text-vyuh-text-primary hover:bg-vyuh-border transition-colors disabled:opacity-40 font-mono text-xs"
                  >
                    Previous
                  </button>
                  <span className="font-mono text-vyuh-text-secondary px-2">
                    {currentPage} / {totalPages}
                  </span>
                  <button
                    type="button"
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    disabled={currentPage >= totalPages || isLoading}
                    className="px-2.5 py-1 rounded bg-vyuh-surface-elevated border border-vyuh-border text-vyuh-text-primary hover:bg-vyuh-border transition-colors disabled:opacity-40 font-mono text-xs"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

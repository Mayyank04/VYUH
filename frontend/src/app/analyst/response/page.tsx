"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  ClipboardCheck,
  Clock,
  FileCheck2,
  HeartHandshake,
  Plus,
  Radio,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { fetchAnalystQueue } from "@/lib/incidentApi";
import {
  completeResponseTask,
  createResponseCase,
  createResponseTask,
  decideCaseApproval,
  fetchResponseCaseDetail,
  fetchResponseCases,
  fetchResponseOverview,
  fetchResponsePlaybooks,
  prepareVictimGuidance,
  recordManualAction,
  requestCaseApproval,
  togglePlaybookStep,
  transitionResponseCase,
  updateGuidanceHandoff,
  verifyManualAction,
} from "@/lib/responseApi";
import type {
  PlaybookItem,
  ResponseCaseDetail,
  ResponseCaseStatus,
  ResponseCaseSummary,
  ResponseDashboardOverview,
  ResponsePriority,
} from "@/types/response";

const NEXT_STATUS_MAP: Record<string, ResponseCaseStatus[]> = {
  open: ["assessing"],
  assessing: ["planning"],
  planning: ["awaiting_approval", "in_progress"],
  awaiting_approval: ["in_progress", "planning"],
  in_progress: ["monitoring", "contained"],
  monitoring: ["contained"],
  contained: ["resolved"],
  resolved: ["closed"],
  closed: ["reopened"],
  reopened: ["assessing", "planning", "in_progress"],
};

export default function AnalystResponseDeskPage() {
  const [overview, setOverview] = useState<ResponseDashboardOverview | null>(null);
  const [cases, setCases] = useState<ResponseCaseSummary[]>([]);
  const [playbooks, setPlaybooks] = useState<PlaybookItem[]>([]);
  const [selectedCase, setSelectedCase] = useState<ResponseCaseDetail | null>(null);
  const [activeTab, setActiveTab] = useState<
    "overview" | "playbook" | "tasks" | "approvals" | "actions" | "guidance" | "timeline"
  >("overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");

  // Create Case Modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [availableIncidents, setAvailableIncidents] = useState<
    Array<{ id: string; report_reference: string; title: string }>
  >([]);
  const [newTitle, setNewTitle] = useState("");
  const [newSummary, setNewSummary] = useState("");
  const [newPriority, setNewPriority] = useState<ResponsePriority>("high");
  const [newPriorityRationale, setNewPriorityRationale] = useState("");
  const [newIncidentId, setNewIncidentId] = useState("");
  const [newPlaybookId, setNewPlaybookId] = useState("");

  // Inline Action Forms
  const [transitionRationale, setTransitionRationale] = useState("");
  const [outcomeSummary, setOutcomeSummary] = useState("");
  const [newTaskTitle, setNewTaskTitle] = useState("");
  const [approvalSummary, setApprovalSummary] = useState("");
  const [approvalRationale, setApprovalRationale] = useState("");
  const [manualActionType, setManualActionType] = useState("domain_reported_to_registrar");
  const [manualSystem, setManualSystem] = useState("");
  const [manualDesc, setManualDesc] = useState("");
  const [guidanceCategory, setGuidanceCategory] = useState("phishing");

  const loadDesk = useCallback(async () => {
    setLoading(true);
    try {
      const [ov, cs, pbs] = await Promise.all([
        fetchResponseOverview(),
        fetchResponseCases({
          status: statusFilter || undefined,
          priority: priorityFilter || undefined,
        }),
        fetchResponsePlaybooks(),
      ]);
      setOverview(ov);
      setCases(cs.items);
      setPlaybooks(pbs);
      if (cs.items.length > 0 && !selectedCase) {
        const det = await fetchResponseCaseDetail(cs.items[0].id);
        setSelectedCase(det);
      }
    } finally {
      setLoading(false);
    }
  }, [statusFilter, priorityFilter, selectedCase]);

  useEffect(() => {
    loadDesk();
  }, [loadDesk]);

  const selectCase = async (caseId: string) => {
    setError(null);
    const det = await fetchResponseCaseDetail(caseId);
    setSelectedCase(det);
  };

  const openCreateModal = async () => {
    setShowCreateModal(true);
    try {
      const rep = await fetchAnalystQueue(1, 25);
      setAvailableIncidents(
        rep.items.map((r) => ({ id: r.id, report_reference: r.report_reference, title: r.title }))
      );
      if (rep.items.length > 0 && !newIncidentId) {
        setNewIncidentId(rep.items[0].id);
      }
    } catch {
      // ignore
    }
  };

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await createResponseCase({
        title: newTitle,
        summary: newSummary,
        priority: newPriority,
        priority_rationale: newPriorityRationale,
        incident_ids: [newIncidentId],
        playbook_id: newPlaybookId || undefined,
      });
      setSelectedCase(created);
      setShowCreateModal(false);
      setNewTitle("");
      setNewSummary("");
      setNewPriorityRationale("");
      await loadDesk();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create response case.");
    }
  };

  const handleTransition = async (target: ResponseCaseStatus) => {
    if (!selectedCase) return;
    setError(null);
    try {
      const updated = await transitionResponseCase(
        selectedCase.id,
        target,
        transitionRationale,
        outcomeSummary || undefined
      );
      setSelectedCase(updated);
      setTransitionRationale("");
      await loadDesk();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Transition failed.");
    }
  };

  return (
    <ProtectedRoute requiredRole="analyst">
      <ApplicationShell>
        <div className="space-y-6">
          {/* Header */}
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-vyuh-border-hairline pb-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 uppercase tracking-wider">
                <Radio className="w-4 h-4" />
                <span>Phase 10 · Human-in-the-Loop Response Desk</span>
              </div>
              <h1 className="text-xl font-semibold text-vyuh-text-primary mt-1">
                Response Desk & Remediation Coordination
              </h1>
              <p className="text-xs text-vyuh-text-secondary mt-0.5">
                Coordinated playbooks, human approvals, manual external action verification, and victim protection guidance. Zero automated remediation.
              </p>
            </div>

            <button
              type="button"
              onClick={openCreateModal}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white rounded-xs"
            >
              <Plus className="w-3.5 h-3.5" />
              New Response Case
            </button>
          </div>

          {error && (
            <div className="p-3 bg-red-950/60 border border-red-900 text-xs text-red-400 rounded-xs">
              {error}
            </div>
          )}

          {/* Authentic Operational Telemetry */}
          {overview && (
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">Open Cases</div>
                <div className="text-lg font-mono font-bold text-vyuh-text-primary mt-1">
                  {overview.open_cases}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Critical Priority
                </div>
                <div className="text-lg font-mono font-bold text-red-400 mt-1">
                  {overview.critical_priority_cases}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Awaiting Approval
                </div>
                <div className="text-lg font-mono font-bold text-amber-400 mt-1">
                  {overview.awaiting_approval_count}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Blocked / Overdue Tasks
                </div>
                <div className="text-lg font-mono font-bold text-orange-400 mt-1">
                  {overview.blocked_tasks} / {overview.overdue_tasks}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Pending Action Verification
                </div>
                <div className="text-lg font-mono font-bold text-cyan-400 mt-1">
                  {overview.pending_verification_actions}
                </div>
              </div>
            </div>
          )}

          {/* Create Case Modal */}
          {showCreateModal && (
            <form
              onSubmit={handleCreateCase}
              className="bg-vyuh-elevated border border-vyuh-border-strong p-4 rounded-xs space-y-3"
            >
              <div className="text-xs font-semibold text-vyuh-text-primary uppercase">
                Open Coordinated Response Case
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <input
                  type="text"
                  required
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="Case title (e.g. Phishing Campaign Response)"
                  className="bg-vyuh-surface border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-3 py-1.5 rounded-xs"
                />
                <select
                  value={newPriority}
                  onChange={(e) => setNewPriority(e.target.value as ResponsePriority)}
                  className="bg-vyuh-surface border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-3 py-1.5 rounded-xs"
                >
                  <option value="critical">Critical Priority</option>
                  <option value="high">High Priority</option>
                  <option value="moderate">Moderate Priority</option>
                  <option value="low">Low Priority</option>
                </select>
                <select
                  required
                  value={newIncidentId}
                  onChange={(e) => setNewIncidentId(e.target.value)}
                  className="bg-vyuh-surface border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-3 py-1.5 rounded-xs"
                >
                  <option value="">Select Primary Incident...</option>
                  {availableIncidents.map((inc) => (
                    <option key={inc.id} value={inc.id}>
                      {inc.report_reference} — {inc.title}
                    </option>
                  ))}
                </select>
                <select
                  value={newPlaybookId}
                  onChange={(e) => setNewPlaybookId(e.target.value)}
                  className="bg-vyuh-surface border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-3 py-1.5 rounded-xs"
                >
                  <option value="">Optional Playbook...</option>
                  {playbooks
                    .filter((p) => p.status === "published")
                    .map((pb) => (
                      <option key={pb.id} value={pb.id}>
                        {pb.title} (v{pb.version})
                      </option>
                    ))}
                </select>
              </div>
              <textarea
                required
                value={newSummary}
                onChange={(e) => setNewSummary(e.target.value)}
                placeholder="Operational summary and response objectives..."
                className="w-full bg-vyuh-surface border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-3 py-1.5 rounded-xs"
                rows={2}
              />
              <input
                type="text"
                required
                value={newPriorityRationale}
                onChange={(e) => setNewPriorityRationale(e.target.value)}
                placeholder="Priority rationale (why this operational priority was assigned)..."
                className="w-full bg-vyuh-surface border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-3 py-1.5 rounded-xs"
              />
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3 py-1 text-xs text-vyuh-text-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-3 py-1 text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white rounded-xs"
                >
                  Create Case
                </button>
              </div>
            </form>
          )}

          {/* Split Workspace */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Case Queue */}
            <div className="lg:col-span-4 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs">
              <div className="p-3 bg-vyuh-elevated border-b border-vyuh-border-hairline space-y-2">
                <div className="text-xs font-semibold text-vyuh-text-primary">
                  Response Cases ({cases.length})
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <select
                    aria-label="Filter by case status"
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="bg-vyuh-surface border border-vyuh-border-hairline text-[11px] text-vyuh-text-primary px-2 py-1 rounded-xs"
                  >
                    <option value="">All Statuses</option>
                    <option value="open">Open</option>
                    <option value="assessing">Assessing</option>
                    <option value="planning">Planning</option>
                    <option value="in_progress">In Progress</option>
                    <option value="contained">Contained</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                  </select>
                  <select
                    aria-label="Filter by case priority"
                    value={priorityFilter}
                    onChange={(e) => setPriorityFilter(e.target.value)}
                    className="bg-vyuh-surface border border-vyuh-border-hairline text-[11px] text-vyuh-text-primary px-2 py-1 rounded-xs"
                  >
                    <option value="">All Priorities</option>
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="moderate">Moderate</option>
                    <option value="low">Low</option>
                  </select>
                </div>
              </div>

              <div className="divide-y divide-vyuh-border-subtle max-h-[640px] overflow-y-auto">
                {loading ? (
                  <div className="p-6 text-center text-xs font-mono text-vyuh-text-muted">
                    Loading response cases...
                  </div>
                ) : cases.length === 0 ? (
                  <div className="p-6 text-center text-xs text-vyuh-text-secondary">
                    No response cases recorded yet.
                  </div>
                ) : (
                  cases.map((c) => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => selectCase(c.id)}
                      className={`w-full text-left p-3 transition-colors ${
                        selectedCase?.id === c.id
                          ? "bg-vyuh-surface-active border-l-2 border-l-cyan-400"
                          : "hover:bg-vyuh-surface-hover"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[11px] font-mono text-cyan-400">
                          {c.case_reference}
                        </span>
                        <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-primary rounded-xs">
                          {c.status}
                        </span>
                      </div>
                      <div className="text-xs font-medium text-vyuh-text-primary truncate mt-1">
                        {c.title}
                      </div>
                      <div className="text-[10px] font-mono text-vyuh-text-muted mt-1">
                        Priority: {c.priority.toUpperCase()} · Incidents: {c.incident_count} · Tasks:{" "}
                        {c.task_count}
                      </div>
                    </button>
                  ))
                )}
              </div>
            </div>

            {/* Case Dossier */}
            <div className="lg:col-span-8 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs overflow-hidden">
              {!selectedCase ? (
                <div className="p-8 text-center text-xs text-vyuh-text-muted">
                  Select a response case or create a new one to coordinate tasks, approvals, and victim guidance.
                </div>
              ) : (
                <div>
                  {/* Case Banner */}
                  <div className="p-4 bg-vyuh-elevated border-b border-vyuh-border-hairline flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2 text-xs font-mono text-cyan-400">
                        <span>{selectedCase.case_reference}</span>
                        <span>·</span>
                        <span className="uppercase">{selectedCase.priority} PRIORITY</span>
                      </div>
                      <h2 className="text-base font-semibold text-vyuh-text-primary mt-0.5">
                        {selectedCase.title}
                      </h2>
                    </div>
                    <span className="text-xs font-mono uppercase px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-strong text-vyuh-text-primary rounded-xs">
                      STATUS: {selectedCase.status}
                    </span>
                  </div>

                  {/* Tabs */}
                  <div className="flex flex-wrap border-b border-vyuh-border-hairline bg-vyuh-elevated/60 text-xs">
                    {[
                      { id: "overview", label: "Overview" },
                      { id: "playbook", label: "Playbook" },
                      { id: "tasks", label: `Tasks (${selectedCase.tasks.length})` },
                      { id: "approvals", label: `Approvals (${selectedCase.approvals.length})` },
                      { id: "actions", label: `Manual Actions (${selectedCase.actions.length})` },
                      { id: "guidance", label: `Victim Guidance (${selectedCase.guidance_records.length})` },
                      { id: "timeline", label: `Timeline (${selectedCase.timeline_events.length})` },
                    ].map((t) => (
                      <button
                        key={t.id}
                        type="button"
                        onClick={() => setActiveTab(t.id as typeof activeTab)}
                        className={`px-3.5 py-2 font-medium border-b-2 ${
                          activeTab === t.id
                            ? "border-cyan-400 text-cyan-400 bg-vyuh-surface/50"
                            : "border-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary"
                        }`}
                      >
                        {t.label}
                      </button>
                    ))}
                  </div>

                  {/* Tab Content */}
                  <div className="p-4 space-y-4 text-xs">
                    {activeTab === "overview" && (
                      <div className="space-y-4">
                        <div>
                          <div className="text-[11px] font-mono uppercase text-vyuh-text-muted">
                            Case Summary & Priority Rationale
                          </div>
                          <p className="text-vyuh-text-primary mt-1">{selectedCase.summary}</p>
                          <p className="text-[11px] text-vyuh-text-secondary mt-1">
                            Rationale: {selectedCase.priority_rationale}
                          </p>
                        </div>

                        <div>
                          <div className="text-[11px] font-mono uppercase text-vyuh-text-muted mb-1">
                            Linked Incidents ({selectedCase.linked_incidents.length})
                          </div>
                          <div className="space-y-1">
                            {selectedCase.linked_incidents.map((inc) => (
                              <div
                                key={inc.incident_id}
                                className="p-2 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs flex justify-between"
                              >
                                <span className="font-mono text-cyan-400">
                                  {inc.report_reference} — {inc.title}
                                </span>
                                <span className="font-mono uppercase text-vyuh-text-muted">
                                  {inc.status}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>

                        {/* Governed Lifecycle Controls */}
                        <div className="p-3 bg-vyuh-elevated border border-vyuh-border-hairline rounded-xs space-y-2">
                          <div className="text-[11px] font-mono uppercase text-vyuh-text-secondary">
                            Governed Lifecycle Transition
                          </div>
                          <input
                            type="text"
                            value={transitionRationale}
                            onChange={(e) => setTransitionRationale(e.target.value)}
                            placeholder="Mandatory rationale (>= 10 chars)..."
                            className="w-full bg-vyuh-surface border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                          />
                          {(NEXT_STATUS_MAP[selectedCase.status] || []).includes("resolved") && (
                            <input
                              type="text"
                              value={outcomeSummary}
                              onChange={(e) => setOutcomeSummary(e.target.value)}
                              placeholder="Required outcome summary for resolution..."
                              className="w-full bg-vyuh-surface border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                            />
                          )}
                          <div className="flex flex-wrap gap-2">
                            {(NEXT_STATUS_MAP[selectedCase.status] || []).map((nxt) => (
                              <button
                                key={nxt}
                                type="button"
                                onClick={() => handleTransition(nxt)}
                                className="px-3 py-1 font-mono uppercase bg-cyan-600/20 hover:bg-cyan-600/30 border border-cyan-700 text-cyan-300 rounded-xs"
                              >
                                Transition → {nxt}
                              </button>
                            ))}
                          </div>
                        </div>
                      </div>
                    )}

                    {activeTab === "playbook" && (
                      <div className="space-y-3">
                        {!selectedCase.playbook_version_snapshot ? (
                          <p className="text-vyuh-text-muted">
                            No playbook attached to this response case.
                          </p>
                        ) : (
                          <>
                            <div className="font-semibold text-vyuh-text-primary">
                              {selectedCase.playbook_version_snapshot.title} (v
                              {selectedCase.playbook_version_snapshot.version})
                            </div>
                            <div className="space-y-2">
                              {selectedCase.playbook_version_snapshot.steps.map((st) => {
                                const done = selectedCase.completed_playbook_steps.includes(st.key);
                                return (
                                  <label
                                    key={st.key}
                                    className="flex items-start gap-2.5 p-2.5 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs cursor-pointer"
                                  >
                                    <input
                                      type="checkbox"
                                      checked={done}
                                      onChange={async (e) => {
                                        const upd = await togglePlaybookStep(
                                          selectedCase.id,
                                          st.key,
                                          e.target.checked
                                        );
                                        setSelectedCase(upd);
                                      }}
                                    />
                                    <div>
                                      <div className="text-vyuh-text-primary">{st.title}</div>
                                      <div className="text-[10px] font-mono text-vyuh-text-muted">
                                        {st.mandatory ? "MANDATORY" : "OPTIONAL"}
                                        {st.requires_approval ? " · APPROVAL REQUIRED" : ""}
                                        {st.requires_evidence ? " · EVIDENCE REQUIRED" : ""}
                                      </div>
                                    </div>
                                  </label>
                                );
                              })}
                            </div>
                          </>
                        )}
                      </div>
                    )}

                    {activeTab === "tasks" && (
                      <div className="space-y-3">
                        <div className="flex gap-2">
                          <input
                            type="text"
                            value={newTaskTitle}
                            onChange={(e) => setNewTaskTitle(e.target.value)}
                            placeholder="New response task title..."
                            className="flex-1 bg-vyuh-elevated border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                          />
                          <button
                            type="button"
                            onClick={async () => {
                              if (!newTaskTitle.trim()) return;
                              await createResponseTask(selectedCase.id, {
                                title: newTaskTitle.trim(),
                                description: "Analyst response task",
                                priority: selectedCase.priority,
                                is_mandatory: false,
                              });
                              setNewTaskTitle("");
                              await selectCase(selectedCase.id);
                            }}
                            className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xs"
                          >
                            Add Task
                          </button>
                        </div>
                        <div className="space-y-2">
                          {selectedCase.tasks.map((t) => (
                            <div
                              key={t.id}
                              className="p-2.5 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs flex items-center justify-between gap-2"
                            >
                              <div>
                                <div className="font-mono text-[11px] text-cyan-400">
                                  {t.task_reference} · {t.status.toUpperCase()}
                                </div>
                                <div className="text-vyuh-text-primary">{t.title}</div>
                              </div>
                              {t.status !== "completed" && (
                                <button
                                  type="button"
                                  onClick={async () => {
                                    await completeResponseTask(t.id, "Completed by analyst.");
                                    await selectCase(selectedCase.id);
                                  }}
                                  className="px-2.5 py-1 bg-emerald-950 border border-emerald-800 text-emerald-300 rounded-xs font-mono text-[11px]"
                                >
                                  Complete
                                </button>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {activeTab === "approvals" && (
                      <div className="space-y-3">
                        <div className="p-3 bg-vyuh-elevated border border-vyuh-border-hairline rounded-xs space-y-2">
                          <div className="font-semibold text-vyuh-text-primary flex items-center gap-1.5">
                            <UserCheck className="w-3.5 h-3.5 text-cyan-400" />
                            Request Consequential Action Approval (No Self-Approval)
                          </div>
                          <input
                            type="text"
                            value={approvalSummary}
                            onChange={(e) => setApprovalSummary(e.target.value)}
                            placeholder="Proposed external action summary..."
                            className="w-full bg-vyuh-surface border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                          />
                          <input
                            type="text"
                            value={approvalRationale}
                            onChange={(e) => setApprovalRationale(e.target.value)}
                            placeholder="Request rationale (>= 10 chars)..."
                            className="w-full bg-vyuh-surface border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                          />
                          <button
                            type="button"
                            onClick={async () => {
                              try {
                                await requestCaseApproval(
                                  selectedCase.id,
                                  approvalSummary,
                                  approvalRationale
                                );
                                setApprovalSummary("");
                                setApprovalRationale("");
                                await selectCase(selectedCase.id);
                              } catch (err) {
                                setError(
                                  err instanceof Error ? err.message : "Approval request failed."
                                );
                              }
                            }}
                            className="px-3 py-1 bg-cyan-600 text-white rounded-xs"
                          >
                            Submit Approval Request
                          </button>
                        </div>

                        {selectedCase.approvals.map((a) => (
                          <div
                            key={a.id}
                            className="p-3 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs space-y-1.5"
                          >
                            <div className="flex justify-between font-mono text-[11px]">
                              <span className="text-cyan-400">{a.approval_reference}</span>
                              <span className="uppercase text-amber-400">{a.status}</span>
                            </div>
                            <div className="text-vyuh-text-primary">{a.action_summary}</div>
                            <div className="text-[11px] text-vyuh-text-secondary">
                              {a.request_rationale}
                            </div>
                            {a.status === "pending" && (
                              <div className="flex gap-2 pt-1">
                                <button
                                  type="button"
                                  onClick={async () => {
                                    try {
                                      await decideCaseApproval(
                                        a.id,
                                        true,
                                        "Approved after secondary analyst review."
                                      );
                                      await selectCase(selectedCase.id);
                                    } catch (err) {
                                      setError(
                                        err instanceof Error ? err.message : "Decision failed."
                                      );
                                    }
                                  }}
                                  className="px-2.5 py-1 bg-emerald-950 border border-emerald-800 text-emerald-300 rounded-xs"
                                >
                                  Approve
                                </button>
                                <button
                                  type="button"
                                  onClick={async () => {
                                    try {
                                      await decideCaseApproval(
                                        a.id,
                                        false,
                                        "Rejected: insufficient corroboration."
                                      );
                                      await selectCase(selectedCase.id);
                                    } catch (err) {
                                      setError(
                                        err instanceof Error ? err.message : "Decision failed."
                                      );
                                    }
                                  }}
                                  className="px-2.5 py-1 bg-red-950 border border-red-800 text-red-300 rounded-xs"
                                >
                                  Reject
                                </button>
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}

                    {activeTab === "actions" && (
                      <div className="space-y-3">
                        <div className="p-3 bg-vyuh-elevated border border-vyuh-border-hairline rounded-xs space-y-2">
                          <div className="font-semibold text-vyuh-text-primary flex items-center gap-1.5">
                            <ClipboardCheck className="w-3.5 h-3.5 text-cyan-400" />
                            Record Manual Action Performed Outside VYUH
                          </div>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                            <input
                              type="text"
                              value={manualActionType}
                              onChange={(e) => setManualActionType(e.target.value)}
                              placeholder="Action type"
                              className="bg-vyuh-surface border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                            />
                            <input
                              type="text"
                              value={manualSystem}
                              onChange={(e) => setManualSystem(e.target.value)}
                              placeholder="External system/provider (e.g. Registrar)"
                              className="bg-vyuh-surface border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                            />
                          </div>
                          <input
                            type="text"
                            value={manualDesc}
                            onChange={(e) => setManualDesc(e.target.value)}
                            placeholder="Description of manual action executed..."
                            className="w-full bg-vyuh-surface border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                          />
                          <button
                            type="button"
                            onClick={async () => {
                              try {
                                await recordManualAction(selectedCase.id, {
                                  action_type: manualActionType,
                                  description: manualDesc,
                                  external_system: manualSystem,
                                  outcome_notes: "Submitted manually outside VYUH.",
                                });
                                setManualSystem("");
                                setManualDesc("");
                                await selectCase(selectedCase.id);
                              } catch (err) {
                                setError(err instanceof Error ? err.message : "Record failed.");
                              }
                            }}
                            className="px-3 py-1 bg-cyan-600 text-white rounded-xs"
                          >
                            Record Manual Action
                          </button>
                        </div>

                        {selectedCase.actions.map((ac) => (
                          <div
                            key={ac.id}
                            className="p-3 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs space-y-1.5"
                          >
                            <div className="flex justify-between font-mono text-[11px]">
                              <span className="text-cyan-400">
                                {ac.action_reference} · {ac.external_system}
                              </span>
                              <span className="uppercase text-amber-400">
                                {ac.verification_status}
                              </span>
                            </div>
                            <div className="text-vyuh-text-primary">{ac.description}</div>
                            {ac.verification_status === "pending_verification" && (
                              <button
                                type="button"
                                onClick={async () => {
                                  await verifyManualAction(
                                    ac.id,
                                    "verified",
                                    "Verified external provider confirmation receipt."
                                  );
                                  await selectCase(selectedCase.id);
                                }}
                                className="px-2.5 py-1 bg-emerald-950 border border-emerald-800 text-emerald-300 rounded-xs text-[11px] font-mono"
                              >
                                Verify Outcome
                              </button>
                            )}
                          </div>
                        ))}
                      </div>
                    )}

                    {activeTab === "guidance" && (
                      <div className="space-y-3">
                        <div className="flex gap-2">
                          <select
                            value={guidanceCategory}
                            onChange={(e) => setGuidanceCategory(e.target.value)}
                            className="bg-vyuh-elevated border border-vyuh-border-hairline px-2.5 py-1.5 rounded-xs"
                          >
                            <option value="phishing">Phishing Guidance</option>
                            <option value="upi_payment_fraud">Financial / UPI Fraud (1930)</option>
                            <option value="account_takeover">Account Compromise</option>
                            <option value="malicious_app">Malware Safety (CERT-In)</option>
                            <option value="identity_impersonation">Identity Impersonation</option>
                          </select>
                          <button
                            type="button"
                            onClick={async () => {
                              await prepareVictimGuidance(selectedCase.id, guidanceCategory);
                              await selectCase(selectedCase.id);
                            }}
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-cyan-600 text-white rounded-xs"
                          >
                            <HeartHandshake className="w-3.5 h-3.5" />
                            Prepare Guidance
                          </button>
                        </div>

                        {selectedCase.guidance_records.map((g) => (
                          <div
                            key={g.id}
                            className="p-3 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs space-y-2"
                          >
                            <div className="flex justify-between items-center">
                              <span className="font-semibold text-vyuh-text-primary">
                                {g.guidance_title}
                              </span>
                              <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 bg-vyuh-elevated border border-vyuh-border-hairline text-cyan-400 rounded-xs">
                                {g.handoff_status}
                              </span>
                            </div>
                            <ul className="list-disc list-inside space-y-1 text-vyuh-text-secondary">
                              {g.guidance_steps.map((s, idx) => (
                                <li key={idx}>{s}</li>
                              ))}
                            </ul>
                            {g.handoff_status === "prepared" && (
                              <button
                                type="button"
                                onClick={async () => {
                                  await updateGuidanceHandoff(g.id, "handed_off");
                                  await selectCase(selectedCase.id);
                                }}
                                className="px-2.5 py-1 bg-emerald-950 border border-emerald-800 text-emerald-300 rounded-xs text-[11px] font-mono"
                              >
                                Mark Handed Off Manually
                              </button>
                            )}
                          </div>
                        ))}
                      </div>
                    )}

                    {activeTab === "timeline" && (
                      <div className="space-y-2">
                        {selectedCase.timeline_events.map((ev) => (
                          <div
                            key={ev.id}
                            className="p-2.5 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs"
                          >
                            <div className="flex justify-between font-mono text-[10px] text-vyuh-text-muted">
                              <span className="text-cyan-400">{ev.event_type}</span>
                              <span>{new Date(ev.created_at).toLocaleString()}</span>
                            </div>
                            <div className="text-vyuh-text-primary mt-0.5">{ev.description}</div>
                            {ev.rationale && (
                              <div className="text-[11px] text-vyuh-text-secondary mt-0.5">
                                Rationale: {ev.rationale}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

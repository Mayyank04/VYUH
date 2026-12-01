"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertOctagon,
  CheckSquare,
  RefreshCw,
  ShieldAlert,
  Sliders,
} from "lucide-react";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { getRiskBandBadgeClasses, RiskDossierPanel } from "@/components/risk/RiskDossierPanel";
import {
  fetchRiskAssessments,
  fetchRiskMethodology,
  fetchRiskTelemetry,
  reconcileRiskAssessments,
} from "@/lib/riskApi";
import type {
  RiskAssessmentListItem,
  RiskMethodologyResponse,
  RiskTelemetryResponse,
} from "@/types/risk";

export default function AnalystRiskWorkstationPage() {
  const [telemetry, setTelemetry] = useState<RiskTelemetryResponse | null>(null);
  const [methodology, setMethodology] = useState<RiskMethodologyResponse | null>(null);
  const [items, setItems] = useState<RiskAssessmentListItem[]>([]);
  const [selected, setSelected] = useState<RiskAssessmentListItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [reconciling, setReconciling] = useState(false);
  const [showMethodology, setShowMethodology] = useState(false);

  // Filters
  const [subjectTypeFilter, setSubjectTypeFilter] = useState<string>("");
  const [bandFilter, setBandFilter] = useState<string>("");
  const [urgencyFilter, setUrgencyFilter] = useState<string>("");

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    try {
      const [tel, listRes, meth] = await Promise.all([
        fetchRiskTelemetry(),
        fetchRiskAssessments({
          subject_type: subjectTypeFilter || undefined,
          risk_band: bandFilter || undefined,
          urgency_level: urgencyFilter || undefined,
          page_size: 50,
        }),
        fetchRiskMethodology(),
      ]);
      setTelemetry(tel);
      setItems(listRes.items);
      setMethodology(meth);
      setSelected((prev) => {
        if (prev && listRes.items.some((i) => i.id === prev.id)) {
          return listRes.items.find((i) => i.id === prev.id) || null;
        }
        return listRes.items[0] || null;
      });
    } finally {
      setLoading(false);
    }
  }, [subjectTypeFilter, bandFilter, urgencyFilter]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const handleReconcile = async () => {
    setReconciling(true);
    try {
      await reconcileRiskAssessments();
      await loadWorkspace();
    } finally {
      setReconciling(false);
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
                <ShieldAlert className="w-4 h-4" />
                <span>Phase 8 · Deterministic Risk Engine</span>
              </div>
              <h1 className="text-xl font-semibold text-vyuh-text-primary mt-1">
                Risk Intelligence & Composite Scoring
              </h1>
              <p className="text-xs text-vyuh-text-secondary mt-0.5">
                Explainable multi-dimensional scoring across Incidents, ThreatGraph Entities, and Campaigns.
              </p>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setShowMethodology((v) => !v)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-vyuh-surface hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-vyuh-text-primary rounded-xs"
              >
                <Sliders className="w-3.5 h-3.5 text-cyan-400" />
                {showMethodology ? "Hide Methodology" : "Methodology & Safeguards"}
              </button>
              <button
                type="button"
                onClick={handleReconcile}
                disabled={reconciling}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white rounded-xs disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${reconciling ? "animate-spin" : ""}`} />
                {reconciling ? "Reconciling..." : "Reconcile All"}
              </button>
            </div>
          </div>

          {/* Authentic Operational Telemetry Strip */}
          {telemetry && (
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Incident Coverage
                </div>
                <div className="text-lg font-mono font-bold text-vyuh-text-primary mt-1">
                  {telemetry.assessed_incidents} / {telemetry.total_incidents}
                  <span className="text-xs font-normal text-cyan-400 ml-1.5">
                    ({telemetry.coverage_percentage}%)
                  </span>
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Critical & High
                </div>
                <div className="text-lg font-mono font-bold text-orange-400 mt-1">
                  {telemetry.critical_and_high_count}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  High / Critical Urgency
                </div>
                <div className="text-lg font-mono font-bold text-red-400 mt-1">
                  {telemetry.high_urgency_count}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Analyst Overrides
                </div>
                <div className="text-lg font-mono font-bold text-amber-400 mt-1">
                  {telemetry.overridden_count}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Stale Assessments
                </div>
                <div className="text-lg font-mono font-bold text-vyuh-text-primary mt-1">
                  {telemetry.stale_count}
                </div>
              </div>
            </div>
          )}

          {/* Methodology Disclosure Drawer */}
          {showMethodology && methodology && (
            <div className="bg-vyuh-elevated border border-vyuh-border-hairline p-4 rounded-xs space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-semibold uppercase tracking-wide text-cyan-400">
                  Deterministic Scoring Methodology ({methodology.engine_version})
                </h2>
                <span className="text-[11px] font-mono text-vyuh-text-muted">
                  0–100 Bounded · Zero External Calls
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div>
                  <div className="font-mono text-[11px] text-vyuh-text-secondary mb-1">
                    Dimension Weights
                  </div>
                  <ul className="space-y-1 text-vyuh-text-primary font-mono text-[11px]">
                    {Object.entries(methodology.weights).map(([k, v]) => (
                      <li key={k}>
                        {k}: {(v * 100).toFixed(0)}%
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <div className="font-mono text-[11px] text-vyuh-text-secondary mb-1">
                    Active False-Positive Safeguards
                  </div>
                  <ul className="list-disc list-inside space-y-1 text-vyuh-text-secondary text-[11px]">
                    {methodology.safeguards.map((s, idx) => (
                      <li key={idx}>{s}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}

          {/* Main Split Workspace */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Queue Column */}
            <div className="lg:col-span-5 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex flex-col">
              <div className="p-3 bg-vyuh-elevated border-b border-vyuh-border-hairline space-y-2">
                <div className="text-xs font-semibold text-vyuh-text-primary">
                  Assessed Subjects ({items.length})
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <select
                    aria-label="Filter by subject type"
                    value={subjectTypeFilter}
                    onChange={(e) => setSubjectTypeFilter(e.target.value)}
                    className="bg-vyuh-surface border border-vyuh-border-hairline text-[11px] text-vyuh-text-primary px-2 py-1 rounded-xs"
                  >
                    <option value="">All Types</option>
                    <option value="incident">Incidents</option>
                    <option value="entity">Entities</option>
                    <option value="campaign">Campaigns</option>
                  </select>
                  <select
                    aria-label="Filter by risk band"
                    value={bandFilter}
                    onChange={(e) => setBandFilter(e.target.value)}
                    className="bg-vyuh-surface border border-vyuh-border-hairline text-[11px] text-vyuh-text-primary px-2 py-1 rounded-xs"
                  >
                    <option value="">All Bands</option>
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="moderate">Moderate</option>
                    <option value="low">Low</option>
                    <option value="informational">Informational</option>
                  </select>
                  <select
                    aria-label="Filter by urgency"
                    value={urgencyFilter}
                    onChange={(e) => setUrgencyFilter(e.target.value)}
                    className="bg-vyuh-surface border border-vyuh-border-hairline text-[11px] text-vyuh-text-primary px-2 py-1 rounded-xs"
                  >
                    <option value="">All Urgencies</option>
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="moderate">Moderate</option>
                    <option value="low">Low</option>
                  </select>
                </div>
              </div>

              <div className="divide-y divide-vyuh-border-subtle max-h-[680px] overflow-y-auto">
                {loading ? (
                  <div className="p-6 text-center text-xs font-mono text-vyuh-text-muted">
                    Loading risk assessments...
                  </div>
                ) : items.length === 0 ? (
                  <div className="p-6 text-center space-y-2">
                    <Activity className="w-6 h-6 text-vyuh-text-muted mx-auto" />
                    <div className="text-xs text-vyuh-text-secondary">
                      No risk assessments match the current filters.
                    </div>
                    <p className="text-[11px] text-vyuh-text-muted">
                      Click &ldquo;Reconcile All&rdquo; to evaluate existing incidents, entities, and campaigns.
                    </p>
                  </div>
                ) : (
                  items.map((item) => {
                    const isSelected = selected?.id === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => setSelected(item)}
                        className={`w-full text-left p-3 transition-colors ${
                          isSelected
                            ? "bg-vyuh-surface-active border-l-2 border-l-cyan-400"
                            : "hover:bg-vyuh-surface-hover"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 bg-vyuh-elevated border border-vyuh-border-hairline text-cyan-400 rounded-xs">
                              {item.subject_type}
                            </span>
                            <span className="text-xs font-mono font-medium text-vyuh-text-primary">
                              {item.subject_reference}
                            </span>
                          </div>
                          <span
                            className={`text-[10px] font-mono uppercase px-1.5 py-0.5 rounded-xs border ${getRiskBandBadgeClasses(
                              item.effective_risk_band
                            )}`}
                          >
                            {item.composite_score} · {item.effective_risk_band}
                          </span>
                        </div>
                        <div className="flex items-center justify-between mt-1.5 text-[11px] text-vyuh-text-muted">
                          <span>
                            Urgency: <span className="uppercase">{item.urgency_level}</span> · Conf:{" "}
                            {(item.confidence_score * 100).toFixed(0)}%
                          </span>
                          <span className="flex items-center gap-1">
                            {item.is_overridden && (
                              <span className="text-amber-400 font-mono text-[10px]">OVERRIDE</span>
                            )}
                            {item.is_stale && (
                              <span className="text-orange-400 font-mono text-[10px]">STALE</span>
                            )}
                          </span>
                        </div>
                      </button>
                    );
                  })
                )}
              </div>
            </div>

            {/* Detail Dossier Column */}
            <div className="lg:col-span-7">
              {selected ? (
                <RiskDossierPanel
                  key={selected.id}
                  subjectType={selected.subject_type}
                  subjectId={selected.subject_id}
                  onAssessmentUpdated={() => {
                    fetchRiskTelemetry().then(setTelemetry).catch(() => {});
                  }}
                />
              ) : (
                <div className="bg-vyuh-surface border border-vyuh-border-hairline p-8 rounded-xs text-center space-y-2">
                  <CheckSquare className="w-6 h-6 text-vyuh-text-muted mx-auto" />
                  <p className="text-xs text-vyuh-text-secondary">
                    Select an assessed Incident, Entity, or Campaign from the queue to inspect its full calculation trace.
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

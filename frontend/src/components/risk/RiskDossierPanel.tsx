"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  Sliders,
} from "lucide-react";
import {
  fetchRiskHistory,
  fetchRiskOverrides,
  fetchSubjectRisk,
  overrideRiskAssessment,
  reassessSubjectRisk,
  restoreRiskAssessment,
} from "@/lib/riskApi";
import type {
  RiskAssessmentResponse,
  RiskBand,
  RiskHistoryItem,
  RiskOverrideEntry,
  RiskSubjectType,
} from "@/types/risk";

interface RiskDossierPanelProps {
  subjectType: RiskSubjectType;
  subjectId: string;
  compact?: boolean;
  onAssessmentUpdated?: (assessment: RiskAssessmentResponse) => void;
}

export function getRiskBandBadgeClasses(band: string): string {
  switch (band) {
    case "critical":
      return "text-red-400 bg-red-950 border-red-900";
    case "high":
      return "text-orange-400 bg-orange-950 border-orange-900";
    case "moderate":
      return "text-yellow-400 bg-yellow-950 border-yellow-900";
    case "low":
      return "text-vyuh-severity-low bg-vyuh-severity-low-bg border-vyuh-severity-low-border";
    default:
      return "text-vyuh-severity-info bg-vyuh-severity-info-bg border-vyuh-severity-info-border";
  }
}

export function RiskDossierPanel({
  subjectType,
  subjectId,
  compact = false,
  onAssessmentUpdated,
}: RiskDossierPanelProps) {
  const [assessment, setAssessment] = useState<RiskAssessmentResponse | null>(null);
  const [history, setHistory] = useState<RiskHistoryItem[]>([]);
  const [overrides, setOverrides] = useState<RiskOverrideEntry[]>([]);
  const [activeTab, setActiveTab] = useState<"signals" | "trace" | "history">("signals");
  const [loading, setLoading] = useState(true);
  const [reassessing, setReassessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Override modal state
  const [showOverrideForm, setShowOverrideForm] = useState(false);
  const [overrideBand, setOverrideBand] = useState<RiskBand>("high");
  const [overrideRationale, setOverrideRationale] = useState("");
  const [submittingOverride, setSubmittingOverride] = useState(false);
  const [overrideError, setOverrideError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [aData, hData, oData] = await Promise.all([
        fetchSubjectRisk(subjectType, subjectId),
        fetchRiskHistory(subjectType, subjectId),
        fetchRiskOverrides(subjectType, subjectId),
      ]);
      if (!aData || !aData.override_state) {
        setError("Risk assessment unavailable.");
        return;
      }
      setAssessment(aData);
      setHistory(Array.isArray(hData) ? hData : []);
      setOverrides(Array.isArray(oData) ? oData : []);
      if (onAssessmentUpdated) onAssessmentUpdated(aData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load risk assessment.");
    } finally {
      setLoading(false);
    }
  }, [subjectType, subjectId, onAssessmentUpdated]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleReassess = async () => {
    setReassessing(true);
    setError(null);
    try {
      const updated = await reassessSubjectRisk(subjectType, subjectId, true);
      setAssessment(updated);
      const [hData, oData] = await Promise.all([
        fetchRiskHistory(subjectType, subjectId),
        fetchRiskOverrides(subjectType, subjectId),
      ]);
      setHistory(hData);
      setOverrides(oData);
      if (onAssessmentUpdated) onAssessmentUpdated(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reassessment failed.");
    } finally {
      setReassessing(false);
    }
  };

  const handleApplyOverride = async (e: React.FormEvent) => {
    e.preventDefault();
    if (overrideRationale.trim().length < 10) {
      setOverrideError("Override rationale must be at least 10 characters.");
      return;
    }
    setSubmittingOverride(true);
    setOverrideError(null);
    try {
      const updated = await overrideRiskAssessment(
        subjectType,
        subjectId,
        overrideBand,
        overrideRationale.trim()
      );
      setAssessment(updated);
      setShowOverrideForm(false);
      setOverrideRationale("");
      const oData = await fetchRiskOverrides(subjectType, subjectId);
      setOverrides(oData);
      if (onAssessmentUpdated) onAssessmentUpdated(updated);
    } catch (err) {
      setOverrideError(err instanceof Error ? err.message : "Override failed.");
    } finally {
      setSubmittingOverride(false);
    }
  };

  const handleRestore = async () => {
    const reason = "Analyst restored engine-generated risk assessment.";
    setSubmittingOverride(true);
    try {
      const updated = await restoreRiskAssessment(subjectType, subjectId, reason);
      setAssessment(updated);
      const oData = await fetchRiskOverrides(subjectType, subjectId);
      setOverrides(oData);
      if (onAssessmentUpdated) onAssessmentUpdated(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Restore failed.");
    } finally {
      setSubmittingOverride(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-vyuh-surface border border-vyuh-border-hairline p-4 rounded-sm text-xs font-mono text-vyuh-text-secondary">
        Evaluating deterministic risk dossier...
      </div>
    );
  }

  if (error || !assessment) {
    return (
      <div className="bg-vyuh-surface border border-red-900/60 p-4 rounded-sm text-xs text-red-400">
        {error || "Risk assessment unavailable."}
      </div>
    );
  }

  const dimensions = [
    { label: "Threat Severity", score: assessment.threat_severity_score, weight: "40%" },
    { label: "Impact", score: assessment.impact_score, weight: "25%" },
    { label: "Exposure", score: assessment.exposure_score, weight: "20%" },
    { label: "Corroboration", score: assessment.corroboration_score, weight: "15%" },
  ];

  return (
    <div className="bg-vyuh-surface border border-vyuh-border-hairline rounded-sm overflow-hidden">
      {/* Header Bar */}
      <div className="px-4 py-3 bg-vyuh-elevated border-b border-vyuh-border-hairline flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-cyan-400" />
          <span className="text-xs font-semibold tracking-wide text-vyuh-text-primary uppercase">
            Composite Risk Assessment
          </span>
          <span className="text-[11px] font-mono text-vyuh-text-muted">
            {assessment.assessment_reference} · {assessment.engine_version}
          </span>
          {assessment.is_stale && (
            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-xs bg-amber-950 border border-amber-900 text-amber-400">
              STALE
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleReassess}
            disabled={reassessing}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium bg-vyuh-surface hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-vyuh-text-primary rounded-xs transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${reassessing ? "animate-spin" : ""}`} />
            {reassessing ? "Reassessing..." : "Reassess"}
          </button>

          {!assessment.override_state.is_overridden ? (
            <button
              type="button"
              onClick={() => setShowOverrideForm((v) => !v)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium bg-vyuh-surface hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-cyan-400 rounded-xs transition-colors"
            >
              <Sliders className="w-3.5 h-3.5" />
              Override
            </button>
          ) : (
            <button
              type="button"
              onClick={handleRestore}
              disabled={submittingOverride}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium bg-vyuh-surface hover:bg-vyuh-surface-hover border border-amber-800 text-amber-400 rounded-xs transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Restore Engine
            </button>
          )}
        </div>
      </div>

      {/* Top Score & Distinct Governance Row */}
      <div className={`p-4 grid gap-4 border-b border-vyuh-border-subtle ${compact ? "grid-cols-1" : "grid-cols-1 md:grid-cols-3"}`}>
        {/* Engine Score */}
        <div className="bg-vyuh-canvas/60 border border-vyuh-border-subtle p-3 rounded-xs">
          <div className="text-[10px] font-mono uppercase tracking-wider text-vyuh-text-muted mb-1">
            ENGINE ASSESSMENT
          </div>
          <div className="flex items-baseline gap-2.5">
            <span className="text-2xl font-mono font-bold tabular-nums text-vyuh-text-primary">
              {assessment.composite_score}
            </span>
            <span className="text-xs font-mono text-vyuh-text-muted">/ 100</span>
            <span
              className={`text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-xs border ${getRiskBandBadgeClasses(
                assessment.risk_band
              )}`}
            >
              [{assessment.risk_band}]
            </span>
          </div>
          {assessment.override_state.is_overridden && (
            <div className="mt-2 pt-2 border-t border-vyuh-border-subtle">
              <div className="text-[10px] font-mono uppercase text-amber-400">
                ANALYST OVERRIDE ACTIVE: [{assessment.override_state.override_risk_band}]
              </div>
              <p className="text-[11px] text-vyuh-text-secondary mt-0.5">
                {assessment.override_state.override_reason}
              </p>
            </div>
          )}
        </div>

        {/* Confidence & Urgency (Distinct from Severity) */}
        <div className="bg-vyuh-canvas/60 border border-vyuh-border-subtle p-3 rounded-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-mono uppercase text-vyuh-text-muted">CONFIDENCE</span>
            <span className="text-xs font-mono text-vyuh-text-primary">
              {(assessment.confidence_score * 100).toFixed(0)}% ({assessment.confidence_level.toUpperCase()})
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-mono uppercase text-vyuh-text-muted">TRIAGE URGENCY</span>
            <span
              className={`text-[10px] font-mono uppercase px-1.5 py-0.5 rounded-xs border ${getRiskBandBadgeClasses(
                assessment.urgency_level
              )}`}
            >
              {assessment.urgency_level} ({assessment.urgency_score}/100)
            </span>
          </div>
          <div className="flex items-center justify-between text-[11px] text-vyuh-text-muted pt-1">
            <span className="inline-flex items-center gap-1">
              <Clock className="w-3 h-3" /> Assessed
            </span>
            <span className="font-mono">{new Date(assessment.assessed_at).toLocaleString()}</span>
          </div>
        </div>

        {/* 4 Dimensions */}
        <div className="bg-vyuh-canvas/60 border border-vyuh-border-subtle p-3 rounded-xs space-y-1.5">
          {dimensions.map((dim) => (
            <div key={dim.label} className="space-y-0.5">
              <div className="flex justify-between text-[11px]">
                <span className="text-vyuh-text-secondary">
                  {dim.label} <span className="text-vyuh-text-muted">({dim.weight})</span>
                </span>
                <span className="font-mono tabular-nums text-vyuh-text-primary">{dim.score}</span>
              </div>
              <div className="h-1.5 bg-vyuh-elevated rounded-xs overflow-hidden">
                <div
                  className="h-full bg-cyan-500"
                  style={{ width: `${Math.min(100, Math.max(0, dim.score))}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Analyst Override Form */}
      {showOverrideForm && (
        <form
          onSubmit={handleApplyOverride}
          className="p-4 bg-vyuh-elevated border-b border-vyuh-border-hairline space-y-3"
        >
          <div className="text-xs font-semibold text-vyuh-text-primary">
            Apply Analyst Risk Band Override
          </div>
          <p className="text-[11px] text-vyuh-text-secondary">
            Engine score ({assessment.composite_score}/100) remains preserved. Your override and rationale are logged immutably.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div>
              <label className="block text-[11px] font-mono text-vyuh-text-secondary mb-1">
                Override Band
              </label>
              <select
                value={overrideBand}
                onChange={(e) => setOverrideBand(e.target.value as RiskBand)}
                className="w-full bg-vyuh-surface border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-2.5 py-1.5 rounded-xs"
              >
                <option value="informational">Informational</option>
                <option value="low">Low</option>
                <option value="moderate">Moderate</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="block text-[11px] font-mono text-vyuh-text-secondary mb-1">
                Mandatory Rationale (min 10 chars)
              </label>
              <input
                type="text"
                value={overrideRationale}
                onChange={(e) => setOverrideRationale(e.target.value)}
                placeholder="Explain why analyst judgment differs from deterministic score..."
                className="w-full bg-vyuh-surface border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-2.5 py-1.5 rounded-xs"
              />
            </div>
          </div>
          {overrideError && <div className="text-xs text-red-400">{overrideError}</div>}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowOverrideForm(false)}
              className="px-3 py-1 text-xs text-vyuh-text-secondary hover:text-vyuh-text-primary"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submittingOverride}
              className="px-3 py-1 text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white rounded-xs disabled:opacity-50"
            >
              {submittingOverride ? "Saving..." : "Confirm Override"}
            </button>
          </div>
        </form>
      )}

      {/* Summary & Limitations */}
      <div className="px-4 py-3 border-b border-vyuh-border-subtle space-y-1.5">
        <p className="text-xs text-vyuh-text-primary leading-relaxed">{assessment.summary}</p>
        <p className="text-[11px] text-vyuh-text-muted italic">{assessment.limitations_text}</p>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-vyuh-border-hairline bg-vyuh-elevated text-xs">
        {[
          { id: "signals", label: `Signals & Gaps (${assessment.contributing_signals.length})` },
          { id: "trace", label: "Calculation Trace" },
          { id: "history", label: `History (${history.length}) & Overrides (${overrides.length})` },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id as "signals" | "trace" | "history")}
            className={`px-4 py-2 font-medium border-b-2 transition-colors ${
              activeTab === tab.id
                ? "border-cyan-400 text-cyan-400 bg-vyuh-surface/50"
                : "border-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="p-4 space-y-4">
        {activeTab === "signals" && (
          <div className="space-y-4">
            {/* Contributing Signals */}
            <div>
              <h4 className="text-[11px] font-mono uppercase text-vyuh-text-secondary mb-2">
                Contributing Risk Signals
              </h4>
              {assessment.contributing_signals.length === 0 ? (
                <p className="text-xs text-vyuh-text-muted">No positive risk contributors recorded.</p>
              ) : (
                <div className="space-y-1.5">
                  {assessment.contributing_signals.map((sig, idx) => (
                    <div
                      key={`${sig.signal_name}-${idx}`}
                      className="flex items-start justify-between gap-3 p-2.5 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs text-xs"
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-medium text-vyuh-text-primary">
                            {sig.signal_name}
                          </span>
                          <span className="text-[10px] font-mono px-1.5 py-0.2 bg-vyuh-elevated border border-vyuh-border-hairline text-cyan-400 rounded-xs">
                            {sig.source_module}
                          </span>
                          <span className="text-[10px] font-mono text-vyuh-text-muted">
                            [{sig.evidence_status}]
                          </span>
                        </div>
                        <p className="text-[11px] text-vyuh-text-secondary mt-0.5">{sig.explanation}</p>
                      </div>
                      <span className="font-mono text-xs text-orange-400 shrink-0">
                        +{sig.contribution}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Mitigating & Excluded Weak Signals */}
            {assessment.mitigating_signals.length > 0 && (
              <div>
                <h4 className="text-[11px] font-mono uppercase text-vyuh-text-secondary mb-2">
                  Mitigating & Excluded Weak Signals
                </h4>
                <div className="space-y-1.5">
                  {assessment.mitigating_signals.map((sig, idx) => (
                    <div
                      key={`${sig.signal_name}-${idx}`}
                      className="flex items-start justify-between gap-3 p-2.5 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs text-xs"
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                          <span className="font-mono font-medium text-vyuh-text-primary">
                            {sig.signal_name}
                          </span>
                        </div>
                        <p className="text-[11px] text-vyuh-text-secondary mt-0.5">{sig.explanation}</p>
                      </div>
                      <span className="font-mono text-xs text-emerald-400 shrink-0">
                        {sig.contribution}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Missing Information */}
            {assessment.missing_information.length > 0 && (
              <div>
                <h4 className="text-[11px] font-mono uppercase text-amber-400 mb-2 flex items-center gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5" /> Missing Information (Not Proof of Safety)
                </h4>
                <ul className="list-disc list-inside space-y-1 text-xs text-vyuh-text-secondary">
                  {assessment.missing_information.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {activeTab === "trace" && (
          <pre className="p-3 bg-vyuh-canvas border border-vyuh-border-subtle rounded-md text-[11px] font-mono text-vyuh-text-code overflow-x-auto">
            {JSON.stringify(assessment.calculation_trace, null, 2)}
          </pre>
        )}

        {activeTab === "history" && (
          <div className="space-y-4">
            <div>
              <h4 className="text-[11px] font-mono uppercase text-vyuh-text-secondary mb-2">
                Score Change History
              </h4>
              {history.length === 0 ? (
                <p className="text-xs text-vyuh-text-muted">No history records yet.</p>
              ) : (
                <div className="space-y-1.5">
                  {history.map((h) => (
                    <div
                      key={h.id}
                      className="flex items-center justify-between gap-2 p-2 bg-vyuh-canvas/50 border border-vyuh-border-subtle rounded-xs text-xs"
                    >
                      <div>
                        <div className="text-vyuh-text-primary">{h.change_explanation}</div>
                        <div className="text-[10px] font-mono text-vyuh-text-muted">
                          {h.trigger_reason} · {new Date(h.created_at).toLocaleString()}
                        </div>
                      </div>
                      <span className="font-mono text-xs text-cyan-400 shrink-0">
                        {h.composite_score}/100
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {overrides.length > 0 && (
              <div>
                <h4 className="text-[11px] font-mono uppercase text-vyuh-text-secondary mb-2">
                  Analyst Override Ledger
                </h4>
                <div className="space-y-1.5">
                  {overrides.map((o) => (
                    <div
                      key={o.id}
                      className="p-2 bg-vyuh-canvas/50 border border-amber-900/40 rounded-xs text-xs"
                    >
                      <div className="flex justify-between font-mono text-[11px] text-amber-400">
                        <span className="uppercase">{o.action}</span>
                        <span>{new Date(o.created_at).toLocaleString()}</span>
                      </div>
                      <p className="text-vyuh-text-secondary mt-1">{o.rationale}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

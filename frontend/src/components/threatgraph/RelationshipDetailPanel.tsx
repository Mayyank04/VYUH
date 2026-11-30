"use client";

import React, { useState } from "react";
import {
  X,
  CheckCircle2,
  XCircle,
  FileSpreadsheet,
  AlertCircle,
  Clock,
  Shield,
} from "lucide-react";
import { reviewRelationship } from "@/lib/threatgraphApi";
import { GraphEdge } from "@/types/threatgraph";

interface RelationshipDetailPanelProps {
  edge: GraphEdge;
  onClose: () => void;
  onEdgeUpdated?: () => void;
}

export function RelationshipDetailPanel({
  edge,
  onClose,
  onEdgeUpdated,
}: RelationshipDetailPanelProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [rationale, setRationale] = useState("");
  const [showDismissInput, setShowDismissInput] = useState(false);

  const handleReview = async (decision: "confirmed" | "dismissed") => {
    try {
      setIsSubmitting(true);
      await reviewRelationship(edge.id, decision, rationale);
      setShowDismissInput(false);
      if (onEdgeUpdated) onEdgeUpdated();
    } catch {
      // Handled gracefully
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="w-full md:w-96 bg-vyuh-elevated border-l border-vyuh-border-hairline flex flex-col h-full overflow-y-auto">
      {/* Header */}
      <div className="p-4 border-b border-vyuh-border-hairline flex items-center justify-between sticky top-0 bg-vyuh-elevated/95 backdrop-blur-xs z-10">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 rounded-xs bg-vyuh-surface border border-vyuh-border-hairline text-sky-400">
              {edge.relationship_type.replace(/_/g, " ")}
            </span>
            <span className="text-xs font-mono text-vyuh-text-muted">
              {edge.relationship_reference}
            </span>
          </div>
          <h3 className="text-sm font-semibold text-vyuh-text-primary mt-1">
            Relationship Evidence
          </h3>
        </div>
        <button
          onClick={onClose}
          className="p-1 text-vyuh-text-secondary hover:text-vyuh-text-primary rounded-xs hover:bg-vyuh-surface"
          aria-label="Close Edge Inspector"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="p-4 space-y-5 flex-1">
        {/* Status & Confidence Badge */}
        <div className="p-3 bg-vyuh-surface border border-vyuh-border-hairline rounded-sm space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs text-vyuh-text-secondary">Confidence Assessment</span>
            <span
              className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded-xs border ${
                edge.confidence === "high"
                  ? "bg-emerald-950/40 border-emerald-800 text-emerald-400"
                  : edge.confidence === "medium"
                  ? "bg-cyan-950/40 border-cyan-800 text-cyan-400"
                  : "bg-amber-950/40 border-amber-800 text-amber-400"
              }`}
            >
              {edge.confidence} Confidence
            </span>
          </div>
          <div className="flex items-center justify-between text-xs">
            <span className="text-vyuh-text-secondary">Review State</span>
            <span className="font-mono text-vyuh-text-primary uppercase text-[11px]">
              {edge.is_dismissed ? (
                <span className="text-rose-400">Dismissed</span>
              ) : edge.analyst_reviewed_state === "confirmed" ? (
                <span className="text-emerald-400">Analyst Confirmed</span>
              ) : (
                <span className="text-vyuh-text-muted">Unreviewed Machine Link</span>
              )}
            </span>
          </div>
        </div>

        {/* Verifiable Link Explanation Card */}
        <div className="p-3 bg-cyan-950/20 border border-cyan-900/60 rounded-sm space-y-2">
          <h4 className="text-xs font-semibold text-cyan-300 uppercase tracking-wider flex items-center space-x-1.5">
            <Shield className="h-3.5 w-3.5 text-cyan-400" />
            <span>Explainable Reasoning</span>
          </h4>
          <p className="text-xs text-vyuh-text-primary leading-relaxed">
            {edge.confidence_explanation}
          </p>
        </div>

        {/* Connected Reports Count */}
        <div className="p-3 bg-vyuh-surface border border-vyuh-border-hairline rounded-sm flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <FileSpreadsheet className="h-4 w-4 text-cyan-400" />
            <span className="text-xs text-vyuh-text-secondary">Supporting Reports</span>
          </div>
          <span className="text-xs font-mono font-semibold text-vyuh-text-primary">
            {edge.report_count}
          </span>
        </div>

        {/* Analyst Verification / Dismissal Controls */}
        <div className="space-y-2 pt-2 border-t border-vyuh-border-hairline">
          <h4 className="text-xs font-semibold text-vyuh-text-primary uppercase tracking-wider">
            Investigative Determination
          </h4>

          {!showDismissInput ? (
            <div className="flex space-x-2">
              <button
                disabled={isSubmitting || edge.analyst_reviewed_state === "confirmed"}
                onClick={() => handleReview("confirmed")}
                className="flex-1 py-1.5 px-3 bg-emerald-950/40 border border-emerald-800 hover:bg-emerald-900/40 text-emerald-300 text-xs rounded-xs flex items-center justify-center space-x-1.5 transition-colors disabled:opacity-50"
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                <span>Confirm Link</span>
              </button>
              <button
                disabled={isSubmitting || edge.is_dismissed}
                onClick={() => setShowDismissInput(true)}
                className="flex-1 py-1.5 px-3 bg-rose-950/40 border border-rose-800 hover:bg-rose-900/40 text-rose-300 text-xs rounded-xs flex items-center justify-center space-x-1.5 transition-colors disabled:opacity-50"
              >
                <XCircle className="h-3.5 w-3.5" />
                <span>Dismiss False Link</span>
              </button>
            </div>
          ) : (
            <div className="p-3 bg-vyuh-surface border border-rose-900/50 rounded-sm space-y-2.5">
              <div className="flex items-center space-x-1.5 text-rose-300 text-xs">
                <AlertCircle className="h-3.5 w-3.5" />
                <span>Provide Dismissal Rationale</span>
              </div>
              <textarea
                value={rationale}
                onChange={(e) => setRationale(e.target.value)}
                placeholder="Reason for dismissing this correlation..."
                className="w-full bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs p-2 text-xs text-vyuh-text-primary font-sans resize-none h-16"
              />
              <div className="flex space-x-2">
                <button
                  disabled={isSubmitting || !rationale.trim()}
                  onClick={() => handleReview("dismissed")}
                  className="flex-1 py-1.5 bg-rose-900/50 hover:bg-rose-900/70 border border-rose-700 text-rose-200 text-xs rounded-xs font-mono disabled:opacity-50"
                >
                  Confirm Dismissal
                </button>
                <button
                  onClick={() => setShowDismissInput(false)}
                  className="py-1.5 px-3 bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-secondary text-xs rounded-xs"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

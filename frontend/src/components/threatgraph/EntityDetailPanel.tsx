"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  X,
  ShieldCheck,
  Share2,
  GitMerge,
  ExternalLink,
  Clock,
  Fingerprint,
  FileSpreadsheet,
  AlertTriangle,
  Search,
} from "lucide-react";
import { fetchEntityDetail, verifyEntity } from "@/lib/threatgraphApi";
import { RiskDossierPanel } from "@/components/risk/RiskDossierPanel";
import { GraphEntityDetailResponse, GraphNode } from "@/types/threatgraph";

interface EntityDetailPanelProps {
  node: GraphNode;
  onClose: () => void;
  onExpand: (node: GraphNode) => void;
  onOpenMergeModal: (node: GraphNode) => void;
  onOpenPathModal: (node: GraphNode) => void;
  onEntityUpdated?: () => void;
}

export function EntityDetailPanel({
  node,
  onClose,
  onExpand,
  onOpenMergeModal,
  onOpenPathModal,
  onEntityUpdated,
}: EntityDetailPanelProps) {
  const [detail, setDetail] = useState<GraphEntityDetailResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isVerifying, setIsVerifying] = useState(false);
  const [notesInput, setNotesInput] = useState("");
  const [showVerifyMenu, setShowVerifyMenu] = useState(false);

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);

    fetchEntityDetail(node.id)
      .then((data) => {
        if (isMounted) {
          setDetail(data);
          setNotesInput(data.analyst_notes || "");
          setIsLoading(false);
        }
      })
      .catch(() => {
        if (isMounted) setIsLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [node.id]);

  const handleUpdateVerification = async (newStatus: string) => {
    try {
      setIsVerifying(true);
      await verifyEntity(node.id, newStatus, notesInput);
      const refreshed = await fetchEntityDetail(node.id);
      setDetail(refreshed);
      setShowVerifyMenu(false);
      if (onEntityUpdated) onEntityUpdated();
    } catch {
      // Handled gracefully
    } finally {
      setIsVerifying(false);
    }
  };

  return (
    <div className="w-full md:w-96 bg-vyuh-elevated border-l border-vyuh-border-hairline flex flex-col h-full overflow-y-auto">
      {/* Header */}
      <div className="p-4 border-b border-vyuh-border-hairline flex items-center justify-between sticky top-0 bg-vyuh-elevated/95 backdrop-blur-xs z-10">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 rounded-xs bg-vyuh-surface border border-vyuh-border-hairline text-cyan-400">
              {node.entity_type}
            </span>
            <span className="text-xs font-mono text-vyuh-text-muted">
              {node.entity_reference}
            </span>
          </div>
          <h3 className="text-sm font-semibold text-vyuh-text-primary mt-1 break-all">
            {node.safe_label}
          </h3>
        </div>
        <button
          onClick={onClose}
          className="p-1 text-vyuh-text-secondary hover:text-vyuh-text-primary rounded-xs hover:bg-vyuh-surface"
          aria-label="Close Inspector"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Main Content */}
      <div className="p-4 space-y-5 flex-1">
        {/* Verification Status */}
        <div className="p-3 bg-vyuh-surface border border-vyuh-border-hairline rounded-sm">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-vyuh-text-secondary">Verification Status</span>
            <span
              className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded-xs border ${
                node.verification_status === "analyst_verified"
                  ? "bg-emerald-950/40 border-emerald-800 text-emerald-400"
                  : node.verification_status === "false_positive"
                  ? "bg-rose-950/40 border-rose-800 text-rose-400"
                  : "bg-vyuh-surface border-vyuh-border-hairline text-vyuh-text-muted"
              }`}
            >
              {node.verification_status.replace(/_/g, " ")}
            </span>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => setShowVerifyMenu(!showVerifyMenu)}
              className="text-xs px-2.5 py-1 bg-vyuh-elevated border border-vyuh-border-hairline hover:border-cyan-500 text-cyan-400 rounded-xs flex items-center space-x-1"
            >
              <ShieldCheck className="h-3 w-3" />
              <span>Update Status</span>
            </button>
          </div>

          {showVerifyMenu && (
            <div className="mt-3 pt-3 border-t border-vyuh-border-subtle space-y-2">
              <textarea
                value={notesInput}
                onChange={(e) => setNotesInput(e.target.value)}
                placeholder="Optional investigative notes..."
                className="w-full bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs p-1.5 text-xs text-vyuh-text-primary font-sans resize-none h-14"
              />
              <div className="flex space-x-1.5">
                <button
                  disabled={isVerifying}
                  onClick={() => handleUpdateVerification("analyst_verified")}
                  className="flex-1 text-[11px] py-1 bg-emerald-900/40 hover:bg-emerald-900/60 border border-emerald-700 text-emerald-300 rounded-xs font-mono"
                >
                  Verify
                </button>
                <button
                  disabled={isVerifying}
                  onClick={() => handleUpdateVerification("unverified")}
                  className="flex-1 text-[11px] py-1 bg-vyuh-surface hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-vyuh-text-secondary rounded-xs font-mono"
                >
                  Reset
                </button>
                <button
                  disabled={isVerifying}
                  onClick={() => handleUpdateVerification("false_positive")}
                  className="flex-1 text-[11px] py-1 bg-rose-900/40 hover:bg-rose-900/60 border border-rose-700 text-rose-300 rounded-xs font-mono"
                >
                  False Positive
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Telemetry Metrics Grid */}
        <div className="grid grid-cols-2 gap-2">
          <div className="p-2.5 bg-vyuh-surface border border-vyuh-border-hairline rounded-sm">
            <span className="text-[10px] text-vyuh-text-muted uppercase tracking-wider block">
              Incident Reports
            </span>
            <span className="text-base font-semibold font-mono text-vyuh-text-primary">
              {node.report_count}
            </span>
          </div>
          <div className="p-2.5 bg-vyuh-surface border border-vyuh-border-hairline rounded-sm">
            <span className="text-[10px] text-vyuh-text-muted uppercase tracking-wider block">
              Observations
            </span>
            <span className="text-base font-semibold font-mono text-vyuh-text-primary">
              {node.degree}
            </span>
          </div>
        </div>

        {/* Primary Action Buttons */}
        <div className="space-y-1.5">
          <button
            onClick={() => onExpand(node)}
            className="w-full py-1.5 px-3 bg-cyan-950/40 border border-cyan-800 hover:bg-cyan-900/40 text-cyan-300 text-xs rounded-xs flex items-center justify-center space-x-2 transition-colors"
          >
            <Share2 className="h-3.5 w-3.5" />
            <span>Expand 1-Hop Neighborhood</span>
          </button>
          <div className="grid grid-cols-2 gap-1.5">
            <button
              onClick={() => onOpenPathModal(node)}
              className="py-1.5 px-2 bg-vyuh-surface border border-vyuh-border-hairline hover:bg-vyuh-surface-hover text-vyuh-text-secondary text-xs rounded-xs flex items-center justify-center space-x-1.5 transition-colors"
            >
              <Search className="h-3.5 w-3.5" />
              <span>Find Path</span>
            </button>
            <button
              onClick={() => onOpenMergeModal(node)}
              className="py-1.5 px-2 bg-vyuh-surface border border-vyuh-border-hairline hover:bg-vyuh-surface-hover text-vyuh-text-secondary text-xs rounded-xs flex items-center justify-center space-x-1.5 transition-colors"
            >
              <GitMerge className="h-3.5 w-3.5" />
              <span>Merge Entity</span>
            </button>
          </div>
        </div>

        {/* Connected Incident Reports */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold text-vyuh-text-primary uppercase tracking-wider flex items-center space-x-1.5">
              <FileSpreadsheet className="h-3.5 w-3.5 text-cyan-400" />
              <span>Connected Incident Reports</span>
            </h4>
            <span className="text-[10px] font-mono text-vyuh-text-muted">
              {detail?.connected_incident_references.length || 0}
            </span>
          </div>

          {isLoading ? (
            <div className="p-3 bg-vyuh-surface rounded-sm text-xs text-vyuh-text-muted animate-pulse">
              Loading incident linkages…
            </div>
          ) : detail?.connected_incident_references && detail.connected_incident_references.length > 0 ? (
            <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1">
              {detail.connected_incident_references.map((refId) => (
                <div
                  key={refId}
                  className="p-2 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex items-center justify-between"
                >
                  <span className="text-xs font-mono text-cyan-400">{refId}</span>
                  <Link
                    href={`/analyst/reports`}
                    className="p-1 text-vyuh-text-muted hover:text-vyuh-text-primary"
                    title="Open Incident Detail in Triage Queue"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                  </Link>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-vyuh-text-muted italic p-2 bg-vyuh-surface rounded-xs">
              No directly connected incident reports.
            </p>
          )}
        </div>

        {/* Provenance & Observation Timeline */}
        <div className="space-y-2">
          <h4 className="text-xs font-semibold text-vyuh-text-primary uppercase tracking-wider flex items-center space-x-1.5">
            <Fingerprint className="h-3.5 w-3.5 text-cyan-400" />
            <span>Observation Provenance</span>
          </h4>

          {isLoading ? (
            <div className="p-3 bg-vyuh-surface rounded-sm text-xs text-vyuh-text-muted animate-pulse">
              Loading observation timeline…
            </div>
          ) : detail?.observations && detail.observations.length > 0 ? (
            <div className="space-y-2 max-h-52 overflow-y-auto pr-1">
              {detail.observations.map((obs) => (
                <div
                  key={obs.id}
                  className="p-2.5 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs space-y-1"
                >
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="font-mono text-cyan-400 uppercase">
                      {obs.source_type.replace(/_/g, " ")}
                    </span>
                    <span className="text-vyuh-text-muted flex items-center space-x-1 font-mono">
                      <Clock className="h-2.5 w-2.5" />
                      <span>{new Date(obs.observation_time).toLocaleDateString()}</span>
                    </span>
                  </div>
                  <div className="text-xs text-vyuh-text-secondary">
                    Field: <span className="font-mono text-vyuh-text-primary">{obs.source_field}</span>
                  </div>
                  {obs.extracted_context && (
                    <div className="text-[11px] text-vyuh-text-muted bg-vyuh-canvas/60 p-1.5 rounded-xs break-all font-mono">
                      {obs.extracted_context}
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-vyuh-text-muted italic p-2 bg-vyuh-surface rounded-xs">
              No individual observation records available.
            </p>
          )}
        </div>

        {/* Phase 8 Entity Risk Dossier */}
        <div className="pt-2">
          <RiskDossierPanel subjectType="entity" subjectId={node.id} compact />
        </div>
      </div>
    </div>
  );
}

"use client";

import React, { useState } from "react";
import { X, GitMerge, AlertTriangle, CheckCircle2 } from "lucide-react";
import { listEntities, mergeEntities } from "@/lib/threatgraphApi";
import { GraphEntityResponse, GraphNode } from "@/types/threatgraph";

interface MergeEntityModalProps {
  sourceNode: GraphNode;
  onClose: () => void;
  onMerged: (survivingNodeId: string) => void;
}

export function MergeEntityModal({
  sourceNode,
  onClose,
  onMerged,
}: MergeEntityModalProps) {
  const [targetId, setTargetId] = useState("");
  const [targetQuery, setTargetQuery] = useState("");
  const [candidates, setCandidates] = useState<GraphEntityResponse[]>([]);
  const [selectedCandidate, setSelectedCandidate] = useState<GraphEntityResponse | null>(null);
  const [rationale, setRationale] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearchCandidates = async () => {
    if (!targetQuery.trim()) return;
    try {
      setIsSearching(true);
      setError(null);
      const res = await listEntities({
        q: targetQuery.trim(),
        entity_type: sourceNode.entity_type,
        page_size: 5,
      });
      // Filter out the source node itself
      const filtered = res.items.filter((item) => item.id !== sourceNode.id);
      setCandidates(filtered);
    } catch (err: any) {
      setError(err?.message || "Failed to search candidate entities.");
    } finally {
      setIsSearching(false);
    }
  };

  const handleExecuteMerge = async () => {
    const finalTargetId = selectedCandidate?.id || targetId.trim();
    if (!finalTargetId) {
      setError("Please select or specify a target entity.");
      return;
    }
    if (rationale.trim().length < 10) {
      setError("Investigative rationale must be at least 10 characters.");
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);
      const res = await mergeEntities(sourceNode.id, finalTargetId, rationale.trim());
      onMerged(res.id);
      onClose();
    } catch (err: any) {
      setError(err?.message || "Failed to execute entity merge.");
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-xs p-4">
      <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-lg w-full overflow-hidden shadow-2xl flex flex-col">
        {/* Header */}
        <div className="p-4 border-b border-vyuh-border-hairline flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <GitMerge className="h-4 w-4 text-cyan-400" />
            <h3 className="text-sm font-semibold text-vyuh-text-primary">
              Canonical Entity Resolution & Merge
            </h3>
          </div>
          <button
            onClick={onClose}
            className="text-vyuh-text-secondary hover:text-vyuh-text-primary p-1 rounded-xs hover:bg-vyuh-surface"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4 text-xs">
          {/* Safeguard Warning Banner */}
          <div className="p-3 bg-amber-950/30 border border-amber-900/60 rounded-xs flex items-start space-x-2.5">
            <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
            <div className="text-amber-200/90 leading-relaxed">
              <span className="font-semibold text-amber-300">Transactional Safeguard:</span> Merging will reassign all observations and relationships from the source entity to the target. The source entity will be marked merged and an audit snapshot preserved.
            </div>
          </div>

          {/* Source Entity Info */}
          <div className="p-3 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs space-y-1">
            <span className="text-[10px] uppercase font-mono text-vyuh-text-muted">
              Source Entity (Will be Deactivated)
            </span>
            <div className="flex items-center justify-between">
              <span className="font-semibold text-vyuh-text-primary font-mono">
                {sourceNode.entity_reference}
              </span>
              <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 bg-vyuh-elevated text-cyan-400 rounded-xs">
                {sourceNode.entity_type}
              </span>
            </div>
            <p className="text-vyuh-text-secondary break-all">{sourceNode.safe_label}</p>
          </div>

          {/* Search Target Entity */}
          <div className="space-y-1.5">
            <label className="text-vyuh-text-secondary font-medium">
              Surviving Target Entity
            </label>
            <div className="flex space-x-2">
              <input
                type="text"
                value={targetQuery}
                onChange={(e) => setTargetQuery(e.target.value)}
                placeholder={`Search canonical ${sourceNode.entity_type}…`}
                className="flex-1 bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs px-2.5 py-1.5 text-vyuh-text-primary text-xs"
              />
              <button
                type="button"
                onClick={handleSearchCandidates}
                disabled={isSearching || !targetQuery.trim()}
                className="px-3 py-1.5 bg-vyuh-surface border border-vyuh-border-hairline hover:bg-vyuh-surface-hover text-cyan-400 rounded-xs font-mono disabled:opacity-50"
              >
                {isSearching ? "Searching…" : "Search"}
              </button>
            </div>

            {/* Candidate Results */}
            {candidates.length > 0 && (
              <div className="mt-2 space-y-1 border border-vyuh-border-subtle rounded-xs p-1.5 bg-vyuh-canvas">
                {candidates.map((cand) => (
                  <button
                    key={cand.id}
                    type="button"
                    onClick={() => {
                      setSelectedCandidate(cand);
                      setTargetId(cand.id);
                    }}
                    className={`w-full text-left p-2 rounded-xs flex items-center justify-between transition-colors ${
                      selectedCandidate?.id === cand.id
                        ? "bg-cyan-950/50 border border-cyan-800 text-cyan-300"
                        : "hover:bg-vyuh-surface text-vyuh-text-secondary"
                    }`}
                  >
                    <div>
                      <span className="font-mono text-[11px] font-semibold text-cyan-400 block">
                        {cand.entity_reference}
                      </span>
                      <span className="text-xs break-all">{cand.safe_display_value}</span>
                    </div>
                    {selectedCandidate?.id === cand.id && (
                      <CheckCircle2 className="h-4 w-4 text-cyan-400" />
                    )}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Rationale Input */}
          <div className="space-y-1.5">
            <label className="text-vyuh-text-secondary font-medium">
              Analyst Resolution Rationale (Required)
            </label>
            <textarea
              value={rationale}
              onChange={(e) => setRationale(e.target.value)}
              placeholder="State the investigative basis proving these observables represent the same entity…"
              className="w-full bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs p-2 text-xs text-vyuh-text-primary font-sans resize-none h-20"
            />
          </div>

          {error && (
            <div className="p-2.5 bg-rose-950/40 border border-rose-800 rounded-xs text-rose-300 text-xs">
              {error}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-vyuh-border-hairline flex items-center justify-end space-x-2 bg-vyuh-surface/40">
          <button
            onClick={onClose}
            className="px-3 py-1.5 text-xs text-vyuh-text-secondary hover:text-vyuh-text-primary rounded-xs border border-vyuh-border-hairline hover:bg-vyuh-surface"
          >
            Cancel
          </button>
          <button
            disabled={isSubmitting || !rationale.trim() || (!selectedCandidate && !targetId)}
            onClick={handleExecuteMerge}
            className="px-4 py-1.5 text-xs bg-cyan-700 hover:bg-cyan-600 text-white font-medium rounded-xs flex items-center space-x-1.5 disabled:opacity-50"
          >
            <GitMerge className="h-3.5 w-3.5" />
            <span>{isSubmitting ? "Merging…" : "Execute Merge"}</span>
          </button>
        </div>
      </div>
    </div>
  );
}

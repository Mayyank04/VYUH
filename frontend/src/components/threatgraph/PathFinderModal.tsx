"use client";

import React, { useState } from "react";
import { X, Search, Route, ArrowRight, ShieldCheck, AlertCircle } from "lucide-react";
import { findShortestPath } from "@/lib/threatgraphApi";
import { GraphNode, PathSearchResponse } from "@/types/threatgraph";

interface PathFinderModalProps {
  sourceNode: GraphNode;
  onClose: () => void;
  onFocusNode?: (nodeId: string) => void;
}

export function PathFinderModal({
  sourceNode,
  onClose,
}: PathFinderModalProps) {
  const [targetQuery, setTargetQuery] = useState("");
  const [maxDepth, setMaxDepth] = useState(4);
  const [isSearching, setIsSearching] = useState(false);
  const [pathResult, setPathResult] = useState<PathSearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSearchPath = async () => {
    if (!targetQuery.trim()) return;
    try {
      setIsSearching(true);
      setError(null);
      setPathResult(null);
      const res = await findShortestPath(sourceNode.id, targetQuery.trim(), maxDepth);
      setPathResult(res);
    } catch (err: any) {
      setError(err?.message || "No connecting path discovered between these observables.");
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-xs p-4">
      <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-xl w-full overflow-hidden shadow-2xl flex flex-col max-h-[85vh]">
        {/* Header */}
        <div className="p-4 border-b border-vyuh-border-hairline flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Route className="h-4 w-4 text-cyan-400" />
            <h3 className="text-sm font-semibold text-vyuh-text-primary">
              Explainable Path Search & Link Analysis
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
        <div className="p-4 space-y-4 text-xs overflow-y-auto flex-1">
          {/* Source Entity Info */}
          <div className="p-3 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex items-center justify-between">
            <div>
              <span className="text-[10px] font-mono text-vyuh-text-muted uppercase block">
                Source Entity
              </span>
              <span className="font-semibold text-cyan-400 font-mono">
                {sourceNode.entity_reference}
              </span>
              <p className="text-vyuh-text-secondary">{sourceNode.safe_label}</p>
            </div>
            <span className="text-[10px] uppercase font-mono px-2 py-0.5 bg-vyuh-elevated text-vyuh-text-muted border border-vyuh-border-hairline rounded-xs">
              {sourceNode.entity_type}
            </span>
          </div>

          {/* Target Query Input & Max Depth */}
          <div className="space-y-2">
            <label className="text-vyuh-text-secondary font-medium">
              Target Entity (UUID or Reference, e.g. ENT-2026-XXXXXX / VYUH-2026-XXXXXX)
            </label>
            <div className="flex space-x-2">
              <input
                type="text"
                value={targetQuery}
                onChange={(e) => setTargetQuery(e.target.value)}
                placeholder="Enter target entity reference or ID…"
                className="flex-1 bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs px-2.5 py-1.5 text-vyuh-text-primary text-xs font-mono"
              />
              <select
                value={maxDepth}
                onChange={(e) => setMaxDepth(Number(e.target.value))}
                className="bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs px-2 py-1.5 text-xs text-vyuh-text-secondary"
              >
                <option value={2}>Max 2 Hops</option>
                <option value={3}>Max 3 Hops</option>
                <option value={4}>Max 4 Hops</option>
                <option value={5}>Max 5 Hops</option>
              </select>
              <button
                type="button"
                onClick={handleSearchPath}
                disabled={isSearching || !targetQuery.trim()}
                className="px-3.5 py-1.5 bg-cyan-950/40 border border-cyan-800 hover:bg-cyan-900/40 text-cyan-300 rounded-xs font-mono flex items-center space-x-1.5 disabled:opacity-50"
              >
                <Search className="h-3 w-3" />
                <span>{isSearching ? "Searching…" : "Find Path"}</span>
              </button>
            </div>
          </div>

          {error && (
            <div className="p-3 bg-rose-950/40 border border-rose-800 rounded-xs text-rose-300 text-xs flex items-center space-x-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Path Finding Result */}
          {pathResult && (
            <div className="space-y-3 pt-2">
              <div className="p-3 bg-cyan-950/20 border border-cyan-900/60 rounded-xs space-y-2">
                <div className="flex items-center space-x-2 text-cyan-300">
                  <ShieldCheck className="h-4 w-4" />
                  <span className="font-semibold text-xs uppercase tracking-wider">
                    Path of Length {pathResult.path_length} Discovered
                  </span>
                </div>
                <p className="text-xs text-vyuh-text-primary leading-relaxed">
                  {pathResult.explanation}
                </p>
              </div>

              {/* Step-by-Step Chain Representation */}
              <div className="space-y-1.5 border border-vyuh-border-hairline rounded-xs p-3 bg-vyuh-surface">
                <span className="text-[10px] uppercase font-mono text-vyuh-text-muted block mb-2">
                  Traversal Sequence
                </span>
                <div className="flex flex-wrap items-center gap-1.5">
                  {pathResult.nodes.map((n, idx) => (
                    <React.Fragment key={n.id}>
                      <span className="px-2 py-1 bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs font-mono text-[11px] text-cyan-400">
                        {n.safe_label}
                      </span>
                      {idx < pathResult.nodes.length - 1 && (
                        <ArrowRight className="h-3 w-3 text-vyuh-text-muted" />
                      )}
                    </React.Fragment>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-3 border-t border-vyuh-border-hairline flex items-center justify-end bg-vyuh-surface/40">
          <button
            onClick={onClose}
            className="px-3 py-1.5 text-xs text-vyuh-text-secondary hover:text-vyuh-text-primary rounded-xs border border-vyuh-border-hairline hover:bg-vyuh-surface"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

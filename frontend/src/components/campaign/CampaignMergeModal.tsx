"use client";

import React, { useState } from "react";
import { GitMerge, X } from "lucide-react";
import { CampaignDetail, CampaignSummary } from "@/types/campaign";

interface CampaignMergeModalProps {
  sourceCampaign: CampaignDetail;
  availableCampaigns: CampaignSummary[];
  onClose: () => void;
  onMergeSuccess: () => Promise<void>;
  onMerge: (
    sourceId: string,
    targetId: string,
    rationale: string
  ) => Promise<any>;
}

export function CampaignMergeModal({
  sourceCampaign,
  availableCampaigns,
  onClose,
  onMergeSuccess,
  onMerge,
}: CampaignMergeModalProps) {
  const [targetId, setTargetId] = useState("");
  const [rationale, setRationale] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const candidates = availableCampaigns.filter((c) => c.id !== sourceCampaign.id);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetId) {
      setError("Please select a surviving target campaign cluster.");
      return;
    }
    if (rationale.trim().length < 4) {
      setError("Please provide a thorough justification for merging (min 4 characters).");
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);
      await onMerge(sourceCampaign.id, targetId, rationale.trim());
      await onMergeSuccess();
      onClose();
    } catch (err: any) {
      setError(err?.message || "Failed to merge campaign clusters.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-xs p-4">
      <div className="w-full max-w-lg bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="px-5 py-4 border-b border-vyuh-border-hairline flex items-center justify-between bg-vyuh-surface">
          <div className="flex items-center space-x-2.5">
            <div className="p-1.5 rounded-xs bg-indigo-950/40 text-indigo-400 border border-indigo-800">
              <GitMerge className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-vyuh-text-primary">
                Merge Campaign Clusters
              </h2>
              <p className="text-[11px] font-mono text-vyuh-text-code">
                Subsume {sourceCampaign.campaign_reference} into Survivor
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-xs hover:bg-vyuh-elevated text-vyuh-text-muted hover:text-vyuh-text-primary transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-5 space-y-4">
          <div>
            <label className="block text-xs font-medium text-vyuh-text-primary mb-1">
              Select Surviving Target Cluster <span className="text-rose-400">*</span>
            </label>
            <select
              required
              value={targetId}
              onChange={(e) => setTargetId(e.target.value)}
              className="w-full px-3 py-1.5 text-xs bg-vyuh-surface border border-vyuh-border-hairline rounded-xs text-vyuh-text-primary focus:outline-hidden focus:border-vyuh-accent transition-colors font-mono"
            >
              <option value="">-- Choose Target Campaign --</option>
              {candidates.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.campaign_reference} — {c.name} ({c.status})
                </option>
              ))}
            </select>
          </div>

          <div className="p-3 bg-amber-950/20 border border-amber-800/40 rounded-xs text-[11px] text-amber-300">
            <strong>Warning:</strong> Subsuming {sourceCampaign.campaign_reference} will transfer all member incidents and entities to the target cluster. {sourceCampaign.campaign_reference} will be marked as ARCHIVED.
          </div>

          <div>
            <label className="block text-xs font-medium text-vyuh-text-primary mb-1">
              Merge Rationale <span className="text-rose-400">*</span>
            </label>
            <textarea
              required
              rows={3}
              value={rationale}
              onChange={(e) => setRationale(e.target.value)}
              placeholder="State corroborating infrastructure, technical pivot, or telemetry connecting these clusters..."
              className="w-full px-3 py-2 text-xs bg-vyuh-surface border border-vyuh-border-hairline rounded-xs text-vyuh-text-primary placeholder:text-vyuh-text-muted focus:outline-hidden focus:border-vyuh-accent transition-colors font-mono"
            />
          </div>

          {error && (
            <div className="p-2.5 bg-rose-950/30 border border-rose-800/50 rounded-xs text-xs text-rose-300">
              {error}
            </div>
          )}

          <div className="pt-2 flex items-center justify-end space-x-2.5">
            <button
              type="button"
              onClick={onClose}
              disabled={isSubmitting}
              className="px-3 py-1.5 text-xs bg-vyuh-surface border border-vyuh-border-hairline hover:bg-vyuh-elevated rounded-xs text-vyuh-text-secondary transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="px-4 py-1.5 text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white rounded-xs transition-colors disabled:opacity-50"
            >
              {isSubmitting ? "Merging..." : "Confirm Merge"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

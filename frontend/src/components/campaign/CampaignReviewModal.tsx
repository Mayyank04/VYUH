"use client";

import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert, X } from "lucide-react";
import { CampaignStatus, CampaignSummary } from "@/types/campaign";

interface CampaignReviewModalProps {
  campaign: CampaignSummary;
  targetStatus: CampaignStatus;
  onClose: () => void;
  onConfirm: (status: CampaignStatus, rationale: string) => Promise<void>;
}

export function CampaignReviewModal({
  campaign,
  targetStatus,
  onClose,
  onConfirm,
}: CampaignReviewModalProps) {
  const [rationale, setRationale] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isConfirmation = targetStatus === "confirmed";
  const isRejection = targetStatus === "rejected";
  const isMonitoring = targetStatus === "monitoring";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (rationale.trim().length < 4) {
      setError("Please provide a thorough justification for this review action (min 4 characters).");
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);
      await onConfirm(targetStatus, rationale.trim());
      onClose();
    } catch (err: any) {
      setError(err?.message || "Failed to submit campaign review.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-xs p-4">
      <div className="w-full max-w-lg bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Header */}
        <div className="px-5 py-4 border-b border-vyuh-border-hairline flex items-center justify-between bg-vyuh-surface">
          <div className="flex items-center space-x-2.5">
            <div
              className={`p-1.5 rounded-xs ${
                isConfirmation
                  ? "bg-emerald-950/40 text-emerald-400 border border-emerald-800"
                  : isRejection
                  ? "bg-rose-950/40 text-rose-400 border border-rose-800"
                  : "bg-amber-950/40 text-amber-400 border border-amber-800"
              }`}
            >
              {isConfirmation ? (
                <CheckCircle2 className="h-4 w-4" />
              ) : isRejection ? (
                <AlertTriangle className="h-4 w-4" />
              ) : (
                <ShieldAlert className="h-4 w-4" />
              )}
            </div>
            <div>
              <h2 className="text-sm font-semibold text-vyuh-text-primary">
                {isConfirmation
                  ? "Confirm Campaign Cluster"
                  : isRejection
                  ? "Reject Campaign Candidate"
                  : "Set Cluster to Monitoring"}
              </h2>
              <p className="text-[11px] font-mono text-vyuh-text-code">
                {campaign.campaign_reference}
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

        {/* Content & Form */}
        <form onSubmit={handleSubmit} className="p-5 space-y-4">
          <div className="p-3 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs text-xs space-y-1.5">
            <div className="flex justify-between">
              <span className="text-vyuh-text-secondary">Cluster Title:</span>
              <span className="font-semibold text-vyuh-text-primary">{campaign.name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-vyuh-text-secondary">Connected Incidents:</span>
              <span className="font-mono text-vyuh-text-primary">{campaign.incident_count} reports</span>
            </div>
            <div className="flex justify-between">
              <span className="text-vyuh-text-secondary">Primary Signal:</span>
              <span className="font-mono text-cyan-400">{campaign.primary_signal_type}</span>
            </div>
          </div>

          {/* Legal / Attribution Safeguard Banner */}
          <div className="p-2.5 bg-cyan-950/20 border border-cyan-800/40 rounded-xs text-[11px] text-cyan-300">
            <strong>Investigative Safeguard:</strong> Confirmation signifies an analyst-validated threat infrastructure grouping. It does not constitute legal attribution, identity verification, or proof of perpetrator culpability.
          </div>

          <div>
            <label className="block text-xs font-medium text-vyuh-text-primary mb-1.5">
              Analyst Review Rationale <span className="text-rose-400">*</span>
            </label>
            <textarea
              required
              rows={4}
              value={rationale}
              onChange={(e) => setRationale(e.target.value)}
              placeholder={
                isConfirmation
                  ? "Describe corroborating signals, infrastructure overlap, and investigative basis for confirming this cluster..."
                  : isRejection
                  ? "Detail reason for rejection (e.g. coincidence, generic infrastructure false positive, lack of distinct link)..."
                  : "State monitoring objectives and thresholds for new incident inclusion..."
              }
              className="w-full px-3 py-2 text-xs bg-vyuh-surface border border-vyuh-border-hairline rounded-xs text-vyuh-text-primary placeholder:text-vyuh-text-muted focus:outline-hidden focus:border-vyuh-accent transition-colors font-mono"
            />
            <p className="text-[11px] text-vyuh-text-muted mt-1">
              Rationale will be permanently preserved in the immutable audit log.
            </p>
          </div>

          {error && (
            <div className="p-2.5 bg-rose-950/30 border border-rose-800/50 rounded-xs text-xs text-rose-300">
              {error}
            </div>
          )}

          {/* Actions */}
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
              className={`px-4 py-1.5 text-xs font-semibold rounded-xs transition-colors flex items-center space-x-1.5 ${
                isConfirmation
                  ? "bg-emerald-600 hover:bg-emerald-500 text-white"
                  : isRejection
                  ? "bg-rose-600 hover:bg-rose-500 text-white"
                  : "bg-amber-600 hover:bg-amber-500 text-white"
              } disabled:opacity-50`}
            >
              {isSubmitting ? (
                <span>Recording...</span>
              ) : (
                <span>
                  {isConfirmation
                    ? "Confirm Cluster"
                    : isRejection
                    ? "Reject Candidate"
                    : "Activate Monitoring"}
                </span>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

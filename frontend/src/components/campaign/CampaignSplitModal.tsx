"use client";

import React, { useState } from "react";
import { GitFork, X } from "lucide-react";
import { CampaignDetail } from "@/types/campaign";

interface CampaignSplitModalProps {
  campaign: CampaignDetail;
  onClose: () => void;
  onSplitSuccess: () => Promise<void>;
  onSplit: (
    sourceId: string,
    targetIncidentIds: string[],
    newName: string,
    rationale: string
  ) => Promise<any>;
}

export function CampaignSplitModal({
  campaign,
  onClose,
  onSplitSuccess,
  onSplit,
}: CampaignSplitModalProps) {
  const [selectedIncidentIds, setSelectedIncidentIds] = useState<string[]>([]);
  const [newName, setNewName] = useState(`Split Cluster: ${campaign.name}`);
  const [rationale, setRationale] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const activeIncidents = campaign.incident_memberships.filter(
    (m) => m.membership_status === "active"
  );

  const toggleIncident = (id: string) => {
    setSelectedIncidentIds((prev) =>
      prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedIncidentIds.length === 0) {
      setError("Please select at least 1 incident to split into the new cluster.");
      return;
    }
    if (selectedIncidentIds.length >= activeIncidents.length) {
      setError("Cannot split all incidents. At least 1 incident must remain in the parent cluster.");
      return;
    }
    if (rationale.trim().length < 4) {
      setError("Please provide a thorough justification for splitting this cluster (min 4 characters).");
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);
      await onSplit(campaign.id, selectedIncidentIds, newName.trim(), rationale.trim());
      await onSplitSuccess();
      onClose();
    } catch (err: any) {
      setError(err?.message || "Failed to split campaign cluster.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-xs p-4">
      <div className="w-full max-w-lg bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="px-5 py-4 border-b border-vyuh-border-hairline flex items-center justify-between bg-vyuh-surface">
          <div className="flex items-center space-x-2.5">
            <div className="p-1.5 rounded-xs bg-cyan-950/40 text-cyan-400 border border-cyan-800">
              <GitFork className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-vyuh-text-primary">
                Split Campaign Cluster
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

        <form onSubmit={handleSubmit} className="p-5 space-y-4">
          <div>
            <label className="block text-xs font-medium text-vyuh-text-primary mb-1">
              New Cluster Title <span className="text-rose-400">*</span>
            </label>
            <input
              type="text"
              required
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              className="w-full px-3 py-1.5 text-xs bg-vyuh-surface border border-vyuh-border-hairline rounded-xs text-vyuh-text-primary focus:outline-hidden focus:border-vyuh-accent transition-colors font-mono"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-vyuh-text-primary mb-1.5">
              Select Incidents to Move into New Cluster ({selectedIncidentIds.length} of {activeIncidents.length} selected)
            </label>
            <div className="max-h-40 overflow-y-auto border border-vyuh-border-hairline rounded-xs divide-y divide-vyuh-border-hairline bg-vyuh-surface">
              {activeIncidents.map((m) => (
                <label
                  key={m.incident_id}
                  className="flex items-center justify-between px-3 py-2 text-xs hover:bg-vyuh-elevated cursor-pointer"
                >
                  <div className="flex items-center space-x-2 truncate">
                    <input
                      type="checkbox"
                      checked={selectedIncidentIds.includes(m.incident_id)}
                      onChange={() => toggleIncident(m.incident_id)}
                      className="rounded-xs border-vyuh-border-hairline text-vyuh-accent focus:ring-0"
                    />
                    <span className="font-mono text-vyuh-text-primary font-semibold">
                      {m.incident_reference || m.incident_id}
                    </span>
                    <span className="text-vyuh-text-secondary text-[11px] truncate">
                      {m.title || m.category}
                    </span>
                  </div>
                  <span className="text-[10px] font-mono text-cyan-400 uppercase">
                    {m.category?.replace(/_/g, " ")}
                  </span>
                </label>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-vyuh-text-primary mb-1">
              Split Rationale <span className="text-rose-400">*</span>
            </label>
            <textarea
              required
              rows={3}
              value={rationale}
              onChange={(e) => setRationale(e.target.value)}
              placeholder="Explain why these incidents belong to an independent cluster..."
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
              className="px-4 py-1.5 text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white rounded-xs transition-colors disabled:opacity-50"
            >
              {isSubmitting ? "Splitting..." : "Confirm Split"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

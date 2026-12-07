"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, Lock, Settings, Trash2 } from "lucide-react";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import {
  fetchIntelProviders,
  invalidateIntelCache,
  toggleIntelProvider,
} from "@/lib/intelligenceApi";
import type { ProviderStatus } from "@/types/intelligence";

export default function IntelligenceProviderSettingsPage() {
  const [providers, setProviders] = useState<ProviderStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadProviders = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchIntelProviders();
      setProviders(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProviders();
  }, [loadProviders]);

  const handleToggle = async (p: ProviderStatus) => {
    setError(null);
    setMessage(null);
    try {
      await toggleIntelProvider(p.provider_id, !p.is_enabled);
      await loadProviders();
      setMessage(
        `${p.provider_name} ${!p.is_enabled ? "enabled" : "disabled"} locally.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update provider.");
    }
  };

  const handleClearCache = async (providerId?: string) => {
    setError(null);
    setMessage(null);
    try {
      const res = await invalidateIntelCache(providerId);
      setMessage(`Cleared ${res.entries_removed} local cache entry(ies).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to clear cache.");
    }
  };

  return (
    <ProtectedRoute requiredRole="analyst">
      <ApplicationShell>
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-vyuh-border-hairline pb-4">
            <div>
              <Link
                href="/analyst/intelligence"
                className="inline-flex items-center gap-1 text-xs font-mono text-cyan-400 hover:underline mb-2"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                Back to Intelligence Desk
              </Link>
              <h1 className="text-xl font-semibold text-vyuh-text-primary flex items-center gap-2">
                <Settings className="w-5 h-5 text-cyan-400" />
                External Intelligence Provider Settings
              </h1>
              <p className="text-xs text-vyuh-text-secondary mt-0.5">
                Configure opt-in community threat feeds. API keys are read strictly from backend environment variables and never exposed here.
              </p>
            </div>

            <button
              type="button"
              onClick={() => handleClearCache()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-vyuh-surface hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-vyuh-text-primary rounded-xs"
            >
              <Trash2 className="w-3.5 h-3.5 text-amber-400" />
              Clear All Local Cache
            </button>
          </div>

          {message && (
            <div className="p-3 bg-emerald-950/60 border border-emerald-900 text-xs text-emerald-400 rounded-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4" />
              {message}
            </div>
          )}
          {error && (
            <div className="p-3 bg-red-950/60 border border-red-900 text-xs text-red-400 rounded-xs">
              {error}
            </div>
          )}

          {loading ? (
            <div className="p-6 text-xs font-mono text-vyuh-text-muted">
              Loading provider configuration...
            </div>
          ) : (
            <div className="space-y-4">
              {providers.map((p) => (
                <div
                  key={p.provider_id}
                  className="bg-vyuh-surface border border-vyuh-border-hairline rounded-xs p-4 space-y-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-vyuh-text-primary">
                          {p.provider_name}
                        </span>
                        <span className="text-[10px] font-mono px-1.5 py-0.5 bg-vyuh-elevated border border-vyuh-border-hairline text-cyan-400 rounded-xs">
                          {p.api_version}
                        </span>
                        <span
                          className={`text-[10px] font-mono uppercase px-1.5 py-0.5 rounded-xs border ${
                            p.is_configured
                              ? "text-emerald-400 bg-emerald-950 border-emerald-900"
                              : "text-vyuh-severity-info bg-vyuh-severity-info-bg border-vyuh-severity-info-border"
                          }`}
                        >
                          {p.is_configured ? "KEY CONFIGURED" : "NOT CONFIGURED"}
                        </span>
                      </div>
                      <div className="text-[11px] font-mono text-vyuh-text-muted mt-1">
                        Supported: {p.supported_indicator_types.join(", ")} · Cache TTL:{" "}
                        {Math.round(p.cache_ttl_seconds / 3600)}h
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={!p.is_configured}
                        onClick={() => handleToggle(p)}
                        className={`px-3 py-1.5 text-xs font-mono uppercase rounded-xs border transition-colors disabled:opacity-40 disabled:cursor-not-allowed ${
                          p.is_enabled
                            ? "bg-emerald-950 border-emerald-800 text-emerald-300 hover:bg-emerald-900"
                            : "bg-vyuh-elevated border-vyuh-border-hairline text-vyuh-text-secondary hover:text-vyuh-text-primary"
                        }`}
                      >
                        {p.is_enabled ? "Enabled" : "Disabled"}
                      </button>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs text-vyuh-text-secondary bg-vyuh-canvas/50 p-3 rounded-xs border border-vyuh-border-subtle">
                    <div>
                      <div className="font-mono text-[10px] uppercase text-vyuh-text-muted">
                        Free Tier & Rate Limits
                      </div>
                      <p className="mt-0.5">{p.free_tier_summary}</p>
                      <p className="mt-0.5 text-[11px] text-vyuh-text-muted">{p.rate_limit_summary}</p>
                    </div>
                    <div>
                      <div className="font-mono text-[10px] uppercase text-vyuh-text-muted flex items-center gap-1">
                        <Lock className="w-3 h-3" /> Privacy Disclosure & Attribution
                      </div>
                      <p className="mt-0.5">{p.privacy_disclosure}</p>
                      <p className="mt-0.5 text-[11px] text-vyuh-text-muted">{p.attribution_notice}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  Globe,
  Lock,
  RefreshCw,
  Search,
  Settings,
  ShieldAlert,
} from "lucide-react";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import {
  executeIntelLookup,
  fetchIntelLookups,
  fetchIntelProviders,
  fetchIntelTelemetry,
  previewIndicatorPrivacy,
  reviewIntelLookup,
} from "@/lib/intelligenceApi";
import type {
  IntelIndicatorType,
  IntelLookupItem,
  IntelTelemetry,
  PrivacyPreviewResponse,
  ProviderStatus,
} from "@/types/intelligence";

function verdictBadgeClasses(verdict: string): string {
  switch (verdict) {
    case "malicious":
      return "text-red-400 bg-red-950 border-red-900";
    case "suspicious":
      return "text-orange-400 bg-orange-950 border-orange-900";
    case "benign_or_no_threat_found":
      return "text-emerald-400 bg-emerald-950 border-emerald-900";
    case "unavailable":
      return "text-amber-400 bg-amber-950 border-amber-900";
    default:
      return "text-vyuh-severity-info bg-vyuh-severity-info-bg border-vyuh-severity-info-border";
  }
}

export default function AnalystIntelligencePage() {
  const [telemetry, setTelemetry] = useState<IntelTelemetry | null>(null);
  const [providers, setProviders] = useState<ProviderStatus[]>([]);
  const [lookups, setLookups] = useState<IntelLookupItem[]>([]);
  const [selectedLookup, setSelectedLookup] = useState<IntelLookupItem | null>(null);
  const [loading, setLoading] = useState(true);

  // Lookup Form State
  const [indicatorType, setIndicatorType] = useState<IntelIndicatorType>("url");
  const [rawValue, setRawValue] = useState("");
  const [preview, setPreview] = useState<PrivacyPreviewResponse | null>(null);
  const [selectedProviders, setSelectedProviders] = useState<string[]>([]);
  const [consentChecked, setConsentChecked] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [lookupError, setLookupError] = useState<string | null>(null);

  // Review State
  const [reviewRationale, setReviewRationale] = useState("");
  const [reviewError, setReviewError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [tel, provs, lk] = await Promise.all([
        fetchIntelTelemetry(),
        fetchIntelProviders(),
        fetchIntelLookups(1, 20),
      ]);
      setTelemetry(tel);
      setProviders(provs);
      setLookups(lk.items);
      if (lk.items.length > 0 && !selectedLookup) {
        setSelectedLookup(lk.items[0]);
      }
    } finally {
      setLoading(false);
    }
  }, [selectedLookup]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handlePreview = async (e: React.FormEvent) => {
    e.preventDefault();
    setLookupError(null);
    setPreview(null);
    setConsentChecked(false);
    if (!rawValue.trim()) return;
    try {
      const res = await previewIndicatorPrivacy(indicatorType, rawValue.trim());
      setPreview(res);
      // Pre-select enabled configured providers supporting this type
      const eligible = providers
        .filter(
          (p) =>
            p.status === "configured" &&
            p.supported_indicator_types.includes(indicatorType)
        )
        .map((p) => p.provider_id);
      setSelectedProviders(eligible);
    } catch (err) {
      setLookupError(err instanceof Error ? err.message : "Privacy preview failed.");
    }
  };

  const handleExecuteLookup = async () => {
    if (!preview || !preview.is_allowed) return;
    setSubmitting(true);
    setLookupError(null);
    try {
      const result = await executeIntelLookup({
        indicator_type: indicatorType,
        raw_value: rawValue.trim(),
        provider_ids: selectedProviders,
        consent_confirmed: consentChecked,
        confirmed_sanitized_indicator: preview.was_transformed
          ? preview.sanitized_indicator
          : undefined,
      });
      setSelectedLookup(result);
      setLookups((prev) => [result, ...prev]);
      setPreview(null);
      setConsentChecked(false);
      setRawValue("");
      const tel = await fetchIntelTelemetry();
      setTelemetry(tel);
    } catch (err) {
      setLookupError(err instanceof Error ? err.message : "External lookup failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleReview = async (
    action: "acknowledge" | "relevant" | "irrelevant" | "dispute" | "dismiss"
  ) => {
    if (!selectedLookup) return;
    setReviewError(null);
    try {
      const updated = await reviewIntelLookup(selectedLookup.id, action, reviewRationale);
      setSelectedLookup(updated);
      setLookups((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setReviewRationale("");
    } catch (err) {
      setReviewError(err instanceof Error ? err.message : "Review submission failed.");
    }
  };

  const toggleProviderChoice = (pid: string) => {
    setSelectedProviders((prev) =>
      prev.includes(pid) ? prev.filter((id) => id !== pid) : [...prev, pid]
    );
  };

  return (
    <ProtectedRoute requiredRole="analyst">
      <ApplicationShell>
        <div className="space-y-6">
          {/* Header */}
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-vyuh-border-hairline pb-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 uppercase tracking-wider">
                <Globe className="w-4 h-4" />
                <span>Phase 9 · Opt-In External Threat Intelligence</span>
              </div>
              <h1 className="text-xl font-semibold text-vyuh-text-primary mt-1">
                External Intelligence Enrichment Desk
              </h1>
              <p className="text-xs text-vyuh-text-secondary mt-0.5">
                Privacy-gated, manual-consent enrichment from allowlisted community feeds. Disabled by default.
              </p>
            </div>

            <Link
              href="/settings/intelligence"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-vyuh-surface hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-vyuh-text-primary rounded-xs"
            >
              <Settings className="w-3.5 h-3.5 text-cyan-400" />
              Provider Settings
            </Link>
          </div>

          {/* Authentic Telemetry Strip */}
          {telemetry && (
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Global Opt-In State
                </div>
                <div
                  className={`text-sm font-mono font-bold mt-1 ${
                    telemetry.globally_enabled ? "text-emerald-400" : "text-amber-400"
                  }`}
                >
                  {telemetry.globally_enabled ? "ENABLED (OPT-IN)" : "DISABLED (LOCAL-ONLY)"}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Configured Providers
                </div>
                <div className="text-lg font-mono font-bold text-vyuh-text-primary mt-1">
                  {telemetry.providers_configured} / {telemetry.providers_total}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Enabled Providers
                </div>
                <div className="text-lg font-mono font-bold text-cyan-400 mt-1">
                  {telemetry.providers_enabled}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Recorded Lookups
                </div>
                <div className="text-lg font-mono font-bold text-vyuh-text-primary mt-1">
                  {telemetry.total_lookups}
                </div>
              </div>
              <div className="bg-vyuh-surface border border-vyuh-border-hairline p-3 rounded-xs">
                <div className="text-[10px] font-mono uppercase text-vyuh-text-muted">
                  Cache Hit Rate
                </div>
                <div className="text-lg font-mono font-bold text-vyuh-text-primary mt-1">
                  {telemetry.cache_hit_rate}%
                </div>
              </div>
            </div>
          )}

          {/* Privacy-Gated Lookup Form */}
          <div className="bg-vyuh-surface border border-vyuh-border-hairline rounded-xs p-4 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-vyuh-text-primary flex items-center gap-2">
                <Lock className="w-3.5 h-3.5 text-cyan-400" />
                Step 1: Validate Indicator Privacy (Local Only)
              </h2>
              <span className="text-[11px] font-mono text-vyuh-text-muted">
                No data leaves VYUH until Step 2 consent
              </span>
            </div>

            <form onSubmit={handlePreview} className="grid grid-cols-1 md:grid-cols-12 gap-3">
              <div className="md:col-span-3">
                <select
                  aria-label="Indicator Type"
                  value={indicatorType}
                  onChange={(e) => {
                    setIndicatorType(e.target.value as IntelIndicatorType);
                    setPreview(null);
                  }}
                  className="w-full bg-vyuh-elevated border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-3 py-2 rounded-xs font-mono"
                >
                  <option value="url">URL (http/https)</option>
                  <option value="domain">Domain</option>
                  <option value="ipv4">IPv4 Address</option>
                  <option value="ipv6">IPv6 Address</option>
                  <option value="sha256">SHA-256 Hash</option>
                  <option value="sha1">SHA-1 Hash</option>
                  <option value="md5">MD5 Hash</option>
                </select>
              </div>
              <div className="md:col-span-7">
                <input
                  type="text"
                  value={rawValue}
                  onChange={(e) => {
                    setRawValue(e.target.value);
                    setPreview(null);
                  }}
                  placeholder="Enter public indicator (e.g. https://suspicious-domain.xyz/login or 198.51.100.42)"
                  className="w-full bg-vyuh-elevated border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-3 py-2 rounded-xs font-mono"
                />
              </div>
              <div className="md:col-span-2">
                <button
                  type="submit"
                  className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 text-xs font-medium bg-vyuh-elevated hover:bg-vyuh-surface-hover border border-vyuh-border-strong text-cyan-400 rounded-xs"
                >
                  <Search className="w-3.5 h-3.5" />
                  Check Privacy
                </button>
              </div>
            </form>

            {lookupError && (
              <div className="p-3 bg-red-950/60 border border-red-900 text-xs text-red-400 rounded-xs">
                {lookupError}
              </div>
            )}

            {/* Step 2: Privacy Preview & Explicit Consent Confirmation */}
            {preview && (
              <div className="p-4 bg-vyuh-elevated border border-vyuh-border-strong rounded-xs space-y-3">
                {!preview.is_allowed ? (
                  <div className="flex items-start gap-2 text-xs text-red-400">
                    <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                    <div>
                      <div className="font-semibold">Blocked by Privacy Policy</div>
                      <p className="mt-0.5">{preview.rejection_reason}</p>
                    </div>
                  </div>
                ) : (
                  <>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="text-xs font-semibold text-vyuh-text-primary">
                        Step 2: Explicit External Transmission Consent
                      </div>
                      <span className="text-[11px] font-mono text-cyan-400">
                        Defanged Target: {preview.sanitized_defanged}
                      </span>
                    </div>

                    {preview.was_transformed && (
                      <div className="p-2.5 bg-amber-950/50 border border-amber-900 rounded-xs text-xs text-amber-300 space-y-1">
                        <div className="font-semibold">Sensitive Parameters / Credentials Stripped</div>
                        <ul className="list-disc list-inside text-[11px]">
                          {preview.transformation_notes.map((n, i) => (
                            <li key={i}>{n}</li>
                          ))}
                        </ul>
                        <div className="font-mono text-[11px]">
                          Sanitized indicator to transmit: {preview.sanitized_defanged}
                        </div>
                      </div>
                    )}

                    {/* Provider Selection */}
                    <div>
                      <div className="text-[11px] font-mono text-vyuh-text-secondary mb-1.5">
                        Select Configured & Enabled Providers:
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {providers.map((p) => {
                          const supports = p.supported_indicator_types.includes(indicatorType);
                          const usable = p.status === "configured" && supports;
                          const checked = selectedProviders.includes(p.provider_id);
                          return (
                            <label
                              key={p.provider_id}
                              className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xs border text-xs ${
                                usable
                                  ? "bg-vyuh-surface border-vyuh-border-hairline text-vyuh-text-primary cursor-pointer"
                                  : "bg-vyuh-canvas/40 border-vyuh-border-subtle text-vyuh-text-muted opacity-60 cursor-not-allowed"
                              }`}
                            >
                              <input
                                type="checkbox"
                                disabled={!usable}
                                checked={checked}
                                onChange={() => toggleProviderChoice(p.provider_id)}
                              />
                              <span>{p.provider_name}</span>
                              <span className="text-[10px] font-mono uppercase">
                                [{!supports ? "unsupported" : p.status}]
                              </span>
                            </label>
                          );
                        })}
                      </div>
                    </div>

                    {/* Privacy Disclosure & Consent Checkbox */}
                    <div className="p-3 bg-vyuh-canvas/60 border border-vyuh-border-subtle rounded-xs text-[11px] text-vyuh-text-secondary space-y-2">
                      <p>
                        By confirming, you authorize VYUH to transmit{" "}
                        <span className="font-mono text-cyan-400">{preview.sanitized_defanged}</span>{" "}
                        to the selected external provider(s). External providers may log your query,
                        results may be incomplete or outdated, and external verdicts are not proof of
                        maliciousness or guilt.
                      </p>
                      <label className="flex items-center gap-2 text-xs text-vyuh-text-primary cursor-pointer">
                        <input
                          type="checkbox"
                          checked={consentChecked}
                          onChange={(e) => setConsentChecked(e.target.checked)}
                        />
                        <span>I confirm this external lookup and understand the privacy disclosure.</span>
                      </label>
                    </div>

                    <div className="flex justify-end">
                      <button
                        type="button"
                        disabled={
                          !consentChecked || selectedProviders.length === 0 || submitting
                        }
                        onClick={handleExecuteLookup}
                        className="inline-flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white rounded-xs disabled:opacity-50"
                      >
                        <RefreshCw className={`w-3.5 h-3.5 ${submitting ? "animate-spin" : ""}`} />
                        {submitting ? "Querying Providers..." : "Confirm & Execute Lookup"}
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>

          {/* Lookup History & Dossier Split View */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* History Queue */}
            <div className="lg:col-span-5 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs">
              <div className="px-4 py-3 bg-vyuh-elevated border-b border-vyuh-border-hairline text-xs font-semibold text-vyuh-text-primary">
                Recent External Lookups ({lookups.length})
              </div>
              <div className="divide-y divide-vyuh-border-subtle max-h-[540px] overflow-y-auto">
                {loading ? (
                  <div className="p-6 text-center text-xs font-mono text-vyuh-text-muted">
                    Loading intelligence history...
                  </div>
                ) : lookups.length === 0 ? (
                  <div className="p-6 text-center text-xs text-vyuh-text-secondary space-y-1">
                    <Database className="w-5 h-5 text-vyuh-text-muted mx-auto" />
                    <p>No external lookups executed yet.</p>
                  </div>
                ) : (
                  lookups.map((lk) => (
                    <button
                      key={lk.id}
                      type="button"
                      onClick={() => setSelectedLookup(lk)}
                      className={`w-full text-left p-3 transition-colors ${
                        selectedLookup?.id === lk.id
                          ? "bg-vyuh-surface-active border-l-2 border-l-cyan-400"
                          : "hover:bg-vyuh-surface-hover"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[11px] font-mono text-vyuh-text-muted">
                          {lk.lookup_reference} · {lk.indicator_type.toUpperCase()}
                        </span>
                        <span
                          className={`text-[10px] font-mono uppercase px-1.5 py-0.5 rounded-xs border ${verdictBadgeClasses(
                            lk.summary_verdict
                          )}`}
                        >
                          {lk.summary_verdict}
                        </span>
                      </div>
                      <div className="text-xs font-mono text-vyuh-text-primary truncate mt-1">
                        {lk.defanged_indicator}
                      </div>
                      {lk.has_disagreement && (
                        <div className="text-[10px] font-mono text-amber-400 mt-1">
                          Provider Disagreement Detected
                        </div>
                      )}
                    </button>
                  ))
                )}
              </div>
            </div>

            {/* Selected Lookup Dossier */}
            <div className="lg:col-span-7 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs p-4 space-y-4">
              {!selectedLookup ? (
                <div className="p-8 text-center text-xs text-vyuh-text-muted">
                  Select a lookup from the history queue to inspect provider results and provenance.
                </div>
              ) : (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-vyuh-border-subtle pb-3">
                    <div>
                      <div className="text-[11px] font-mono text-vyuh-text-muted">
                        {selectedLookup.lookup_reference} · {selectedLookup.indicator_type.toUpperCase()}
                      </div>
                      <div className="text-sm font-mono font-semibold text-vyuh-text-primary break-all mt-0.5">
                        {selectedLookup.defanged_indicator}
                      </div>
                    </div>
                    <span
                      className={`text-xs font-mono uppercase px-2 py-1 rounded-xs border ${verdictBadgeClasses(
                        selectedLookup.summary_verdict
                      )}`}
                    >
                      {selectedLookup.summary_verdict}
                    </span>
                  </div>

                  {selectedLookup.has_disagreement && selectedLookup.disagreement_explanation && (
                    <div className="p-3 bg-amber-950/50 border border-amber-900 rounded-xs text-xs text-amber-300 flex items-start gap-2">
                      <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                      <div>
                        <div className="font-semibold">Provider Disagreement</div>
                        <p className="mt-0.5">{selectedLookup.disagreement_explanation}</p>
                      </div>
                    </div>
                  )}

                  {/* Per-Provider Results */}
                  <div className="space-y-2.5">
                    {selectedLookup.results.map((r) => (
                      <div
                        key={r.id}
                        className="p-3 bg-vyuh-canvas/60 border border-vyuh-border-subtle rounded-xs space-y-2"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="text-xs font-semibold text-vyuh-text-primary">
                              {r.provider_name}
                            </span>
                            <span className="text-[10px] font-mono text-vyuh-text-muted">
                              {r.provider_version} · {r.cache_hit ? "CACHED" : r.data_freshness.toUpperCase()}
                            </span>
                          </div>
                          <span
                            className={`text-[10px] font-mono uppercase px-1.5 py-0.5 rounded-xs border ${verdictBadgeClasses(
                              r.verdict
                            )}`}
                          >
                            {r.verdict} ({(r.confidence * 100).toFixed(0)}%)
                          </span>
                        </div>
                        <div className="text-[11px] font-mono text-vyuh-text-secondary">
                          Raw: {r.provider_verdict_raw}
                          {r.report_count !== null && r.report_count !== undefined
                            ? ` · Reports: ${r.report_count}`
                            : ""}
                        </div>
                        {r.error_message && (
                          <div className="text-xs text-red-400">{r.error_message}</div>
                        )}
                        {r.tags.length > 0 && (
                          <div className="flex flex-wrap gap-1">
                            {r.tags.map((t) => (
                              <span
                                key={t}
                                className="text-[10px] font-mono px-1.5 py-0.5 bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-code rounded"
                              >
                                {t}
                              </span>
                            ))}
                          </div>
                        )}
                        <div className="text-[10px] text-vyuh-text-muted italic">
                          {r.limitations} {r.attribution}
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Separate Analyst Review Layer */}
                  <div className="pt-3 border-t border-vyuh-border-subtle space-y-2">
                    <div className="text-xs font-semibold text-vyuh-text-primary flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-cyan-400" />
                      Analyst Review & Annotation
                    </div>
                    {selectedLookup.review_action && (
                      <div className="p-2 bg-vyuh-elevated border border-vyuh-border-hairline rounded-xs text-xs">
                        <span className="font-mono uppercase text-cyan-400">
                          [{selectedLookup.review_action}]
                        </span>{" "}
                        <span className="text-vyuh-text-secondary">
                          {selectedLookup.review_rationale}
                        </span>
                      </div>
                    )}
                    <input
                      type="text"
                      value={reviewRationale}
                      onChange={(e) => setReviewRationale(e.target.value)}
                      placeholder="Analyst rationale (required >= 10 chars for Dispute / Irrelevant / Dismiss)..."
                      className="w-full bg-vyuh-elevated border border-vyuh-border-hairline text-xs text-vyuh-text-primary px-2.5 py-1.5 rounded-xs"
                    />
                    {reviewError && <div className="text-xs text-red-400">{reviewError}</div>}
                    <div className="flex flex-wrap gap-2">
                      {(["acknowledge", "relevant", "dispute", "dismiss"] as const).map((act) => (
                        <button
                          key={act}
                          type="button"
                          onClick={() => handleReview(act)}
                          className="px-2.5 py-1 text-xs font-mono uppercase bg-vyuh-elevated hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-vyuh-text-primary rounded-xs"
                        >
                          {act}
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

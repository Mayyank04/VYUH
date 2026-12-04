"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ApplicationShell } from "@/components/ApplicationShell";
import { useAuth } from "@/context/AuthContext";
import {
  deleteScanRecord,
  fetchScanDetail,
  fetchScanHistory,
  scanCombined,
  scanMessage,
  scanUrl,
} from "@/lib/scannerApi";
import {
  ConfidenceLevel,
  RiskLevel,
  ScanHistoryItem,
  ScanResult,
  ScanType,
  ScanVerdict,
} from "@/types/scanner";
import {
  AlertTriangle,
  Check,
  Copy,
  FileText,
  History,
  Info,
  Layers,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Trash2,
} from "lucide-react";

export default function ScannerPage() {
  const { isAuthenticated } = useAuth();

  // Mode and form state
  const [scanMode, setScanMode] = useState<ScanType>("url");
  const [urlInput, setUrlInput] = useState("");
  const [messageInput, setMessageInput] = useState("");
  const [senderInput, setSenderInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Scan result and history state
  const [currentResult, setCurrentResult] = useState<ScanResult | null>(null);
  const [historyItems, setHistoryItems] = useState<ScanHistoryItem[]>([]);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [copiedIndicatorId, setCopiedIndicatorId] = useState<string | null>(null);
  const [copiedRaw, setCopiedRaw] = useState(false);

  // Load history if authenticated
  const loadHistory = async () => {
    if (!isAuthenticated) return;
    try {
      setHistoryLoading(true);
      const res = await fetchScanHistory(1, 15);
      setHistoryItems(res.items);
      setHistoryTotal(res.total);
    } catch {
      // History fetch failure (non-blocking)
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    if (isAuthenticated) {
      loadHistory();
    }
  }, [isAuthenticated]);

  // Execute scan
  const handleExecuteScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setIsLoading(true);

    try {
      let result: ScanResult;
      if (scanMode === "url") {
        if (!urlInput.trim()) {
          throw new Error("Please provide a target URL to analyze.");
        }
        result = await scanUrl(urlInput.trim());
      } else if (scanMode === "message") {
        if (!messageInput.trim()) {
          throw new Error("Please paste message or email text to analyze.");
        }
        result = await scanMessage(messageInput.trim(), senderInput.trim() || undefined);
      } else {
        if (!messageInput.trim()) {
          throw new Error("Combined scan requires message text context.");
        }
        result = await scanCombined(
          messageInput.trim(),
          urlInput.trim() || undefined,
          senderInput.trim() || undefined
        );
      }

      setCurrentResult(result);
      if (isAuthenticated) {
        await loadHistory();
      }
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Analysis failed unexpectedly.");
    } finally {
      setIsLoading(false);
    }
  };

  // Sample pre-fills for rapid evaluation
  const setSample = (type: "sbi_phish" | "benign_url" | "sms_kyc" | "digital_arrest") => {
    setErrorMessage(null);
    if (type === "sbi_phish") {
      setScanMode("url");
      setUrlInput("hxxps://secure-sbi-kyc-verification[.]top/update?redirect=http://evil.com");
    } else if (type === "benign_url") {
      setScanMode("url");
      setUrlInput("https://www.onlinesbi.sbi/");
    } else if (type === "sms_kyc") {
      setScanMode("message");
      setMessageInput(
        "Dear customer, your SBI netbanking KYC has expired. Your account will be blocked within 24 hours. Click here to verify OTP: http://sbi-update.xyz and avoid suspension."
      );
      setSenderInput("+18885550199");
    } else if (type === "digital_arrest") {
      setScanMode("message");
      setMessageInput(
        "CYBER CRIME POLICE NOTICE: Arrest warrant issued for money laundering. Join video verification within 1 hour or CBI team will arrest you immediately."
      );
      setSenderInput("police-cyber@gmail.com");
    }
  };

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedIndicatorId(id);
    setTimeout(() => setCopiedIndicatorId(null), 2000);
  };

  const handleCopyRaw = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedRaw(true);
    setTimeout(() => setCopiedRaw(false), 2000);
  };

  const handleDeleteHistory = async (id: string) => {
    try {
      await deleteScanRecord(id);
      if (currentResult?.id === id) {
        setCurrentResult(null);
      }
      await loadHistory();
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to delete scan record.");
    }
  };

  const handleLoadHistoryDetail = async (id: string) => {
    try {
      setIsLoading(true);
      const res = await fetchScanDetail(id);
      setCurrentResult(res);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Could not load scan details.");
    } finally {
      setIsLoading(false);
    }
  };

  // Helper styling functions
  const getRiskBadge = (level: RiskLevel, verdict: ScanVerdict) => {
    const verdictLabel = verdict.replace(/_/g, " ").toUpperCase();
    if (level === "critical") {
      return (
        <span className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-sm text-xs font-mono font-bold bg-vyuh-verdict-critical/20 text-vyuh-verdict-critical border border-vyuh-verdict-critical/50">
          <ShieldAlert className="w-3.5 h-3.5" />
          <span>[CRITICAL] {verdictLabel}</span>
        </span>
      );
    }
    if (level === "high") {
      return (
        <span className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-sm text-xs font-mono font-bold bg-vyuh-verdict-high/20 text-vyuh-verdict-high border border-vyuh-verdict-high/50">
          <AlertTriangle className="w-3.5 h-3.5" />
          <span>[HIGH RISK] {verdictLabel}</span>
        </span>
      );
    }
    if (level === "moderate") {
      return (
        <span className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-sm text-xs font-mono font-bold bg-vyuh-verdict-suspicious/20 text-vyuh-verdict-suspicious border border-vyuh-verdict-suspicious/50">
          <AlertTriangle className="w-3.5 h-3.5" />
          <span>[SUSPICIOUS] {verdictLabel}</span>
        </span>
      );
    }
    if (level === "low") {
      return (
        <span className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-sm text-xs font-mono font-bold bg-vyuh-accent/15 text-vyuh-accent border border-vyuh-accent/40">
          <Info className="w-3.5 h-3.5" />
          <span>[LOW CONCERN] {verdictLabel}</span>
        </span>
      );
    }
    return (
      <span className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-sm text-xs font-mono font-bold bg-vyuh-verdict-clean/20 text-vyuh-verdict-clean border border-vyuh-verdict-clean/50">
        <ShieldCheck className="w-3.5 h-3.5" />
        <span>[SAFE] {verdictLabel}</span>
      </span>
    );
  };

  const getConfidenceBadge = (confidence: ConfidenceLevel) => {
    return (
      <span className="text-[11px] font-mono px-2 py-0.5 rounded-sm border border-vyuh-border-hairline text-vyuh-text-muted bg-vyuh-surface">
        CONFIDENCE: <strong className="text-vyuh-text-primary uppercase">[{confidence}]</strong>
      </span>
    );
  };

  const getSeverityBadge = (severity: RiskLevel) => {
    const s = severity.toUpperCase();
    if (severity === "critical") {
      return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-verdict-critical/20 text-vyuh-verdict-critical border border-vyuh-verdict-critical/40 font-bold">[CRITICAL]</span>;
    }
    if (severity === "high") {
      return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-verdict-high/20 text-vyuh-verdict-high border border-vyuh-verdict-high/40 font-bold">[HIGH]</span>;
    }
    if (severity === "moderate") {
      return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-verdict-suspicious/20 text-vyuh-verdict-suspicious border border-vyuh-verdict-suspicious/40 font-bold">[MODERATE]</span>;
    }
    if (severity === "low") {
      return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-accent/15 text-vyuh-accent border border-vyuh-accent/40 font-bold">[LOW]</span>;
    }
    return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-surface text-vyuh-text-muted border border-vyuh-border-hairline font-bold">[INFO]</span>;
  };

  return (
    <ApplicationShell>
      <div className="space-y-6 max-w-6xl mx-auto">
        {/* Module Header */}
        <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-accent/15 border border-vyuh-accent/40 text-vyuh-accent">
                PHASE 3 ACTIVE
              </span>
              <span className="text-[11px] font-mono text-vyuh-text-muted">
                ZERO-NETWORK HEURISTIC ENGINE
              </span>
            </div>
            <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-vyuh-text-primary">
              Threat IOC & Phishing Scanner
            </h1>
            <p className="text-xs text-vyuh-text-secondary font-mono">
              Static URL analysis &bull; Social engineering intelligence &bull; Safe defanging &bull; Deterministic 0–100 risk scoring
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-mono text-vyuh-text-muted">Pre-fill test sample:</span>
            <button
              type="button"
              onClick={() => setSample("sbi_phish")}
              className="text-[11px] font-mono px-2 py-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
            >
              [SBI Phish URL]
            </button>
            <button
              type="button"
              onClick={() => setSample("sms_kyc")}
              className="text-[11px] font-mono px-2 py-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
            >
              [Urgent KYC SMS]
            </button>
            <button
              type="button"
              onClick={() => setSample("digital_arrest")}
              className="text-[11px] font-mono px-2 py-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
            >
              [Digital Arrest Notice]
            </button>
            <button
              type="button"
              onClick={() => setSample("benign_url")}
              className="text-[11px] font-mono px-2 py-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
            >
              [Official Clean URL]
            </button>
          </div>
        </div>

        {/* Static Safety Disclaimer */}
        <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3 flex items-start space-x-3 text-xs text-vyuh-text-secondary">
          <Shield className="w-4 h-4 text-vyuh-accent shrink-0 mt-0.5" />
          <div className="space-y-0.5">
            <span className="font-bold text-vyuh-text-primary font-mono">[SECURITY GUARANTEE] STATIC-ONLY EVALUATION:</span>
            <p>
              VYUH evaluates untrusted inputs strictly in memory without connecting to, crawling, requesting, or resolving DNS for suspicious targets. Malicious links will never be executed or visited.
            </p>
          </div>
        </div>

        {/* Input Formulation Card */}
        <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-4">
          {/* Mode Selector Tabs */}
          <div className="flex border-b border-vyuh-border-hairline space-x-4">
            <button
              type="button"
              onClick={() => setScanMode("url")}
              className={`pb-2.5 text-xs font-mono font-bold transition flex items-center space-x-1.5 border-b-2 ${
                scanMode === "url"
                  ? "border-vyuh-accent text-vyuh-accent"
                  : "border-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary"
              }`}
            >
              <Search className="w-3.5 h-3.5" />
              <span>[1. URL ANALYSIS]</span>
            </button>

            <button
              type="button"
              onClick={() => setScanMode("message")}
              className={`pb-2.5 text-xs font-mono font-bold transition flex items-center space-x-1.5 border-b-2 ${
                scanMode === "message"
                  ? "border-vyuh-accent text-vyuh-accent"
                  : "border-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary"
              }`}
            >
              <FileText className="w-3.5 h-3.5" />
              <span>[2. MESSAGE INTELLIGENCE]</span>
            </button>

            <button
              type="button"
              onClick={() => setScanMode("combined")}
              className={`pb-2.5 text-xs font-mono font-bold transition flex items-center space-x-1.5 border-b-2 ${
                scanMode === "combined"
                  ? "border-vyuh-accent text-vyuh-accent"
                  : "border-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary"
              }`}
            >
              <Layers className="w-3.5 h-3.5" />
              <span>[3. COMBINED ANALYSIS]</span>
            </button>
          </div>

          <form onSubmit={handleExecuteScan} className="space-y-4">
            {/* URL Input (for url and combined modes) */}
            {(scanMode === "url" || scanMode === "combined") && (
              <div className="space-y-1.5">
                <div className="flex justify-between items-center text-xs font-mono text-vyuh-text-secondary">
                  <label htmlFor="url-input" className="font-bold text-vyuh-text-primary">
                    Target URL to Analyze:
                  </label>
                  <span>{urlInput.length} / 4096</span>
                </div>
                <input
                  id="url-input"
                  type="text"
                  value={urlInput}
                  onChange={(e) => setUrlInput(e.target.value)}
                  placeholder="e.g. hxxps://secure-bank-update[.]xyz/login or http://192.168.1.1:8080"
                  className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code placeholder:text-vyuh-text-muted focus:outline-none focus:border-vyuh-accent"
                  maxLength={4096}
                />
              </div>
            )}

            {/* Message Input (for message and combined modes) */}
            {(scanMode === "message" || scanMode === "combined") && (
              <div className="space-y-1.5">
                <div className="flex justify-between items-center text-xs font-mono text-vyuh-text-secondary">
                  <label htmlFor="message-input" className="font-bold text-vyuh-text-primary">
                    Message / SMS / Email Text Context:
                  </label>
                  <span>{messageInput.length} / 10000</span>
                </div>
                <textarea
                  id="message-input"
                  rows={4}
                  value={messageInput}
                  onChange={(e) => setMessageInput(e.target.value)}
                  placeholder="Paste suspicious SMS alert, WhatsApp message, extortion email, or task fraud lure here..."
                  className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code placeholder:text-vyuh-text-muted focus:outline-none focus:border-vyuh-accent"
                  maxLength={10000}
                />
              </div>
            )}

            {/* Sender Context (for message and combined modes) */}
            {(scanMode === "message" || scanMode === "combined") && (
              <div className="space-y-1.5">
                <div className="flex justify-between items-center text-xs font-mono text-vyuh-text-secondary">
                  <label htmlFor="sender-input">Optional Sender Address / Caller ID:</label>
                  <span>Optional</span>
                </div>
                <input
                  id="sender-input"
                  type="text"
                  value={senderInput}
                  onChange={(e) => setSenderInput(e.target.value)}
                  placeholder="e.g. +91 9876543210, +18885550199, or police-dept@gmail.com"
                  className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code placeholder:text-vyuh-text-muted focus:outline-none focus:border-vyuh-accent"
                  maxLength={255}
                />
              </div>
            )}

            {errorMessage && (
              <div className="p-3 rounded-sm bg-vyuh-verdict-critical/15 border border-vyuh-verdict-critical/40 text-vyuh-verdict-critical text-xs font-mono flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{errorMessage}</span>
              </div>
            )}

            <div className="flex items-center justify-between pt-2">
              <span className="text-[11px] font-mono text-vyuh-text-muted">
                {isAuthenticated
                  ? "Authenticated session: Scans are automatically saved to your private investigation history."
                  : "Public mode: Scans execute freely. Log in to persist records across sessions."}
              </span>

              <button
                type="submit"
                disabled={isLoading}
                className="px-5 py-2 rounded-sm bg-vyuh-accent text-vyuh-base font-mono font-bold text-xs hover:bg-vyuh-accent-muted disabled:opacity-50 transition flex items-center space-x-2"
              >
                {isLoading ? (
                  <>
                    <span className="w-3.5 h-3.5 border-2 border-vyuh-base border-t-transparent rounded-full animate-spin" />
                    <span>ANALYZING...</span>
                  </>
                ) : (
                  <>
                    <Search className="w-3.5 h-3.5" />
                    <span>EXECUTE SCAN</span>
                  </>
                )}
              </button>
            </div>
          </form>
        </div>

        {/* Scan Results Section */}
        {currentResult && (
          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-6">
            {/* Result Header & Score Gauge */}
            <div className="border-b border-vyuh-border-hairline pb-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="space-y-2">
                <div className="flex items-center space-x-2.5">
                  {getRiskBadge(currentResult.risk_level, currentResult.verdict)}
                  {getConfidenceBadge(currentResult.confidence)}
                  <span className="text-[11px] font-mono text-vyuh-text-muted">
                    TYPE: <strong className="text-vyuh-text-primary uppercase">[{currentResult.scan_type}]</strong>
                  </span>
                </div>
                <h2 className="text-lg font-bold text-vyuh-text-primary">
                  Threat Evaluation Report
                </h2>
                <p className="text-xs text-vyuh-text-secondary leading-relaxed max-w-2xl">
                  {currentResult.summary}
                </p>
                <p className="text-[11px] font-mono text-vyuh-text-muted">
                  Notice: Static heuristic analysis surfaces risk indicators and is not a guarantee of safety. Never open untrusted links directly.
                </p>
              </div>

              {/* Score Display Card */}
              <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3.5 text-center min-w-[180px]">
                <span className="text-[10px] font-mono text-vyuh-text-muted uppercase tracking-wider block">
                  Deterministic Risk Score
                </span>
                <div className="text-3xl font-mono font-bold text-vyuh-text-primary my-1">
                  {currentResult.risk_score}
                  <span className="text-xs text-vyuh-text-muted font-normal"> / 100</span>
                </div>
                {/* Visual score bar */}
                <div className="w-full bg-vyuh-base h-1.5 rounded-full overflow-hidden mt-1">
                  <div
                    className={`h-full transition-all duration-500 ${
                      currentResult.risk_score >= 80
                        ? "bg-vyuh-verdict-critical"
                        : currentResult.risk_score >= 60
                        ? "bg-vyuh-verdict-high"
                        : currentResult.risk_score >= 40
                        ? "bg-vyuh-verdict-suspicious"
                        : currentResult.risk_score >= 20
                        ? "bg-vyuh-accent"
                        : "bg-vyuh-verdict-clean"
                    }`}
                    style={{ width: `${currentResult.risk_score}%` }}
                  />
                </div>
              </div>
            </div>

            {/* Actionable Recommendations */}
            {currentResult.recommendations.length > 0 && (
              <div className="space-y-2.5">
                <h3 className="text-xs font-mono font-bold text-vyuh-text-muted uppercase tracking-wider">
                  Actionable Defense Guidance
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {currentResult.recommendations.map((rec, idx) => (
                    <div
                      key={idx}
                      className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3 space-y-1"
                    >
                      <div className="flex items-center space-x-2">
                        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-sm bg-vyuh-accent/15 border border-vyuh-accent/30 text-vyuh-accent font-bold uppercase">
                          [{rec.urgency}]
                        </span>
                        <h4 className="text-xs font-bold text-vyuh-text-primary">{rec.title}</h4>
                      </div>
                      <p className="text-xs text-vyuh-text-secondary leading-relaxed pl-1">
                        {rec.description}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Heuristic Findings Breakdown */}
            <div className="space-y-2.5">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-mono font-bold text-vyuh-text-muted uppercase tracking-wider">
                  Matched Heuristic Findings ({currentResult.findings.length})
                </h3>
              </div>

              {currentResult.findings.length === 0 ? (
                <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 text-center text-xs text-vyuh-text-muted font-mono">
                  No anomalous heuristic indicators were triggered.
                </div>
              ) : (
                <div className="space-y-2">
                  {currentResult.findings.map((f, idx) => (
                    <div
                      key={idx}
                      className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3 space-y-1.5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center space-x-2">
                          {getSeverityBadge(f.severity)}
                          <span className="text-xs font-mono text-vyuh-text-code">
                            {f.rule_id}
                          </span>
                          <span className="text-xs font-bold text-vyuh-text-primary">
                            &bull; {f.title}
                          </span>
                        </div>
                        <span className="text-[11px] font-mono text-vyuh-text-muted">
                          +{f.score_contribution} pts &bull; [{f.category}]
                        </span>
                      </div>
                      <p className="text-xs text-vyuh-text-secondary leading-relaxed pl-1">
                        {f.description}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Extracted Indicators (Defanged & Safe Rendering) */}
            <div className="space-y-2.5">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-mono font-bold text-vyuh-text-muted uppercase tracking-wider">
                  Extracted Observable Indicators ({currentResult.indicators.length})
                </h3>
                <span className="text-[11px] font-mono text-vyuh-evidence-verified">
                  [DEFANGED FOR SAFE HANDLING]
                </span>
              </div>

              {currentResult.indicators.length === 0 ? (
                <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 text-center text-xs text-vyuh-text-muted font-mono">
                  No network or identity indicators extracted from target.
                </div>
              ) : (
                <div className="border border-vyuh-border-hairline rounded-sm overflow-hidden">
                  <table className="w-full text-left text-xs font-mono">
                    <thead className="bg-vyuh-surface border-b border-vyuh-border-hairline text-vyuh-text-muted text-[11px]">
                      <tr>
                        <th className="py-2 px-3">TYPE</th>
                        <th className="py-2 px-3">DEFANGED VALUE (SAFE TO COPY)</th>
                        <th className="py-2 px-3 text-right">ACTION</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-vyuh-border-hairline bg-vyuh-elevated">
                      {currentResult.indicators.map((ind, idx) => (
                        <tr key={idx} className="hover:bg-vyuh-surface/50 transition">
                          <td className="py-2.5 px-3">
                            <span className="text-[10px] uppercase font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-secondary">
                              {ind.indicator_type}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 font-mono text-vyuh-text-code select-all">
                            {/* NON-CLICKABLE TEXT: Intentionally never rendered as an <a> tag */}
                            {ind.defanged_value}
                          </td>
                          <td className="py-2.5 px-3 text-right">
                            <button
                              type="button"
                              onClick={() => handleCopy(ind.defanged_value, String(idx))}
                              className="text-[11px] font-mono px-2 py-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition inline-flex items-center space-x-1"
                              title="Copy defanged value to clipboard"
                            >
                              {copiedIndicatorId === String(idx) ? (
                                <>
                                  <Check className="w-3 h-3 text-vyuh-evidence-verified" />
                                  <span>COPIED</span>
                                </>
                              ) : (
                                <>
                                  <Copy className="w-3 h-3" />
                                  <span>COPY</span>
                                </>
                              )}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* Audit Metadata & Hash */}
            <div className="border-t border-vyuh-border-hairline pt-4 flex flex-wrap items-center justify-between text-[11px] font-mono text-vyuh-text-muted gap-2">
              <div className="flex items-center space-x-2">
                <span>INPUT SHA-256:</span>
                <span className="text-vyuh-text-code">{currentResult.input_hash}</span>
              </div>
              <div className="flex items-center space-x-3">
                <span>TIMESTAMP: {new Date(currentResult.created_at).toUTCString()}</span>
                <button
                  type="button"
                  onClick={() => handleCopyRaw(currentResult.raw_input)}
                  className="hover:text-vyuh-text-primary transition"
                >
                  {copiedRaw ? "[COPIED RAW INPUT]" : "[COPY RAW INPUT]"}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* User Scan History Panel (Authenticated Only) */}
        {isAuthenticated && (
          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-vyuh-border-hairline pb-3">
              <div className="flex items-center space-x-2">
                <History className="w-4 h-4 text-vyuh-accent" />
                <h3 className="text-sm font-bold text-vyuh-text-primary">
                  Operator Scan Investigation Log ({historyTotal})
                </h3>
              </div>
              <button
                type="button"
                onClick={loadHistory}
                disabled={historyLoading}
                className="text-xs font-mono text-vyuh-accent hover:underline disabled:opacity-50"
              >
                {historyLoading ? "REFRESHING..." : "REFRESH LOG"}
              </button>
            </div>

            {historyItems.length === 0 ? (
              <div className="text-center py-6 text-xs font-mono text-vyuh-text-muted">
                No past scans recorded for this account. Run an analysis above to populate your investigation history.
              </div>
            ) : (
              <div className="border border-vyuh-border-hairline rounded-sm overflow-hidden">
                <table className="w-full text-left text-xs font-mono">
                  <thead className="bg-vyuh-surface border-b border-vyuh-border-hairline text-vyuh-text-muted text-[11px]">
                    <tr>
                      <th className="py-2 px-3">VERDICT</th>
                      <th className="py-2 px-3">INPUT PREVIEW</th>
                      <th className="py-2 px-3">SCORE</th>
                      <th className="py-2 px-3">FINDINGS</th>
                      <th className="py-2 px-3">DATE (UTC)</th>
                      <th className="py-2 px-3 text-right">ACTIONS</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-vyuh-border-hairline bg-vyuh-elevated">
                    {historyItems.map((item) => (
                      <tr key={item.id} className="hover:bg-vyuh-surface/40 transition">
                        <td className="py-2.5 px-3">
                          {getRiskBadge(item.risk_level, item.verdict)}
                        </td>
                        <td className="py-2.5 px-3 text-vyuh-text-code max-w-xs truncate">
                          {item.input_preview}
                        </td>
                        <td className="py-2.5 px-3 font-bold text-vyuh-text-primary">
                          {item.risk_score} / 100
                        </td>
                        <td className="py-2.5 px-3 text-vyuh-text-secondary">
                          {item.findings_count} rules &bull; {item.indicators_count} IOCs
                        </td>
                        <td className="py-2.5 px-3 text-vyuh-text-muted text-[11px]">
                          {new Date(item.created_at).toLocaleDateString()}
                        </td>
                        <td className="py-2.5 px-3 text-right space-x-2">
                          <button
                            type="button"
                            onClick={() => handleLoadHistoryDetail(item.id)}
                            className="text-vyuh-accent hover:underline text-xs"
                          >
                            VIEW
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteHistory(item.id)}
                            className="text-vyuh-verdict-critical hover:underline text-xs inline-flex items-center"
                            title="Delete scan"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {!isAuthenticated && (
          <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 text-center space-y-2">
            <h4 className="text-xs font-bold text-vyuh-text-primary">
              Conducting Anonymous Investigations?
            </h4>
            <p className="text-xs text-vyuh-text-secondary max-w-xl mx-auto">
              You are currently using the Threat Scanner in guest mode. Your results are generated live but not stored to an operator account.
            </p>
            <div className="pt-1 flex items-center justify-center space-x-3">
              <Link
                href="/login"
                className="text-xs font-mono font-bold text-vyuh-accent hover:underline"
              >
                [SIGN IN TO PERSIST SCANS]
              </Link>
              <span className="text-xs text-vyuh-text-muted">&bull;</span>
              <Link
                href="/register"
                className="text-xs font-mono font-bold text-vyuh-text-secondary hover:underline"
              >
                [REGISTER ACCOUNT]
              </Link>
            </div>
          </div>
        )}
      </div>
    </ApplicationShell>
  );
}

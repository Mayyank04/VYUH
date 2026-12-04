"use client";

import React, { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { useAuth } from "@/context/AuthContext";
import {
  executeEvidenceDeletion,
  fetchAnalystEvidenceDetail,
  fetchAnalystEvidenceInventory,
  flagEvidence,
  getEvidenceDownloadUrl,
  getEvidencePreviewUrl,
  unflagEvidence,
  updateEvidenceMetadata,
  verifyCustodyChain,
  verifyEvidenceIntegrity,
} from "@/lib/evidenceApi";
import {
  CustodyChainVerificationResult,
  EvidenceCategory,
  EvidenceItem,
  EvidenceItemDetail,
  EvidenceVerificationResult,
  IntegrityStatus,
} from "@/types/evidence";
import {
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  Edit2,
  Eye,
  FileCheck,
  Filter,
  Flag,
  Lock,
  RefreshCw,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";

export default function AnalystEvidenceInventoryPage() {
  const { user } = useAuth();

  const [evidenceList, setEvidenceList] = useState<EvidenceItem[]>([]);
  const [totalItems, setTotalItems] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(15);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [copiedHashId, setCopiedHashId] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [integrityFilter, setIntegrityFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");

  // Verification state
  const [verifyingId, setVerifyingId] = useState<string | null>(null);
  const [verificationResult, setVerificationResult] = useState<EvidenceVerificationResult | null>(null);

  // Custody Modal State
  const [custodyDetail, setCustodyDetail] = useState<EvidenceItemDetail | null>(null);
  const [chainResult, setChainResult] = useState<CustodyChainVerificationResult | null>(null);
  const [isLoadingCustody, setIsLoadingCustody] = useState(false);

  // Flag Modal
  const [flaggingItem, setFlaggingItem] = useState<EvidenceItem | null>(null);
  const [flagReason, setFlagReason] = useState("");
  const [isSubmittingFlag, setIsSubmittingFlag] = useState(false);

  // Metadata Edit Modal
  const [editingItem, setEditingItem] = useState<EvidenceItem | null>(null);
  const [editCategory, setEditCategory] = useState<EvidenceCategory>("other");
  const [editDescription, setEditDescription] = useState("");
  const [editRationale, setEditRationale] = useState("");
  const [isSubmittingEdit, setIsSubmittingEdit] = useState(false);

  // Deletion Modal
  const [deletingItem, setDeletingItem] = useState<EvidenceItem | null>(null);
  const [deletionRationale, setDeletionRationale] = useState("");
  const [isDeleting, setIsDeleting] = useState(false);

  // Preview Modal
  const [previewItem, setPreviewItem] = useState<EvidenceItem | null>(null);

  const loadInventory = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const response = await fetchAnalystEvidenceInventory(
        page,
        pageSize,
        statusFilter || undefined,
        integrityFilter || undefined,
        categoryFilter || undefined,
        searchQuery || undefined
      );
      setEvidenceList(Array.isArray(response?.items) ? response.items : []);
      setTotalItems(response?.total || 0);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to load evidence inventory.");
    } finally {
      setIsLoading(false);
    }
  }, [page, pageSize, statusFilter, integrityFilter, categoryFilter, searchQuery]);

  useEffect(() => {
    loadInventory();
  }, [loadInventory]);

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedHashId(id);
    setTimeout(() => setCopiedHashId(null), 2000);
  };

  const handleVerify = async (evidenceId: string) => {
    setVerifyingId(evidenceId);
    setErrorMessage(null);
    try {
      const res = await verifyEvidenceIntegrity(evidenceId);
      setVerificationResult(res);
      await loadInventory();
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Integrity check failed");
    } finally {
      setVerifyingId(null);
    }
  };

  const handleOpenCustody = async (item: EvidenceItem) => {
    setIsLoadingCustody(true);
    try {
      const [detail, chain] = await Promise.all([
        fetchAnalystEvidenceDetail(item.id),
        verifyCustodyChain(item.id),
      ]);
      setCustodyDetail(detail);
      setChainResult(chain);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to load custody ledger");
    } finally {
      setIsLoadingCustody(false);
    }
  };

  const handleFlagSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!flaggingItem || !flagReason.trim()) return;

    setIsSubmittingFlag(true);
    try {
      if (flaggingItem.flagged) {
        await unflagEvidence(flaggingItem.id, flagReason.trim());
        setSuccessMessage(`Flag cleared on ${flaggingItem.evidence_reference}.`);
      } else {
        await flagEvidence(flaggingItem.id, flagReason.trim());
        setSuccessMessage(`Flag recorded for ${flaggingItem.evidence_reference}.`);
      }
      setFlaggingItem(null);
      setFlagReason("");
      await loadInventory();
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Flag action failed");
    } finally {
      setIsSubmittingFlag(false);
    }
  };

  const handleMetadataSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingItem || !editRationale.trim()) return;

    setIsSubmittingEdit(true);
    try {
      await updateEvidenceMetadata(editingItem.id, {
        category: editCategory,
        description: editDescription.trim(),
        reason: editRationale.trim(),
      });
      setSuccessMessage(`Metadata updated for ${editingItem.evidence_reference}.`);
      setEditingItem(null);
      setEditRationale("");
      await loadInventory();
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Metadata update failed");
    } finally {
      setIsSubmittingEdit(false);
    }
  };

  const handleDeletionSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!deletingItem || !deletionRationale.trim()) return;

    setIsDeleting(true);
    try {
      await executeEvidenceDeletion(deletingItem.id, deletionRationale.trim());
      setSuccessMessage(`Artifact ${deletingItem.evidence_reference} physically wiped from vault.`);
      setDeletingItem(null);
      setDeletionRationale("");
      await loadInventory();
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Permanent wipe failed");
    } finally {
      setIsDeleting(false);
    }
  };

  const getIntegrityBadge = (st: IntegrityStatus) => {
    switch (st) {
      case "verified":
        return (
          <span className="font-mono text-[10px] px-2 py-0.5 rounded-sm bg-vyuh-evidence-verified/20 text-vyuh-evidence-verified border border-vyuh-evidence-verified/40 font-bold inline-flex items-center space-x-1">
            <Check className="w-3 h-3 shrink-0" />
            <span>✓ VERIFIED</span>
          </span>
        );
      case "integrity_mismatch":
        return (
          <span className="font-mono text-[10px] px-2 py-0.5 rounded-sm bg-vyuh-verdict-critical/20 text-vyuh-verdict-critical border border-vyuh-verdict-critical/40 font-bold inline-flex items-center space-x-1">
            <AlertTriangle className="w-3 h-3 shrink-0" />
            <span>✕ MISMATCH</span>
          </span>
        );
      case "missing":
        return (
          <span className="font-mono text-[10px] px-2 py-0.5 rounded-sm bg-vyuh-verdict-critical/20 text-vyuh-verdict-critical border border-vyuh-verdict-critical/40 font-bold inline-flex items-center space-x-1">
            <X className="w-3 h-3 shrink-0" />
            <span>MISSING</span>
          </span>
        );
      default:
        return (
          <span className="font-mono text-[10px] px-2 py-0.5 rounded-sm bg-vyuh-evidence-unverified/20 text-vyuh-evidence-unverified border border-vyuh-evidence-unverified/40 font-bold inline-flex items-center space-x-1">
            <Clock className="w-3 h-3 shrink-0" />
            <span>⚠ UNVERIFIED</span>
          </span>
        );
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const verifiedCount = evidenceList.filter((e) => e.integrity_status === "verified").length;
  const mismatchCount = evidenceList.filter((e) => e.integrity_status === "integrity_mismatch").length;
  const flaggedCount = evidenceList.filter((e) => e.flagged).length;

  return (
    <ProtectedRoute requiredRole="analyst">
      <ApplicationShell>
        <div className="space-y-6 max-w-7xl mx-auto">
          {/* Header */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-vyuh-border-hairline pb-4">
            <div>
              <div className="flex items-center space-x-2">
                <FileCheck className="w-5 h-5 text-vyuh-accent" />
                <h1 className="text-sm font-mono font-bold text-vyuh-text-primary uppercase tracking-wider">
                  Global Evidence Vault & Cryptographic Custody Ledger
                </h1>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-vyuh-accent/15 text-vyuh-accent border border-vyuh-accent/30 font-bold">
                  PHASE 5 FORENSICS
                </span>
              </div>
              <p className="text-xs text-vyuh-text-secondary mt-1">
                Centralized forensic inventory of digital evidence artifacts preserved across all reported incidents.
              </p>
            </div>

            <div className="flex items-center space-x-3">
              <Link
                href="/analyst/reports"
                className="text-xs font-mono px-3 py-1.5 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent text-vyuh-text-secondary hover:text-vyuh-text-primary transition inline-flex items-center space-x-1.5"
              >
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>INCIDENT TRIAGE QUEUE</span>
              </Link>
            </div>
          </div>

          {/* Telemetry Metrics Bar */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="p-3.5 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline">
              <span className="text-[10px] font-mono text-vyuh-text-muted uppercase">TOTAL ARTIFACTS</span>
              <div className="text-lg font-mono font-bold text-vyuh-text-primary mt-1">{totalItems}</div>
            </div>
            <div className="p-3.5 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline">
              <span className="text-[10px] font-mono text-vyuh-evidence-verified uppercase">PAGE VERIFIED</span>
              <div className="text-lg font-mono font-bold text-vyuh-evidence-verified mt-1">{verifiedCount}</div>
            </div>
            <div className="p-3.5 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline">
              <span className="text-[10px] font-mono text-vyuh-verdict-critical uppercase">INTEGRITY MISMATCH</span>
              <div className="text-lg font-mono font-bold text-vyuh-verdict-critical mt-1">{mismatchCount}</div>
            </div>
            <div className="p-3.5 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline">
              <span className="text-[10px] font-mono text-amber-400 uppercase">ACTIVE FLAGS</span>
              <div className="text-lg font-mono font-bold text-amber-400 mt-1">{flaggedCount}</div>
            </div>
          </div>

          {/* Filter Bar */}
          <div className="p-4 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              {/* Search */}
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-vyuh-text-muted absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search reference, filename, or hash..."
                  className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm pl-8 pr-3 py-1.5 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
                />
              </div>

              {/* Status Filter */}
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-1.5 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
              >
                <option value="">All Statuses</option>
                <option value="preserved">Preserved</option>
                <option value="available">Available</option>
                <option value="flagged">Flagged</option>
                <option value="deletion_requested">Deletion Requested</option>
                <option value="retention_review">Retention Review</option>
              </select>

              {/* Integrity Filter */}
              <select
                value={integrityFilter}
                onChange={(e) => setIntegrityFilter(e.target.value)}
                className="bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-1.5 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
              >
                <option value="">All Integrity States</option>
                <option value="verified">Verified (✓)</option>
                <option value="unverified">Unverified (⚠)</option>
                <option value="integrity_mismatch">Integrity Mismatch (✕)</option>
                <option value="missing">Missing</option>
              </select>

              {/* Category Filter */}
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-1.5 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
              >
                <option value="">All Categories</option>
                <option value="screenshot">Screenshot</option>
                <option value="message">Message</option>
                <option value="email">Email</option>
                <option value="payment_proof">Payment Proof</option>
                <option value="call_record">Call Record</option>
                <option value="website_capture">Website Capture</option>
                <option value="document">Document</option>
                <option value="social_media">Social Media</option>
                <option value="other">Other</option>
              </select>
            </div>

            <div className="flex justify-between items-center text-xs font-mono text-vyuh-text-muted pt-1">
              <span>Showing {evidenceList.length} of {totalItems} preserved artifacts</span>
              <button
                type="button"
                onClick={() => {
                  setSearchQuery("");
                  setStatusFilter("");
                  setIntegrityFilter("");
                  setCategoryFilter("");
                }}
                className="text-[11px] text-vyuh-accent hover:underline"
              >
                RESET FILTERS
              </button>
            </div>
          </div>

          {/* Alerts */}
          {errorMessage && (
            <div className="p-3 rounded-sm bg-vyuh-verdict-critical/15 border border-vyuh-verdict-critical/40 text-vyuh-verdict-critical text-xs font-mono flex items-center space-x-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}
          {successMessage && (
            <div className="p-3 rounded-sm bg-vyuh-evidence-verified/15 border border-vyuh-evidence-verified/40 text-vyuh-evidence-verified text-xs font-mono flex items-center space-x-2">
              <Check className="w-4 h-4 shrink-0" />
              <span>{successMessage}</span>
            </div>
          )}

          {/* Verification Result Toast/Banner */}
          {verificationResult && (
            <div className="p-3.5 rounded-sm bg-vyuh-surface border border-vyuh-accent/40 text-xs font-mono space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-vyuh-text-primary flex items-center space-x-1.5">
                  <ShieldCheck className="w-4 h-4 text-vyuh-accent" />
                  <span>INTEGRITY VERIFICATION AUDIT: {verificationResult.evidence_reference}</span>
                </span>
                <button
                  type="button"
                  onClick={() => setVerificationResult(null)}
                  className="text-vyuh-text-muted hover:text-vyuh-text-primary"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
              <p className="text-vyuh-text-secondary text-[11px]">{verificationResult.message}</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[10px] bg-vyuh-elevated p-2 rounded border border-vyuh-border-hairline">
                <div>
                  <span className="text-vyuh-text-muted">INGESTION SHA-256: </span>
                  <span className="text-vyuh-text-code select-all">{verificationResult.ingestion_sha256}</span>
                </div>
                <div>
                  <span className="text-vyuh-text-muted">COMPUTED SHA-256: </span>
                  <span className="text-vyuh-text-code select-all">{verificationResult.calculated_sha256 || "N/A"}</span>
                </div>
              </div>
            </div>
          )}

          {/* Inventory Table */}
          {isLoading ? (
            <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-12 text-center text-xs font-mono text-vyuh-text-muted">
              Querying evidence records and cryptographic status...
            </div>
          ) : evidenceList.length === 0 ? (
            <div className="border border-dashed border-vyuh-border-hairline rounded-sm p-12 text-center text-xs font-mono text-vyuh-text-muted">
              No evidence artifacts match the specified filter criteria.
            </div>
          ) : (
            <div className="overflow-x-auto border border-vyuh-border-hairline rounded-sm">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-vyuh-surface border-b border-vyuh-border-hairline text-vyuh-text-muted text-[11px]">
                  <tr>
                    <th className="py-2.5 px-3">EVIDENCE REF</th>
                    <th className="py-2.5 px-3">CATEGORY</th>
                    <th className="py-2.5 px-3">ARTIFACT / SIZE</th>
                    <th className="py-2.5 px-3">SHA-256 HASH</th>
                    <th className="py-2.5 px-3">INTEGRITY</th>
                    <th className="py-2.5 px-3">STATUS</th>
                    <th className="py-2.5 px-3 text-right">FORENSIC CONTROLS</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-vyuh-border-hairline bg-vyuh-elevated">
                  {evidenceList.map((item) => (
                    <tr key={item.id} className="hover:bg-vyuh-surface/40 transition">
                      <td className="py-2.5 px-3 font-bold text-vyuh-accent">
                        {item.evidence_reference}
                      </td>
                      <td className="py-2.5 px-3">
                        <span className="text-[10px] uppercase font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-secondary">
                          {item.evidence_category.replace("_", " ")}
                        </span>
                      </td>
                      <td className="py-2.5 px-3">
                        <div className="font-medium text-vyuh-text-primary truncate max-w-[180px]">
                          {item.original_filename}
                        </div>
                        <div className="text-[10px] text-vyuh-text-muted">
                          {formatFileSize(item.file_size_bytes)} ({item.detected_mime_type})
                        </div>
                      </td>
                      <td className="py-2.5 px-3">
                        <div className="flex items-center space-x-1.5">
                          <span className="text-vyuh-text-code text-[11px] font-mono select-all">
                            {item.sha256_hash.substring(0, 10)}...{item.sha256_hash.substring(58)}
                          </span>
                          <button
                            type="button"
                            onClick={() => handleCopy(item.sha256_hash, item.id)}
                            className="p-1 hover:bg-vyuh-surface rounded transition"
                            title="Copy full SHA-256"
                          >
                            {copiedHashId === item.id ? (
                              <Check className="w-3 h-3 text-vyuh-evidence-verified" />
                            ) : (
                              <Copy className="w-3 h-3 text-vyuh-text-muted hover:text-vyuh-text-primary" />
                            )}
                          </button>
                        </div>
                      </td>
                      <td className="py-2.5 px-3">
                        {getIntegrityBadge(item.integrity_status)}
                      </td>
                      <td className="py-2.5 px-3">
                        <div className="space-y-1">
                          <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-muted uppercase">
                            [{item.status}]
                          </span>
                          {item.flagged && (
                            <div className="text-[10px] text-vyuh-verdict-critical flex items-center space-x-0.5">
                              <Flag className="w-2.5 h-2.5 shrink-0" />
                              <span>FLAGGED</span>
                            </div>
                          )}
                          {item.deletion_requested && (
                            <div className="text-[10px] text-amber-400">
                              DEL REQ
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="py-2.5 px-3 text-right">
                        <div className="flex items-center justify-end space-x-1.5">
                          {/* Verify */}
                          <button
                            type="button"
                            disabled={verifyingId === item.id}
                            onClick={() => handleVerify(item.id)}
                            className="px-2 py-1 rounded-sm border border-vyuh-accent/40 bg-vyuh-accent/10 hover:bg-vyuh-accent/20 text-vyuh-accent text-[11px] font-bold transition inline-flex items-center space-x-1 disabled:opacity-50"
                            title="Cryptographic integrity verification"
                          >
                            {verifyingId === item.id ? (
                              <RefreshCw className="w-3 h-3 animate-spin" />
                            ) : (
                              <ShieldCheck className="w-3 h-3" />
                            )}
                            <span>VERIFY</span>
                          </button>

                          {/* Custody */}
                          <button
                            type="button"
                            onClick={() => handleOpenCustody(item)}
                            className="px-2 py-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-border-strong bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary text-[11px] transition inline-flex items-center space-x-1"
                            title="View chain-of-custody milestones"
                          >
                            <Clock className="w-3 h-3" />
                            <span>CUSTODY</span>
                          </button>

                          {/* Preview */}
                          <button
                            type="button"
                            onClick={() => setPreviewItem(item)}
                            className="p-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
                            title="Safe in-browser preview"
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>

                          {/* Download */}
                          <a
                            href={getEvidenceDownloadUrl(item.id)}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="p-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
                            title="Forensic attachment download"
                          >
                            <Download className="w-3.5 h-3.5" />
                          </a>

                          {/* Flag */}
                          <button
                            type="button"
                            onClick={() => {
                              setFlaggingItem(item);
                              setFlagReason(item.flag_reason || "");
                            }}
                            className={`p-1 rounded-sm border transition ${
                              item.flagged
                                ? "border-vyuh-verdict-critical/60 bg-vyuh-verdict-critical/15 text-vyuh-verdict-critical"
                                : "border-vyuh-border-hairline hover:border-vyuh-border-strong bg-vyuh-surface text-vyuh-text-secondary"
                            }`}
                            title={item.flagged ? "Unflag" : "Flag"}
                          >
                            <Flag className="w-3.5 h-3.5" />
                          </button>

                          {/* Edit */}
                          <button
                            type="button"
                            onClick={() => {
                              setEditingItem(item);
                              setEditCategory(item.evidence_category);
                              setEditDescription(item.description || "");
                              setEditRationale("");
                            }}
                            className="p-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-border-strong bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
                            title="Update metadata"
                          >
                            <Edit2 className="w-3.5 h-3.5" />
                          </button>

                          {/* Delete */}
                          <button
                            type="button"
                            onClick={() => {
                              setDeletingItem(item);
                              setDeletionRationale(item.deletion_request_reason || "");
                            }}
                            className="p-1 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-verdict-critical/60 bg-vyuh-surface text-vyuh-text-muted hover:text-vyuh-verdict-critical transition"
                            title="Permanent forensic wipe"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {totalItems > pageSize && (
            <div className="flex justify-between items-center text-xs font-mono pt-2">
              <span className="text-vyuh-text-muted">
                Page {page} of {Math.ceil(totalItems / pageSize)}
              </span>
              <div className="flex space-x-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="px-3 py-1 rounded-sm border border-vyuh-border-hairline bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary disabled:opacity-40"
                >
                  PREVIOUS
                </button>
                <button
                  type="button"
                  disabled={page >= Math.ceil(totalItems / pageSize)}
                  onClick={() => setPage((p) => p + 1)}
                  className="px-3 py-1 rounded-sm border border-vyuh-border-hairline bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary disabled:opacity-40"
                >
                  NEXT
                </button>
              </div>
            </div>
          )}

          {/* Chain of Custody Modal */}
          {custodyDetail && chainResult && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 backdrop-blur-sm p-4">
              <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-4xl w-full max-h-[90vh] flex flex-col shadow-2xl">
                <div className="flex items-center justify-between p-4 border-b border-vyuh-border-hairline bg-vyuh-surface">
                  <div className="flex items-center space-x-2">
                    <Clock className="w-4 h-4 text-vyuh-accent" />
                    <span className="text-xs font-mono font-bold text-vyuh-text-primary">
                      CHAIN OF CUSTODY LEDGER: {custodyDetail.evidence_reference} ({custodyDetail.original_filename})
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setCustodyDetail(null);
                      setChainResult(null);
                    }}
                    className="text-vyuh-text-muted hover:text-vyuh-text-primary"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>

                <div className="p-4 overflow-y-auto space-y-4">
                  {/* Integrity Banner */}
                  <div
                    className={`p-3.5 rounded-sm border text-xs font-mono flex items-center justify-between ${
                      chainResult.is_chain_intact
                        ? "bg-vyuh-evidence-verified/15 border-vyuh-evidence-verified/40 text-vyuh-evidence-verified"
                        : "bg-vyuh-verdict-critical/15 border-vyuh-verdict-critical/40 text-vyuh-verdict-critical"
                    }`}
                  >
                    <div className="flex items-center space-x-2 font-bold">
                      {chainResult.is_chain_intact ? (
                        <CheckCircle2 className="w-4 h-4 shrink-0" />
                      ) : (
                        <AlertTriangle className="w-4 h-4 shrink-0" />
                      )}
                      <span>
                        {chainResult.is_chain_intact
                          ? "CRYPTOGRAPHIC CUSTODY CHAIN VERIFIED: UNBROKEN SEQUENTIAL HASH LINKAGE"
                          : "CRITICAL ALERT: CUSTODY CHAIN INTEGRITY DISCONTINUITY DETECTED"}
                      </span>
                    </div>
                    <span className="text-[11px]">
                      Total Milestones: {chainResult.total_events}
                    </span>
                  </div>

                  {/* Milestones */}
                  <div className="space-y-3">
                    <h4 className="text-xs font-mono font-bold text-vyuh-text-muted uppercase">
                      Sequential Custody Milestones
                    </h4>
                    <div className="space-y-2">
                      {custodyDetail.custody_events.map((evt) => (
                        <div
                          key={evt.id}
                          className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3.5 text-xs font-mono space-y-2"
                        >
                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-2">
                              <span className="px-1.5 py-0.5 rounded bg-vyuh-elevated border border-vyuh-border-hairline text-[10px] text-vyuh-accent font-bold">
                                SEQ #{evt.sequence_number}
                              </span>
                              <span className="font-bold text-vyuh-text-primary uppercase">
                                [{evt.action}]
                              </span>
                              <span className="text-[11px] text-vyuh-text-muted">
                                by {evt.actor_role} ({evt.actor_id ? evt.actor_id.substring(0, 8) : "system"})
                              </span>
                            </div>
                            <span className="text-[11px] text-vyuh-text-muted">
                              {new Date(evt.event_time).toLocaleString()}
                            </span>
                          </div>

                          {evt.reason && (
                            <p className="text-[11px] text-vyuh-text-secondary bg-vyuh-elevated p-2 rounded border border-vyuh-border-hairline">
                              {evt.reason}
                            </p>
                          )}

                          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[10px] text-vyuh-text-muted pt-1">
                            <div>
                              <span>PREVIOUS HASH: </span>
                              <span className="text-vyuh-text-code select-all">
                                {evt.previous_event_hash.substring(0, 16)}...
                              </span>
                            </div>
                            <div>
                              <span>EVENT HASH: </span>
                              <span className="text-vyuh-text-code select-all">
                                {evt.event_hash.substring(0, 16)}...
                              </span>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="p-3 border-t border-vyuh-border-hairline bg-vyuh-surface flex justify-end">
                  <button
                    type="button"
                    onClick={() => {
                      setCustodyDetail(null);
                      setChainResult(null);
                    }}
                    className="text-xs font-mono px-4 py-1.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-primary hover:border-vyuh-border-strong transition"
                  >
                    CLOSE LEDGER
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Flag / Unflag Modal */}
          {flaggingItem && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
              <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-md w-full p-5 space-y-4 shadow-2xl">
                <div className="flex items-center space-x-2 text-vyuh-text-primary">
                  <Flag className="w-4 h-4 text-vyuh-accent" />
                  <h3 className="text-xs font-mono font-bold uppercase">
                    {flaggingItem.flagged ? "Clear Flag" : "Flag Artifact"}: {flaggingItem.evidence_reference}
                  </h3>
                </div>

                <form onSubmit={handleFlagSubmit} className="space-y-3">
                  <div>
                    <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                      JUSTIFICATION RATIONALE *
                    </label>
                    <textarea
                      value={flagReason}
                      onChange={(e) => setFlagReason(e.target.value)}
                      rows={3}
                      required
                      placeholder="e.g., Identified active phishing kit payload requiring quarantine."
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
                    />
                  </div>

                  <div className="flex justify-end space-x-3 pt-2">
                    <button
                      type="button"
                      onClick={() => setFlaggingItem(null)}
                      className="text-xs font-mono px-3 py-1.5 rounded-sm border border-vyuh-border-hairline text-vyuh-text-secondary"
                    >
                      CANCEL
                    </button>
                    <button
                      type="submit"
                      disabled={isSubmittingFlag || !flagReason.trim()}
                      className="text-xs font-mono px-4 py-1.5 rounded-sm bg-vyuh-accent text-vyuh-canvas font-bold hover:bg-vyuh-accent-hover transition disabled:opacity-50"
                    >
                      {isSubmittingFlag ? "LOGGING..." : "COMMIT CUSTODY EVENT"}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* Metadata Edit Modal */}
          {editingItem && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
              <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-md w-full p-5 space-y-4 shadow-2xl">
                <div className="flex items-center space-x-2 text-vyuh-text-primary">
                  <Edit2 className="w-4 h-4 text-vyuh-accent" />
                  <h3 className="text-xs font-mono font-bold uppercase">
                    Update Metadata: {editingItem.evidence_reference}
                  </h3>
                </div>

                <form onSubmit={handleMetadataSubmit} className="space-y-3">
                  <div>
                    <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                      CATEGORY
                    </label>
                    <select
                      value={editCategory}
                      onChange={(e) => setEditCategory(e.target.value as EvidenceCategory)}
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
                    >
                      <option value="screenshot">Screenshot</option>
                      <option value="message">Message</option>
                      <option value="email">Email</option>
                      <option value="payment_proof">Payment Proof</option>
                      <option value="call_record">Call Record</option>
                      <option value="website_capture">Website Capture</option>
                      <option value="document">Document</option>
                      <option value="social_media">Social Media</option>
                      <option value="other">Other</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                      DESCRIPTION
                    </label>
                    <textarea
                      value={editDescription}
                      onChange={(e) => setEditDescription(e.target.value)}
                      rows={2}
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                      MANDATORY AUDIT RATIONALE *
                    </label>
                    <textarea
                      value={editRationale}
                      onChange={(e) => setEditRationale(e.target.value)}
                      rows={2}
                      required
                      placeholder="e.g., Re-classified after verifying raw SMTP headers."
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
                    />
                  </div>

                  <div className="flex justify-end space-x-3 pt-2">
                    <button
                      type="button"
                      onClick={() => setEditingItem(null)}
                      className="text-xs font-mono px-3 py-1.5 rounded-sm border border-vyuh-border-hairline text-vyuh-text-secondary"
                    >
                      CANCEL
                    </button>
                    <button
                      type="submit"
                      disabled={isSubmittingEdit || !editRationale.trim()}
                      className="text-xs font-mono px-4 py-1.5 rounded-sm bg-vyuh-accent text-vyuh-canvas font-bold hover:bg-vyuh-accent-hover transition disabled:opacity-50"
                    >
                      {isSubmittingEdit ? "UPDATING..." : "COMMIT UPDATE"}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* Deletion Execution Modal */}
          {deletingItem && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
              <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-md w-full p-5 space-y-4 shadow-2xl">
                <div className="flex items-center space-x-2 text-vyuh-verdict-critical">
                  <AlertTriangle className="w-5 h-5 shrink-0" />
                  <h3 className="text-xs font-mono font-bold uppercase">
                    PERMANENT FORENSIC WIPE: {deletingItem.evidence_reference}
                  </h3>
                </div>

                <p className="text-xs text-vyuh-text-secondary leading-relaxed">
                  This action will physically scrub the encrypted disk payload from the local storage vault. The cryptographic chain-of-custody entry will permanently record this deletion event.
                </p>

                <form onSubmit={handleDeletionSubmit} className="space-y-3">
                  <div>
                    <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                      GOVERNANCE RATIONALE *
                    </label>
                    <textarea
                      value={deletionRationale}
                      onChange={(e) => setDeletionRationale(e.target.value)}
                      rows={3}
                      required
                      placeholder="e.g., Authorized citizen deletion request verified for privacy compliance."
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
                    />
                  </div>

                  <div className="flex justify-end space-x-3 pt-2">
                    <button
                      type="button"
                      onClick={() => setDeletingItem(null)}
                      className="text-xs font-mono px-3 py-1.5 rounded-sm border border-vyuh-border-hairline text-vyuh-text-secondary"
                    >
                      CANCEL
                    </button>
                    <button
                      type="submit"
                      disabled={isDeleting || !deletionRationale.trim()}
                      className="text-xs font-mono px-4 py-1.5 rounded-sm bg-vyuh-verdict-critical text-white font-bold hover:bg-red-600 transition disabled:opacity-50"
                    >
                      {isDeleting ? "WIPING..." : "EXECUTE PERMANENT WIPE"}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* Safe Preview Modal */}
          {previewItem && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
              <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-3xl w-full max-h-[85vh] flex flex-col shadow-2xl">
                <div className="flex items-center justify-between p-4 border-b border-vyuh-border-hairline bg-vyuh-surface">
                  <div className="flex items-center space-x-2">
                    <FileCheck className="w-4 h-4 text-vyuh-accent" />
                    <span className="text-xs font-mono font-bold text-vyuh-text-primary">
                      ANALYST INSPECTION: {previewItem.original_filename} ({previewItem.evidence_reference})
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setPreviewItem(null)}
                    className="text-vyuh-text-muted hover:text-vyuh-text-primary"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>

                <div className="p-4 overflow-auto flex-1 flex items-center justify-center bg-vyuh-canvas min-h-[300px]">
                  {previewItem.detected_mime_type.startsWith("image/") ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={getEvidencePreviewUrl(previewItem.id)}
                      alt={previewItem.original_filename}
                      className="max-h-[60vh] max-w-full rounded border border-vyuh-border-hairline object-contain"
                    />
                  ) : previewItem.detected_mime_type === "application/pdf" ? (
                    <iframe
                      src={getEvidencePreviewUrl(previewItem.id)}
                      className="w-full h-[60vh] rounded border border-vyuh-border-hairline"
                      title="PDF Preview"
                    />
                  ) : (
                    <div className="w-full h-full p-4 font-mono text-xs text-vyuh-text-secondary bg-vyuh-elevated border border-vyuh-border-hairline rounded">
                      <iframe
                        src={getEvidencePreviewUrl(previewItem.id)}
                        className="w-full h-[50vh] border-0"
                        title="Text Preview"
                      />
                    </div>
                  )}
                </div>

                <div className="p-3 border-t border-vyuh-border-hairline bg-vyuh-surface flex justify-between items-center text-xs font-mono">
                  <span className="text-vyuh-text-muted text-[11px]">
                    SHA-256: {previewItem.sha256_hash}
                  </span>
                  <a
                    href={getEvidenceDownloadUrl(previewItem.id)}
                    className="px-3 py-1 rounded-sm bg-vyuh-accent text-vyuh-canvas font-bold hover:bg-vyuh-accent-hover transition inline-flex items-center space-x-1"
                  >
                    <Download className="w-3 h-3" />
                    <span>DOWNLOAD FILE</span>
                  </a>
                </div>
              </div>
            </div>
          )}
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}

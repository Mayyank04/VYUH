"use client";

import React, { useEffect, useState, useCallback } from "react";
import {
  fetchReportEvidence,
  getEvidenceDownloadUrl,
  getEvidencePreviewUrl,
  requestEvidenceDeletion,
  uploadReportEvidence,
} from "@/lib/evidenceApi";
import { EvidenceCategory, EvidenceItem, IntegrityStatus } from "@/types/evidence";
import {
  AlertTriangle,
  Check,
  Clock,
  Copy,
  Download,
  Eye,
  FileCheck,
  FileText,
  Lock,
  Plus,
  RefreshCw,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  Upload,
  X,
} from "lucide-react";

interface CitizenEvidenceSectionProps {
  reportId: string;
}

const ALLOWED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".webp", ".pdf", ".txt", ".csv", ".eml"];
const MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB

export function CitizenEvidenceSection({ reportId }: CitizenEvidenceSectionProps) {
  const [evidenceList, setEvidenceList] = useState<EvidenceItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [copiedHashId, setCopiedHashId] = useState<string | null>(null);

  // Upload Form State
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [category, setCategory] = useState<EvidenceCategory>("screenshot");
  const [description, setDescription] = useState("");
  const [sourceDescription, setSourceDescription] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [isUploadOpen, setIsUploadOpen] = useState(false);

  // Preview Modal State
  const [previewItem, setPreviewItem] = useState<EvidenceItem | null>(null);

  // Deletion Request Modal State
  const [deletionItem, setDeletionItem] = useState<EvidenceItem | null>(null);
  const [deletionReason, setDeletionReason] = useState("");
  const [isSubmittingDeletion, setIsSubmittingDeletion] = useState(false);

  const loadEvidence = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const items = await fetchReportEvidence(reportId);
      setEvidenceList(Array.isArray(items) ? items : []);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to load evidence artifacts.");
    } finally {
      setIsLoading(false);
    }
  }, [reportId]);

  useEffect(() => {
    loadEvidence();
  }, [loadEvidence]);

  const handleCopyHash = (hash: string, id: string) => {
    navigator.clipboard.writeText(hash);
    setCopiedHashId(id);
    setTimeout(() => setCopiedHashId(null), 2000);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files) return;
    const filesArray = Array.from(e.target.files);

    if (filesArray.length > 5) {
      setErrorMessage("Maximum 5 files can be uploaded in a single batch.");
      return;
    }

    for (const f of filesArray) {
      if (f.size > MAX_FILE_SIZE_BYTES) {
        setErrorMessage(`File '${f.name}' exceeds the 10 MB ceiling limit.`);
        return;
      }
      const ext = "." + f.name.split(".").pop()?.toLowerCase();
      if (!ALLOWED_EXTENSIONS.includes(ext)) {
        setErrorMessage(`File format '${ext}' is not permitted. Prohibited: executables and SVG files.`);
        return;
      }
    }

    setSelectedFiles(filesArray);
    setErrorMessage(null);
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedFiles.length === 0) {
      setErrorMessage("Please select at least one evidence artifact to preserve.");
      return;
    }

    setIsUploading(true);
    setErrorMessage(null);
    setSuccessMessage(null);

    const formData = new FormData();
    selectedFiles.forEach((f) => formData.append("files", f));
    formData.append("category", category);
    if (description.trim()) formData.append("description", description.trim());
    if (sourceDescription.trim()) formData.append("source_description", sourceDescription.trim());

    try {
      await uploadReportEvidence(reportId, formData);
      setSuccessMessage("Evidence artifact(s) successfully preserved and encrypted at rest.");
      setSelectedFiles([]);
      setDescription("");
      setSourceDescription("");
      setIsUploadOpen(false);
      await loadEvidence();
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Evidence upload failed.");
    } finally {
      setIsUploading(false);
    }
  };

  const handleDeletionSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!deletionItem || !deletionReason.trim()) return;

    setIsSubmittingDeletion(true);
    try {
      await requestEvidenceDeletion(deletionItem.id, deletionReason.trim());
      setSuccessMessage(`Deletion request logged for ${deletionItem.evidence_reference}.`);
      setDeletionItem(null);
      setDeletionReason("");
      await loadEvidence();
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to submit deletion request.");
    } finally {
      setIsSubmittingDeletion(false);
    }
  };

  const getIntegrityBadge = (status: IntegrityStatus) => {
    switch (status) {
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

  return (
    <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-4">
      {/* Section Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-vyuh-border-hairline pb-4">
        <div>
          <div className="flex items-center space-x-2">
            <FileCheck className="w-4 h-4 text-vyuh-accent" />
            <h2 className="text-xs font-mono font-bold text-vyuh-text-primary uppercase tracking-wider">
              Secure Evidence Vault & Forensic Artifacts
            </h2>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-vyuh-accent/15 text-vyuh-accent border border-vyuh-accent/30 font-bold">
              PHASE 5
            </span>
          </div>
          <p className="text-xs text-vyuh-text-secondary mt-1">
            Tamper-evident evidence preserved under AES-256-GCM encryption with cryptographic SHA-256 provenance.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setIsUploadOpen(!isUploadOpen)}
          className="text-xs font-mono px-3 py-1.5 rounded-sm bg-vyuh-accent text-vyuh-canvas font-bold hover:bg-vyuh-accent-hover transition inline-flex items-center space-x-1.5 self-start md:self-auto shrink-0"
        >
          {isUploadOpen ? <X className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5" />}
          <span>{isUploadOpen ? "CLOSE UPLOAD" : "PRESERVE NEW EVIDENCE"}</span>
        </button>
      </div>

      {/* Forensic Preservation Security Banner */}
      <div className="p-3.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-xs font-mono space-y-1.5 text-vyuh-text-secondary">
        <div className="flex items-center space-x-2 text-vyuh-text-primary font-bold">
          <Shield className="w-3.5 h-3.5 text-vyuh-accent" />
          <span>FORENSIC INGESTION PROTOCOL & PRIVACY SAFEGUARDS</span>
        </div>
        <p className="text-[11px] leading-relaxed">
          Allowed formats: <strong className="text-vyuh-text-code">{ALLOWED_EXTENSIONS.join(", ")}</strong>. Maximum 10 MB per artifact, up to 5 files per batch. All files undergo strict magic-byte validation and malware signature checks. Executables (.exe, .sh), script payloads, and SVG vectors (stored XSS prevention) are rejected at ingestion boundary.
        </p>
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

      {/* Upload Dropzone Form */}
      {isUploadOpen && (
        <form onSubmit={handleUploadSubmit} className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-mono font-bold text-vyuh-text-primary uppercase">
              Upload Forensic Evidence Artifacts
            </h3>
            <span className="text-[11px] font-mono text-vyuh-text-muted">Max 5 files (≤ 10 MB each)</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                EVIDENCE CATEGORY *
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value as EvidenceCategory)}
                className="w-full bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
              >
                <option value="screenshot">Screenshot (Chat, Payment, Screen)</option>
                <option value="message">SMS / Text Message Transcript</option>
                <option value="email">Raw Email / Header (.eml / .txt)</option>
                <option value="payment_proof">Bank Statement / Transaction Receipt</option>
                <option value="call_record">Call Log / Voicemail Audio Transcript</option>
                <option value="website_capture">Website Capture / Page Dump</option>
                <option value="document">Official Document / PDF Notice</option>
                <option value="social_media">Social Media Post / Profile Export</option>
                <option value="other">Other Digital Artifact</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                SELECT ARTIFACT FILES *
              </label>
              <input
                type="file"
                multiple
                accept=".png,.jpg,.jpeg,.webp,.pdf,.txt,.csv,.eml"
                onChange={handleFileChange}
                className="w-full text-xs font-mono text-vyuh-text-secondary file:mr-3 file:py-1.5 file:px-3 file:rounded-sm file:border file:border-vyuh-border-hairline file:text-xs file:font-mono file:bg-vyuh-elevated file:text-vyuh-text-primary hover:file:border-vyuh-accent cursor-pointer"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                ARTIFACT CONTEXT & DESCRIPTION (OPTIONAL)
              </label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={2}
                placeholder="e.g., Screenshot of urgent WhatsApp message asking for bank account login details."
                className="w-full bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                COLLECTION METHOD & PROVENANCE (OPTIONAL)
              </label>
              <textarea
                value={sourceDescription}
                onChange={(e) => setSourceDescription(e.target.value)}
                rows={2}
                placeholder="e.g., Saved directly from Android device screenshot at 14:15 IST."
                className="w-full bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
              />
            </div>
          </div>

          {selectedFiles.length > 0 && (
            <div className="p-3 bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm space-y-1">
              <span className="text-[11px] font-mono text-vyuh-text-muted uppercase">Selected Artifacts for Cryptographic Preservation:</span>
              <ul className="text-xs font-mono text-vyuh-text-primary space-y-0.5">
                {selectedFiles.map((f, i) => (
                  <li key={i} className="flex justify-between items-center text-[11px]">
                    <span className="truncate max-w-md">{f.name}</span>
                    <span className="text-vyuh-text-muted">{formatFileSize(f.size)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex justify-end space-x-3 pt-2">
            <button
              type="button"
              onClick={() => setIsUploadOpen(false)}
              className="text-xs font-mono px-3 py-1.5 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-border-strong text-vyuh-text-secondary"
            >
              CANCEL
            </button>
            <button
              type="submit"
              disabled={isUploading || selectedFiles.length === 0}
              className="text-xs font-mono px-4 py-1.5 rounded-sm bg-vyuh-accent text-vyuh-canvas font-bold hover:bg-vyuh-accent-hover transition disabled:opacity-50 inline-flex items-center space-x-1.5"
            >
              {isUploading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
              <span>{isUploading ? "ENCRYPTING & PRESERVING..." : "COMMIT TO EVIDENCE VAULT"}</span>
            </button>
          </div>
        </form>
      )}

      {/* Evidence Table */}
      {isLoading ? (
        <div className="py-8 text-center text-xs font-mono text-vyuh-text-muted">
          Loading preserved evidence artifacts...
        </div>
      ) : evidenceList.length === 0 ? (
        <div className="py-8 border border-dashed border-vyuh-border-hairline rounded-sm text-center space-y-2">
          <FileCheck className="w-8 h-8 text-vyuh-text-muted mx-auto opacity-50" />
          <p className="text-xs font-mono text-vyuh-text-secondary font-bold">
            No evidence artifacts attached to this report yet.
          </p>
          <p className="text-[11px] text-vyuh-text-muted max-w-md mx-auto">
            Upload screenshots, payment receipts, or message exports to establish an immutable, verifiable chain of custody for cybersecurity analysts.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto border border-vyuh-border-hairline rounded-sm">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-vyuh-surface border-b border-vyuh-border-hairline text-vyuh-text-muted text-[11px]">
              <tr>
                <th className="py-2.5 px-3">EVIDENCE REF</th>
                <th className="py-2.5 px-3">CATEGORY</th>
                <th className="py-2.5 px-3">ARTIFACT / SIZE</th>
                <th className="py-2.5 px-3">SHA-256 FINGERPRINT</th>
                <th className="py-2.5 px-3">INTEGRITY</th>
                <th className="py-2.5 px-3">SECURITY</th>
                <th className="py-2.5 px-3 text-right">ACTIONS</th>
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
                        {item.sha256_hash.substring(0, 12)}...{item.sha256_hash.substring(56)}
                      </span>
                      <button
                        type="button"
                        onClick={() => handleCopyHash(item.sha256_hash, item.id)}
                        className="p-1 hover:bg-vyuh-surface rounded transition"
                        title="Copy full SHA-256 hash"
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
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-muted inline-flex items-center space-x-1">
                      <Lock className="w-2.5 h-2.5 text-vyuh-accent" />
                      <span>AES-256-GCM</span>
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right">
                    <div className="flex items-center justify-end space-x-1.5">
                      {/* Preview Button */}
                      <button
                        type="button"
                        onClick={() => setPreviewItem(item)}
                        className="p-1.5 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
                        title="Safe in-browser preview"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>

                      {/* Download Button */}
                      <a
                        href={getEvidenceDownloadUrl(item.id)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-1.5 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-accent/60 bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
                        title="Controlled download"
                      >
                        <Download className="w-3.5 h-3.5" />
                      </a>

                      {/* Deletion Request Button */}
                      {!item.deletion_requested ? (
                        <button
                          type="button"
                          onClick={() => setDeletionItem(item)}
                          className="p-1.5 rounded-sm border border-vyuh-border-hairline hover:border-vyuh-verdict-critical/60 bg-vyuh-surface text-vyuh-text-muted hover:text-vyuh-verdict-critical transition"
                          title="Request deletion"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      ) : (
                        <span className="text-[10px] text-vyuh-verdict-critical font-bold px-1.5 py-0.5 bg-vyuh-verdict-critical/15 rounded-sm">
                          DEL REQ
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Preview Modal */}
      {previewItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-3xl w-full max-h-[85vh] flex flex-col shadow-2xl">
            <div className="flex items-center justify-between p-4 border-b border-vyuh-border-hairline bg-vyuh-surface">
              <div className="flex items-center space-x-2">
                <FileCheck className="w-4 h-4 text-vyuh-accent" />
                <span className="text-xs font-mono font-bold text-vyuh-text-primary">
                  PREVIEW: {previewItem.original_filename} ({previewItem.evidence_reference})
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

      {/* Deletion Request Modal */}
      {deletionItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm max-w-md w-full p-5 space-y-4 shadow-2xl">
            <div className="flex items-center space-x-2 text-vyuh-verdict-critical">
              <AlertTriangle className="w-5 h-5 shrink-0" />
              <h3 className="text-xs font-mono font-bold uppercase">
                Request Evidence Deletion ({deletionItem.evidence_reference})
              </h3>
            </div>

            <p className="text-xs text-vyuh-text-secondary leading-relaxed">
              In accordance with data minimization and GDPR/DPDP principles, you can formally request the deletion of your submitted evidence artifact. An assigned cybersecurity analyst will review this request and record an immutable deletion milestone.
            </p>

            <form onSubmit={handleDeletionSubmit} className="space-y-3">
              <div>
                <label className="block text-xs font-mono text-vyuh-text-secondary mb-1">
                  REASON FOR DELETION REQUEST *
                </label>
                <textarea
                  value={deletionReason}
                  onChange={(e) => setDeletionReason(e.target.value)}
                  rows={3}
                  required
                  placeholder="e.g., File contains personal medical details or private banking credentials submitted by mistake."
                  className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs text-vyuh-text-primary font-mono focus:border-vyuh-accent outline-none"
                />
              </div>

              <div className="flex justify-end space-x-3 pt-2">
                <button
                  type="button"
                  onClick={() => setDeletionItem(null)}
                  className="text-xs font-mono px-3 py-1.5 rounded-sm border border-vyuh-border-hairline text-vyuh-text-secondary"
                >
                  CANCEL
                </button>
                <button
                  type="submit"
                  disabled={isSubmittingDeletion || !deletionReason.trim()}
                  className="text-xs font-mono px-4 py-1.5 rounded-sm bg-vyuh-verdict-critical text-white font-bold hover:bg-red-600 transition disabled:opacity-50"
                >
                  {isSubmittingDeletion ? "SUBMITTING..." : "SUBMIT DELETION REQUEST"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

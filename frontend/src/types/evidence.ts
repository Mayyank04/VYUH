/**
 * TypeScript types for Phase 5 Evidence Vault, Cryptographic Preservation, and Chain of Custody.
 */

export type EvidenceCategory =
  | "screenshot"
  | "message"
  | "email"
  | "website_capture"
  | "payment_proof"
  | "call_record"
  | "document"
  | "social_media"
  | "other";

export type EvidenceStatus =
  | "uploading"
  | "preserved"
  | "available"
  | "flagged"
  | "integrity_mismatch"
  | "missing"
  | "deletion_requested"
  | "retention_review"
  | "deleted";

export type IntegrityStatus =
  | "unverified"
  | "verified"
  | "integrity_mismatch"
  | "missing"
  | "error";

export type CustodyAction =
  | "uploaded"
  | "attached_to_incident"
  | "metadata_updated"
  | "preview_requested"
  | "downloaded"
  | "verification_initiated"
  | "verification_completed"
  | "integrity_mismatch_detected"
  | "flagged"
  | "unflagged"
  | "access_denied"
  | "deletion_requested"
  | "deletion_approved"
  | "deleted";

export interface EvidenceCustodyEvent {
  id: string;
  evidence_id: string;
  actor_id: string | null;
  actor_role: string;
  action: CustodyAction | string;
  event_time: string;
  reason: string | null;
  previous_event_hash: string;
  event_hash: string;
  sequence_number: number;
  details: string | null;
}

export interface EvidenceItem {
  id: string;
  evidence_reference: string;
  incident_id: string;
  uploader_id: string | null;
  uploader_role: string;
  original_filename: string;
  file_extension: string;
  detected_mime_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  is_encrypted: boolean;
  encryption_algorithm: string;
  evidence_category: EvidenceCategory;
  description: string | null;
  source_description: string | null;
  collection_method: string;
  status: EvidenceStatus;
  integrity_status: IntegrityStatus;
  last_verified_at: string | null;
  redaction_state: string;
  flagged: boolean;
  flag_reason: string | null;
  deletion_requested: boolean;
  deletion_request_reason: string | null;
  deletion_requested_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface EvidenceItemDetail extends EvidenceItem {
  incident_reference?: string | null;
  preview_supported: boolean;
  custody_events: EvidenceCustodyEvent[];
}

export interface EvidenceVerificationResult {
  evidence_id: string;
  evidence_reference: string;
  integrity_status: IntegrityStatus;
  ingestion_sha256: string;
  calculated_sha256: string | null;
  verification_time: string;
  message: string;
  is_verified: boolean;
}

export interface CustodyChainVerificationResult {
  evidence_id: string;
  evidence_reference: string;
  is_chain_intact: boolean;
  total_events: number;
  issues: string[];
  verified_at: string;
}

export interface EvidenceListResponse {
  items: EvidenceItem[];
  total: number;
  page: number;
  page_size: number;
}

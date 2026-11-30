# VYUH Evidence Vault API Reference

**Base Prefix:** `/api/v1`  
**Security Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Strict-Transport-Security`, `Content-Security-Policy`  
**CSRF Protection:** Required on all state-changing endpoints (`POST`, `PATCH`, `DELETE`) via `X-CSRF-Token` header.  

---

## 1. Citizen Endpoints

### 1.1 Upload Evidence Artifacts
- **Endpoint:** `POST /api/v1/reports/{report_id}/evidence`
- **Auth:** Citizen (must be report owner) or Analyst/Admin
- **Headers:** `X-CSRF-Token: <token>`
- **Content-Type:** `multipart/form-data`
- **Parameters:**
  - `files`: 1 to 5 files (≤ 10 MB each, `.png`, `.jpg`, `.jpeg`, `.webp`, `.pdf`, `.txt`, `.csv`, `.eml`)
  - `category`: `EvidenceCategory` (default: `other`)
  - `description`: Optional text context
  - `source_description`: Optional provenance description
- **Response:** `201 Created` with `list[EvidenceItemResponse]`

### 1.2 List Report Evidence
- **Endpoint:** `GET /api/v1/reports/{report_id}/evidence`
- **Auth:** Citizen (owner) or Analyst/Admin
- **Response:** `200 OK` with `list[EvidenceItemResponse]`

### 1.3 Get Evidence Detail
- **Endpoint:** `GET /api/v1/evidence/{evidence_id}`
- **Auth:** Citizen (owner) or Analyst/Admin
- **Response:** `200 OK` with `EvidenceItemDetailResponse`

### 1.4 Safe Preview Evidence
- **Endpoint:** `GET /api/v1/evidence/{evidence_id}/preview`
- **Auth:** Citizen (owner) or Analyst/Admin
- **Response:** Binary stream with `Content-Disposition: inline; filename="..."` and `X-Content-Type-Options: nosniff`

### 1.5 Download Evidence Attachment
- **Endpoint:** `GET /api/v1/evidence/{evidence_id}/download`
- **Auth:** Citizen (owner) or Analyst/Admin
- **Response:** Binary stream with `Content-Disposition: attachment; filename="..."`

### 1.6 Request Evidence Deletion
- **Endpoint:** `POST /api/v1/evidence/{evidence_id}/deletion-request`
- **Auth:** Citizen (owner) or Analyst/Admin
- **Payload:** `{"reason": "Contains sensitive private information..."}`
- **Response:** `200 OK` with updated `EvidenceItemResponse`

---

## 2. Analyst Endpoints

### 2.1 Global Evidence Inventory
- **Endpoint:** `GET /api/v1/analyst/evidence`
- **Auth:** Analyst or Administrator (`require_analyst`)
- **Query Parameters:**
  - `page`: int (default 1)
  - `page_size`: int (default 20, max 100)
  - `status`: Filter by `EvidenceStatus`
  - `integrity_status`: Filter by `IntegrityStatus`
  - `category`: Filter by `EvidenceCategory`
  - `search`: Search reference code, filename, or SHA-256
- **Response:** `200 OK` with `EvidenceListResponse`

### 2.2 Get Evidence Item Details
- **Endpoint:** `GET /api/v1/analyst/evidence/{evidence_id}`
- **Auth:** Analyst or Administrator
- **Response:** `200 OK` with `EvidenceItemDetailResponse`

### 2.3 Trigger Cryptographic Integrity Check
- **Endpoint:** `POST /api/v1/analyst/evidence/{evidence_id}/verify`
- **Auth:** Analyst or Administrator
- **Headers:** `X-CSRF-Token: <token>`
- **Response:** `200 OK` with `EvidenceVerificationResultResponse`

### 2.4 Verify Chain of Custody Linkage
- **Endpoint:** `GET /api/v1/analyst/evidence/{evidence_id}/custody`
- **Auth:** Analyst or Administrator
- **Response:** `200 OK` with `CustodyChainVerificationResponse` (`is_chain_intact`, `total_events`, `issues`)

### 2.5 Update Evidence Metadata
- **Endpoint:** `PATCH /api/v1/analyst/evidence/{evidence_id}/metadata`
- **Auth:** Analyst or Administrator
- **Payload:**
  - `category`: Optional new `EvidenceCategory`
  - `description`: Optional updated description
  - `source_description`: Optional provenance
  - `reason`: Mandatory audit rationale
- **Response:** `200 OK` with `EvidenceItemResponse`

### 2.6 Flag Evidence
- **Endpoint:** `POST /api/v1/analyst/evidence/{evidence_id}/flag`
- **Auth:** Analyst or Administrator
- **Payload:** `{"reason": "Potential active malware payload..."}`
- **Response:** `200 OK` with `EvidenceItemResponse`

### 2.7 Unflag Evidence
- **Endpoint:** `POST /api/v1/analyst/evidence/{evidence_id}/unflag`
- **Auth:** Analyst or Administrator
- **Payload:** `{"reason": "Payload defanged and analyzed..."}`
- **Response:** `200 OK` with `EvidenceItemResponse`

### 2.8 Execute Permanent Forensic Deletion
- **Endpoint:** `POST /api/v1/analyst/evidence/{evidence_id}/deletion`
- **Auth:** Analyst or Administrator
- **Payload:** `{"reason": "Approved citizen deletion request..."}`
- **Response:** `200 OK` with `EvidenceItemResponse`

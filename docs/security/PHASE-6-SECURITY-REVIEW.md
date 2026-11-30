# VYUH Phase 6 Security & Threat Modeling Review
**ThreatGraph Intelligence Canvas Security Evaluation**
*Date: 2026-11-30 | Status: PASSED (Zero Vulnerabilities)*

---

## 1. Security Architecture Summary

Phase 6 introduces the ThreatGraph engine, connecting cross-incident indicators into an interactive, explainable graph. The security review evaluates authentication boundaries, RBAC authorization, algorithmic denial-of-service resilience, data poisoning protections, and sensitive data leakage.

---

## 2. Threat Modeling & Mitigations

### 2.1 Unauthorized Cross-Incident Intelligence Access (Horizontal Privilege Escalation)
- **Threat:** A citizen reporting a single phishing SMS attempts to inspect ThreatGraph to view other citizens' fraud reports, victim contact details, or cross-incident links.
- **Mitigation:**
  - Strict FastAPI dependency `require_role(["analyst", "admin"])` wraps all `/api/v1/analyst/threatgraph` endpoints.
  - Citizens requesting any ThreatGraph endpoint receive an immediate `403 Forbidden` response.
  - Verified by automated regression tests in `test_threatgraph.py::test_analyst_threatgraph_rbac_citizen_forbidden`.

### 2.2 Algorithmic Denial of Service (Graph Traversal Explosion)
- **Threat:** Malicious actor or analyst executes recursive deep-graph queries (e.g., depth 50) causing exponential memory allocation ($O(b^d)$) and CPU starvation on developer hardware.
- **Mitigation:**
  - Traversal depth is strictly capped at `depth <= 3`.
  - Frontier nodes capped at `max_nodes <= 150`.
  - Edge frontier capped at `max_edges <= 300`.
  - In-memory visited-set prevents circular loops and infinite cycles.
  - Queries execute in `< 15ms` under benchmark conditions.

### 2.3 Graph Poisoning & Indicator Stuffing
- **Threat:** Fraudster submits millions of garbage URLs or fake indicator strings to degrade graph performance and create spurious entity links.
- **Mitigation:**
  - Canonical normalization rejects malformed inputs and strips tracking parameters.
  - Sensitive data filter (`is_sensitive_data`) blocks OTPs, PAN cards, and passwords.
  - Pairwise `co_occurs_in_report` links require authentic incident reports.
  - Analysts have full authority to dismiss links (`is_dismissed = true`) and mark entities as `false_positive`.

### 2.4 PII & Sensitive Credential Leakage
- **Threat:** Phishing messages containing victim OTPs, PINs, or bank passwords accidentally get ingested into ThreatGraph and displayed across analyst workstations.
- **Mitigation:**
  - `is_sensitive_data` regex engine actively detects and excludes OTPs, card numbers (Luhn checked), CVVs, and Aadhaar numbers.
  - Indicators are defanged in storage and display (`safe_display_value`, `safe_label`).
  - Raw credentials are never extracted into entity nodes.

---

## 3. Transaction Safety & Merge Integrity

Entity merges execute within an atomic database transaction:
- The subsumed entity is soft-marked as `merged`.
- All foreign keys (`observations`, `relationships`) are repointed.
- Duplicate edges and self-loops are identified and pruned.
- Pre-merge state snapshot is preserved in `entity_merge_history` allowing full rollback.
- An immutable `AuditLog` entry is recorded.
- If any step fails, the transaction rolls back cleanly with zero orphaned pointers.

---

## 4. Verification & Audit Results

| Security Test Case | Test Location | Result |
|---|---|---|
| Citizen RBAC Rejection (403) | `test_threatgraph.py::test_analyst_threatgraph_rbac_citizen_forbidden` | PASS |
| Analyst Authorization (200) | `test_threatgraph.py::test_analyst_threatgraph_canvas_endpoint` | PASS |
| Sensitive Data Exclusion | `test_threatgraph.py::test_sensitive_data_exclusion` | PASS |
| Canonical Domain Normalization | `test_threatgraph.py::test_domain_normalization` | PASS |
| Canonical URL Normalization | `test_threatgraph.py::test_url_normalization` | PASS |
| Transactional Merge Safeguards | `test_threatgraph.py::test_entity_merge_transaction` | PASS |
| Shortest Path Explainability | `test_threatgraph.py::test_shortest_path_service` | PASS |
| Common Neighbor Discovery | `test_threatgraph.py::test_common_neighbors_service` | PASS |
| Full Backend Test Suite (64 tests) | `pytest backend/tests/` | 64/64 PASS |
| Full Frontend Test Suite (25 tests) | `vitest run` | 25/25 PASS |
| Production Build Verification | `next build` | 14/14 STATIC PASS |

**Final Recommendation:** Phase 6 ThreatGraph meets all security, privacy, and architectural criteria for production readiness.

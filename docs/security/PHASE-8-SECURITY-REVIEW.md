# VYUH Phase 8 — Security & Privacy Review

1. **Strict RBAC Isolation:** All `/api/v1/analyst/risk/*` endpoints enforce `require_analyst`. Citizen accounts cannot view calculation traces, override history, or entity/campaign risk dossiers (`403 Forbidden`).
2. **Zero External Network Calls:** The Risk Engine operates 100% locally on Apple Silicon M4 without outbound APIs, DNS lookups, or external threat feeds.
3. **Bounded Graph Traversal:** Entity risk evaluation bounds linked incident queries to 25 records and never performs recursive multi-hop score propagation.
4. **Immutable Audit & Override Integrity:** Analyst overrides never overwrite `composite_score` or `risk_band`. Every override, restoration, dispute, reassessment, and reconciliation is recorded in `risk_overrides` and `audit_logs`.
5. **Non-Attribution & Limitations:** Every assessment persists `limitations_text` explicitly stating that deterministic scores are triage aids, not legal proof, criminal attribution, or a guarantee of safety.

# VYUH Phase 10 — Security & Privacy Review

- **RBAC & Organization Isolation:** Citizens are blocked (`403 Forbidden`) across all `/api/v1/analyst/response/*` endpoints. Organization-scoped cases enforce active `OrganizationMembership` for non-admin analysts.
- **No Sensitive Credential Collection:** Financial fraud guidance explicitly warns victims never to share OTPs, UPI PINs, CVVs, or full card details.
- **Immutable Audit Trail:** All case creations, transitions, incident links, task completions, approval requests/decisions, manual action records/verifications, and guidance handoffs write to `response_timeline_events` and `audit_logs`.

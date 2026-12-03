# VYUH Phase 10 — Response Governance, Approvals, Verification & Victim Guidance Policy

1. **Zero Automated Execution:** VYUH never executes IP/domain blocks, DNS/firewall changes, account suspensions, password resets, or automated victim/law-enforcement messages.
2. **No Self-Approval:** `ResponseApproval` strictly rejects `requested_by_id == approver.id`. Approval decisions require a rationale ($\ge 10$ chars) and expire automatically after `expires_at`.
3. **Separate Execution & Verification:** Recording a manual external action sets `verification_status="pending_verification"`. Transitioning to `verified` requires verification notes ($\ge 10$ chars) or an `evidence_reference`.
4. **Circular Dependency Protection:** `ResponseService.add_task_dependency` traverses the dependency chain to reject self-links and cycles.
5. **Victim Protection Boundaries:** Guidance templates use verified official Indian resources (`https://cybercrime.gov.in`, Helpline `1930`, `https://www.cert-in.org.in`) and explicitly state that VYUH never promises fund recovery or account restoration.

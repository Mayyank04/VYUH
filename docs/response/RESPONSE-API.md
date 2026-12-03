# VYUH Phase 10 — Response Desk API Reference

All endpoints are mounted under `/api/v1/analyst/response` and enforce `require_analyst` (`403 Forbidden` for citizens, `401 Unauthorized` for unauthenticated callers). Playbook creation/publication requires `require_administrator`.

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/overview` | Database-backed counts of open cases, critical cases, pending approvals, blocked/overdue tasks, and pending verifications. |
| `GET` | `/playbooks` | Lists versioned human-in-the-loop playbooks (seeds defaults on first query). |
| `POST` | `/playbooks` | Creates a new draft playbook version (Administrator only). |
| `POST` | `/playbooks/{playbook_id}/publish` | Publishes a draft playbook version (immutable once published, Administrator only). |
| `GET` | `/cases` | Paginated response cases filterable by `status` and `priority`. |
| `POST` | `/cases` | Creates a response case linked to 1+ incidents and optional published playbook snapshot. |
| `GET` | `/cases/{case_id}` | Full case dossier with tasks, approvals, manual actions, guidance, timeline, and risk/intel context. |
| `POST` | `/cases/{case_id}/transition` | Governed lifecycle transition with mandatory rationale and containment/resolution guards. |
| `POST` | `/cases/{case_id}/incidents` | Links an additional incident report (prevents duplicates). |
| `DELETE` | `/cases/{case_id}/incidents/{incident_id}` | Unlinks an incident report with mandatory rationale. |
| `POST` | `/cases/{case_id}/playbook-steps` | Marks a playbook step completed/incomplete by a human analyst. |
| `POST` | `/cases/{case_id}/tasks` | Creates a response task with optional dependency, approval, and evidence requirements. |
| `POST` | `/tasks/{task_id}/dependency` | Adds a task dependency with circular dependency cycle rejection. |
| `POST` | `/tasks/{task_id}/complete` | Completes a task after verifying dependencies, approval, and evidence requirements. |
| `POST` | `/cases/{case_id}/approvals` | Requests human authorization for a consequential action. |
| `POST` | `/approvals/{approval_id}/decide` | Approves or rejects a pending request (enforces no self-approval and expiration check). |
| `POST` | `/cases/{case_id}/actions` | Records an external manual action performed outside VYUH (`pending_verification`). |
| `POST` | `/actions/{action_id}/verify` | Verifies a manual action (`verified`, `failed`, `inconclusive`). |
| `POST` | `/cases/{case_id}/guidance` | Prepares category-mapped victim protection guidance with verified official resources. |
| `POST` | `/guidance/{guidance_id}/handoff` | Updates manual guidance handoff status (`handed_off`, `acknowledged`). |

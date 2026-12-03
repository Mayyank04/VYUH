# VYUH Phase 12 — User Journey Validation

| Role | Route / Flow | Status | Notes |
| :--- | :--- | :---: | :--- |
| **Citizen** | Register / Login (`/register`, `/login`) | Verified | Argon2id + HttpOnly session + CSRF cookie. |
| **Citizen** | Threat Scanner (`/scanner`) | Verified | Static zero-network URL/message evaluation + non-clickable IOCs. |
| **Citizen** | Incident Intake & Evidence (`/reports`, `/reports/[id]`) | Verified | 4-step intake, `DataMinimizer` secret scrubbing, AES-256-GCM evidence upload. |
| **Citizen** | Privacy & Settings (`/privacy`, `/settings`) | Verified | Data minimization charter & profile management. |
| **Analyst** | Triage Queue & Dossier (`/analyst/reports`, `/analyst/reports/[id]`) | Verified | Status workflow, duplicate correlation, embedded Risk Dossier. |
| **Analyst** | Evidence Vault (`/analyst/evidence`) | Verified | SHA-256 verification & hash-linked Chain of Custody. |
| **Analyst** | ThreatGraph Canvas (`/analyst/threatgraph`) | Verified | Entity resolution, 2-hop graph, embedded Entity Risk Dossier. |
| **Analyst** | Campaign Analysis (`/analyst/campaigns`) | Verified | Deterministic clustering, generic infra exclusion, split/merge, Risk tab. |
| **Analyst** | Risk Intelligence (`/analyst/risk`) | Verified | Multi-dimensional scores, calculation trace, overrides without score mutation. |
| **Analyst** | External Intelligence (`/analyst/intelligence`, `/settings/intelligence`) | Verified | Opt-in privacy preview, consent gate, disagreement display. |
| **Analyst** | Response Desk (`/analyst/response`) | Verified | Case lifecycle, playbooks, tasks, non-self-approvals, manual actions, victim guidance. |
| **Admin** | Playbook Management (`/api/v1/analyst/response/playbooks`) | Verified | Draft creation, immutable publication, RBAC isolation. |

# ThreatGraph Relationship Model & Taxonomy
**Relationship Types, Confidence Scoring, and Analyst Review Lifecycle**
*Phase 6 Specification*

---

## 1. Overview

Relationships represent links between entities in ThreatGraph. VYUH strictly mandates that **no edge may exist without an explainable provenance string**. Black-box or arbitrary numerical link scores are prohibited.

---

## 2. Relationship Taxonomy

ThreatGraph defines 12 standard relationship types (`GraphRelationshipType` enum):

| Relationship Type | Directionality | Typical Endpoints | Semantics / Purpose |
|---|---|---|---|
| `observed_in_report` | Directed | Entity -> Incident | Direct observation of an indicator in a citizen incident report |
| `observed_in_scan` | Directed | Entity -> Scan | Detection of an indicator during automated threat scanning |
| `supported_by_evidence`| Directed | Entity -> Evidence | Cryptographically preserved file or screenshot evidencing the indicator |
| `uses_domain` | Directed | URL -> Domain | Extraction of host domain from a malicious web URL |
| `uses_ip` | Directed | Domain -> IPv4/6 | DNS A/AAAA resolution from domain to hosting server IP |
| `contacts_phone` | Directed | Incident -> Phone | Communication channel used during fraud attempt |
| `uses_email` | Directed | Incident -> Email | Phishing sender address or reply-to mailbox |
| `impersonates_brand` | Directed | Entity -> Brand | Fraudulent branding, logos, or spoofed organization identity |
| `shares_identifier` | Bidirectional | Entity <-> Entity | High-confidence linkage via shared financial address (UPI, crypto, bank) |
| `co_occurs_in_report`| Bidirectional | Entity <-> Entity | Co-occurrence of multiple indicators within the same incident report |
| `analyst_linked` | Bidirectional | Entity <-> Entity | Manual assertion established during analyst investigation |
| `analyst_dismissed` | Bidirectional | Entity <-> Entity | False positive link reviewed and dismissed by analyst |

---

## 3. Relationship Origins & Confidence Rationale

Every relationship record stores its originating context (`origin` field):
- `deterministic_extraction`: Syntactically derived from structured records (e.g., extracting the domain from a fully-qualified URL). Confidence is `high`.
- `infrastructure_co_occurrence`: Observed together within an incident report or threat scan. Confidence is `medium`.
- `analyst_asserted`: Created through manual analyst linkage with an explicit rationale. Confidence is `high`.

### Mandatory Confidence Explanations
Every edge requires a `confidence_explanation` string explaining the relationship in plain language.
Examples:
- *"Domain fake-sbi-portal.com was extracted from reported phishing URL https://fake-sbi-portal.com/login."*
- *"Indicator co-occurred alongside UPI ID fraudster@okaxis in incident VYUH-2026-000101."*
- *"Domain fake-bank.com resolves to IP 198.51.100.42 via DNS A record."*

---

## 4. Analyst Review Lifecycle

Relationships support three review states:
1. `unreviewed`: Default state for newly synchronized or automated relationships.
2. `confirmed`: Validated by a cybersecurity analyst as authentic threat correlation.
3. `dismissed`: Flagged by an analyst as a spurious correlation or false positive.

### Dismissal Behavior
- When an edge is dismissed (`POST /api/v1/analyst/threatgraph/relationships/{id}/review` with `review_state: "dismissed"`), `is_dismissed` is set to `true`.
- Dismissed edges are hidden from canvas views by default to maintain clean intelligence visualizations.
- Analysts can toggle `include_dismissed=true` in query parameters to audit past false positive dismissals.
- Every review state transition generates an immutable `AuditLog` entry recording the analyst's identity and justification.

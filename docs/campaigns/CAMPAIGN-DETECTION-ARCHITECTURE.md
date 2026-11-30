# VYUH Campaign Candidate Detection Architecture
**Phase 7 Flagship Technical Specification**
*Status: Verified & Production-Ready*

---

## 1. Executive Overview

Phase 7 introduces the **Campaign Candidate Detection Engine**, elevating VYUH from entity-level graph linking into a **cross-incident threat pattern discovery platform**.

The system enables cybersecurity analysts to:
1. Automatically discover unreviewed **Campaign Candidates** by clustering incident reports that share high-specificity threat infrastructure.
2. Filter out deceptive common infrastructure (CDNs, public email providers, URL shorteners, messaging roots) to prevent false-positive mega-clusters.
3. Review, confirm, reject, or monitor candidate clusters with **mandatory analyst rationale** and immutable audit logging.
4. Synthesize reproducible, plain-English **Candidate Explanations** that state the exact empirical observations while explicitly communicating investigative boundaries and limitations.

---

## 2. Architectural Principles & Constraints

### 2.1 Deterministic Graph Clustering vs. Machine Learning
VYUH operates under a ₹0 infrastructure budget on Apple Silicon M4 (16 GB RAM). Rather than using opaque, unverified machine learning or LLM-based hallucinated attributions, Campaign Detection is:
- **100% Deterministic:** Every candidate is formed through reproducible rule evaluations over canonical graph entities and relationships.
- **Explainable by Design:** Every cluster retains a set of structured explanations documenting the primary pivot observable, supporting entities, and explicit limitations.
- **Investigative Hypothesis:** An unreviewed cluster is treated strictly as a `CANDIDATE` hypothesis. Confirmation requires human analyst validation.
- **Zero Criminal Attribution:** The system groups technical observables and infrastructure patterns; it never labels individuals, phone owners, or citizens as criminals.

---

## 3. High-Level Detection Pipeline

```
+-----------------------------------------------------------------------------------------+
|                                1. Ingestion & Graph Sync                                |
|  - Citizen Reports (Phase 4), Scans (Phase 3), Evidence (Phase 5)                       |
|  - Normalized into GraphEntities & GraphRelationships (Phase 6)                         |
+-----------------------------------------------------------------------------------------+
                                             |
                                             v
+-----------------------------------------------------------------------------------------+
|                            2. Candidate Pivot Evaluation                                |
|  - Query active Incident-to-Entity relationships within time window (e.g. 90 days)       |
|  - Map entities to distinct connected Incident Reports                                  |
|  - Filter for entities linked to >= 2 independent reports                               |
+-----------------------------------------------------------------------------------------+
                                             |
                                             v
+-----------------------------------------------------------------------------------------+
|                        3. False-Positive Rule Filtering Engine                          |
|  - Evaluate Signal Specificity (HIGH vs. MODERATE vs. LOW vs. GENERIC_INFRASTRUCTURE)   |
|  - Generic Email (gmail.com), URL Shorteners (bit.ly), Cloud IPs (8.8.8.8) DISQUALIFIED  |
|  - Groups sharing ONLY generic infrastructure increment `groups_rejected_by_rules`      |
+-----------------------------------------------------------------------------------------+
                                             |
                                             v
+-----------------------------------------------------------------------------------------+
|                        4. Idempotent Candidate Generation/Update                        |
|  - Compute stable deduplication signature: `f"{pivot_type}:{pivot_normalized_key}"`     |
|  - If existing: Update incident memberships and timestamps (preserve CONFIRMED status)   |
|  - If new: Generate `VYUH-CMP-YYYY-XXXXXX` with neutral title and `CANDIDATE` status     |
+-----------------------------------------------------------------------------------------+
                                             |
                                             v
+-----------------------------------------------------------------------------------------+
|                        5. Candidate Explanation Synthesis                               |
|  - Generate `CampaignCandidateExplanation` referencing actual report IDs and entities   |
|  - Attach explicit limitations (no legal attribution, infrastructure correlation only)   |
+-----------------------------------------------------------------------------------------+
```

---

## 4. Deduplication & Idempotency Invariants

To avoid inflating cluster counts across automated or manual reconciliation runs:
1. **Stable Signature:** Each candidate cluster is keyed by its primary pivot entity (`dedup_signature = f"{pivot_entity.entity_type}:{pivot_entity.normalized_key}"`).
2. **Preservation of Analyst Decisions:** If an analyst has marked a cluster as `CONFIRMED` or `MONITORING`, subsequent detection runs do not overwrite the status back to `CANDIDATE`. They simply update incident memberships, counts, and observation timestamps.
3. **Audit History:** Every run records a `CampaignDetectionRun` containing duration, candidate counts, and rejected group counts.

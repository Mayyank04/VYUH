# VYUH — Competition Judging Q&A (32 Questions & Answers)

### Architecture & Philosophy
1. **Q: Why is VYUH built local-first with a ₹0 infrastructure budget?**  
   **A:** Cyber fraud response teams, student CERTs, and community clinics often lack cloud budgets and cannot upload sensitive victim evidence to third-party SaaS platforms. Running locally on Apple Silicon / standard laptops with SQLite and local AES-256-GCM storage removes cost and data-residency barriers while remaining PostgreSQL-compatible.
2. **Q: How does VYUH differ from a generic SIEM or incident ticketing tool?**  
   **A:** Ticketing tools track isolated reports; VYUH connects fragmented citizen reports through deterministic entity resolution (ThreatGraph), clusters campaigns around high-specificity pivots, preserves cryptographic evidence custody, and coordinates human-approved victim protection in one unified workflow.
3. **Q: Why use FastAPI + Next.js 15 instead of a monolithic template?**  
   **A:** Separating the typed Pydantic/SQLAlchemy intelligence engine from the React/Next.js workstation allows strict API validation, clean RBAC boundaries, and independent testing (`pytest` + `vitest`).
4. **Q: Can VYUH scale beyond SQLite?**  
   **A:** Yes. All models use standard SQLAlchemy 2.0 types and Alembic migrations compatible with PostgreSQL, and `DATABASE_URL` can be switched via environment configuration.

### Privacy & Security
5. **Q: How does VYUH protect victim PII during reporting?**  
   **A:** The `privacy_validator` service scans report text for Aadhaar, PAN, card numbers, phone numbers, and emails, redacting or flagging sensitive tokens (`6/6` verified in Phase 11 evaluation) and requiring explicit reporter consent before persistence.
6. **Q: How are evidence files protected at rest?**  
   **A:** Every uploaded file is encrypted using `AES-256-GCM` authenticated encryption with unique nonces, stored outside the public web root, and paired with a SHA-256 hash of the plaintext.
7. **Q: Does VYUH use Hyperledger Fabric or a blockchain for Chain of Custody?**  
   **A:** No—and we explicitly document that. VYUH uses an append-only, SHA-256 hash-linked ledger (`evidence_custody_events` storing `previous_event_hash` and `event_hash`) in SQLAlchemy. This provides local tamper-evidence with zero external node overhead.
8. **Q: What happens if someone tampers with an encrypted evidence file or a custody row?**  
   **A:** AES-256-GCM authentication fails on decryption, SHA-256 verification flags a mismatch (`integrity_status`), and walking the hash-linked custody chain detects any broken `previous_event_hash` link.
9. **Q: How does VYUH prevent SSRF when analysts query External Intelligence?**  
   **A:** Outbound requests pass through strict URL/IP validation blocking loopback (`127.0.0.0/8`), link-local (`169.254.0.0/16`), RFC1918 private networks, and DNS-rebinding resolutions, and external calls only run on explicit manual analyst action.
10. **Q: How are roles separated in VYUH?**  
    **A:** Four roles (`citizen`, `analyst`, `lead_analyst`, `administrator`) enforce least privilege. Citizens cannot view other users' reports, ThreatGraph, Campaigns, or Response Desk internals; Lead Analysts are required to approve high-impact remediation actions.

### Threat Scanner & Explainability
11. **Q: Why does VYUH use a deterministic rule-based Threat Scanner instead of an LLM or deep neural network?**  
    **A:** Deterministic rules run in `~0.01 ms` locally with zero GPU/API cost, never hallucinate, and provide exact rule-level explanations (`WHY` a URL or message was flagged) that analysts and victims can audit.
12. **Q: What were the Threat Scanner's exact benchmark results in Phase 11?**  
    **A:** On the N=30 synthetic URL + message benchmark (`research/run_evaluation.py`, threshold >= 40), VYUH achieved `Precision = 1.000`, `Recall = 0.600`, `F1 = 0.750`, and `FPR = 0.000` (`TP=9, FP=0, TN=15, FN=6`).
13. **Q: Why is Recall 0.600 and how do you handle false negatives?**  
    **A:** We tuned the baseline threshold conservatively (`FPR = 0.000`) to avoid crying wolf on legitimate links. Subtle social-engineering lures without overt keyword/TLD signals require analyst triage and cross-incident ThreatGraph correlation, which is explicitly documented in `KNOWN-LIMITATIONS.md`.

### ThreatGraph & Campaign Detection
14. **Q: How does ThreatGraph avoid clustering unrelated incidents that both mention `gmail.com`?**  
    **A:** VYUH implements generic-infrastructure dampening (`is_generic_infrastructure = True`), flagging commodity email, telecom, or URL-shortener providers so they are excluded as primary campaign pivots.
15. **Q: Does Campaign Detection claim legal attribution (e.g., naming a threat actor group)?**  
    **A:** No. Campaign explanations explicitly state that shared technical indicators show operational overlap, not legal attribution, and require human analyst confirmation (`CampaignStatus.CONFIRMED`).
16. **Q: How does entity normalization handle defanged URLs or mixed-case UPI handles?**  
    **A:** Indicators are canonicalized (lowercasing, defang stripping for `normalized_value`, and safe `[.]` defanging for `defanged_value` display) before `GraphEntity` resolution.

### Risk Engine & External Intelligence
17. **Q: How do we know the Risk Engine is deterministic?**  
    **A:** Phase 11 ran 50 repeated evaluations on identical inputs (`research/run_evaluation.py`), producing `1` unique score and `1` unique SHA-256 input fingerprint (`50/50` identical).
18. **Q: What factors feed into the composite Risk Score?**  
    **A:** Incident severity, financial loss, indicator specificity, ThreatGraph connectivity, campaign confirmation status, and opt-in external intelligence corroboration—each recorded in `RiskFactorBreakdown` with its exact weight and contribution.
19. **Q: Does VYUH automatically send victim data to external threat-intel APIs?**  
    **A:** Never. External intelligence is strictly opt-in, manually triggered by an analyst, and sends only sanitized technical indicators (never raw victim narratives or PII).
20. **Q: What if no external API keys are configured in the local demo?**  
    **A:** VYUH degrades gracefully: local scanning, ThreatGraph, Campaign Detection, Risk Scoring, Evidence Vault, and Response Desk all operate 100% offline.

### Response Desk & Human-in-the-Loop
21. **Q: Why doesn't VYUH automatically block domains or freeze bank accounts?**  
    **A:** Automated external actions risk false-positive harm and exceed legal authority. VYUH enforces a human-in-the-loop model: analysts prepare tasks, Lead Analysts approve high-impact actions, and external notices (e.g., to registrars or banks) are executed manually and logged with verification evidence.
22. **Q: How does VYUH help the victim directly?**  
    **A:** Analysts prepare structured, localized `VictimGuidanceRecord`s (e.g., India Cybercrime Helpline `1930` and `cybercrime.gov.in` steps for UPI fraud) and mark handoff status, which the citizen can view safely in their portal.

### Testing, Performance & Deployment
23. **Q: How fast does VYUH run on a consumer laptop?**  
    **A:** On Apple Silicon M4 (16 GB RAM), Phase 11 benchmarks measured median latencies of `0.0117 ms` (URL scan), `0.0072 ms` (message scan), `0.0078 ms` (privacy validator), `0.0238 ms` (risk engine), and `0.0200 ms` (64 KB AES-256-GCM encryption).
24. **Q: How many automated tests verify the platform?**  
    **A:** `93` backend `pytest` tests (including dedicated Phase 11 security tests in `tests/security/test_phase11_security.py`) and `39` frontend `vitest` tests across `10` test files, plus clean TypeScript (`tsc --noEmit`), Ruff linting, and `next build` (`19/19` pages).
25. **Q: Is the demo data real victim data?**  
    **A:** No. All demo records in `demo/seed_demo.py` use strictly synthetic `.example` domains, `@vyuh.example` accounts, and fictional INR amounts, and `--reset-demo` removes only demo records.
26. **Q: What happens if a judge runs `demo/seed_demo.py` twice?**  
    **A:** It is idempotent—detecting `VYUH-2026-DEMO01` and skipping duplicate insertion cleanly.
27. **Q: Can VYUH be deployed on Vercel?**  
    **A:** A multi-service `vercel.json` configuration (`backend` FastAPI + `frontend` Next.js) is included in the repository root for optional cloud preview, while local-first execution remains the primary documented path.
28. **Q: What are VYUH's honest limitations right now?**  
    **A:** Rule-based scanner recall (`0.600`) misses novel zero-day lures without known patterns; external intel adapters require user-supplied API keys for live lookups; and SQLite is single-writer (use PostgreSQL for multi-analyst concurrency).
29. **Q: How does VYUH handle CSRF and XSS?**  
    **A:** Backend enforces CSRF token validation on state-changing cookie-authenticated endpoints, security headers, and strict Pydantic input validation; React escapes rendered text by default and defangs indicators.
30. **Q: What is the single most important takeaway for a judge?**  
    **A:** VYUH proves you do not need expensive cloud AI or opaque black-box scores to connect cyber-fraud campaigns, preserve court-ready cryptographic evidence, and coordinate human-led victim protection—it runs deterministically, locally, and explainably on a single laptop for ₹0.
31. **Q: What is next on the roadmap after Phase 12?**  
    **A:** Expanding multilingual victim guidance templates, adding optional local STIX/TAXII export bundles for CERT interoperability, and growing the labeled evaluation corpus for scanner recall tuning.
32. **Q: Where can I inspect the exact Phase 11 security audit and benchmark code?**  
    **A:** In `backend/tests/security/test_phase11_security.py`, `research/run_evaluation.py`, and `docs/release/FINAL-RELEASE-REPORT.md`.

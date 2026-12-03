# VYUH — Known Limitations & Scope Boundaries

This document states the honest technical and operational limitations of the VYUH Phase 12 release.

1. **Rule-Based Threat Scanner Recall (`0.600` on N=30 Synthetic Benchmark):**
   - VYUH's Threat Scanner uses deterministic heuristic rules rather than an ML/LLM classifier. It achieved `1.000` precision (`0.000` false-positive rate) at threshold `>= 40`, meaning it avoids false alarms on benign URLs/messages, but novel social-engineering lures without known keyword/TLD/obfuscation signals can result in false negatives (`FN=6` in the N=30 synthetic evaluation).
2. **External Intelligence Requires User-Supplied Keys & Manual Trigger:**
   - ThreatFox, URLhaus, and AbuseIPDB adapters are strictly opt-in and manually triggered by analysts. Without configured API keys or internet access, live third-party enrichment is skipped and VYUH operates purely on local intelligence.
3. **Chain of Custody Is a Local Hash-Linked Ledger (Not a Distributed Blockchain):**
   - `evidence_custody_events` uses an append-only SHA-256 hash-linked chain inside SQLAlchemy. It does **not** use Hyperledger Fabric or an external blockchain network, consistent with the ₹0 local-first design.
4. **SQLite Local Mode Is Single-Writer:**
   - Local development defaults to SQLite (`backend/vyuh_dev.db`). While all models and Alembic migrations are PostgreSQL-compatible, high-concurrency multi-analyst deployments should point `DATABASE_URL` to PostgreSQL.
5. **No Automated External Takedowns or Account Freezes:**
   - By design, VYUH does not automatically block domains, suspend UPI handles, or file external abuse reports. All external actions require human approval and manual execution logged in the Response Desk.
6. **Synthetic Demo & Evaluation Corpus:**
   - `demo/seed_demo.py` and `research/run_evaluation.py` use synthetic `.example` data and curated test cases rather than live victim telemetry.

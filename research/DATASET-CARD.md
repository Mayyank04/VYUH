# VYUH Phase 11 — Synthetic Evaluation Dataset Card

- **Dataset Name:** `vyuh-synthetic-eval-v1` (embedded in `research/run_evaluation.py`)
- **Size & Balance:**
  - **URL Classification:** 16 URLs (8 synthetic phishing/impersonation URLs, 8 legitimate domains/docs).
  - **Message Classification:** 14 messages (7 synthetic fraud/scam lures, 7 benign workplace/personal messages).
  - **Redaction Corpus:** 6 synthetic narratives with embedded OTP, MPIN, CVV, password, card, and Aadhaar strings.
- **Limitations:** Small synthetic dataset constructed for reproducible local verification—not a substitute for large-scale real-world fraud corpora. Zero real victim PII is included.

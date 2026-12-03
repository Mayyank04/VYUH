# VYUH Phase 11 — Research Evaluation Methodology

**Script:** `research/run_evaluation.py`  
**Execution Command:** `backend/.venv/bin/python research/run_evaluation.py`

1. **Threat Scanner Classification:** Evaluates static URL (`StaticUrlAnalyzer`) and Message (`MessageAnalyzer`) scoring against a balanced synthetic labeled dataset ($N=30$, threshold $\ge 40$ for suspicious/malicious). Reports Confusion Matrix, Precision, Recall, F1, FPR, and FNR.
2. **Sensitive Data Redaction:** Evaluates `DataMinimizer.sanitize_text()` against 6 synthetic narratives containing OTP, MPIN, CVV, password, payment card, and Aadhaar secrets.
3. **Risk Engine Determinism:** Executes 50 repeated `evaluate_incident_risk()` evaluations on identical inputs to verify zero variance in `input_fingerprint` and `composite_score`.
4. **Latency Benchmarks:** 10 warm-up iterations followed by 100 measured repetitions via `time.perf_counter()`, reporting median and p95 latency on local Apple Silicon hardware.

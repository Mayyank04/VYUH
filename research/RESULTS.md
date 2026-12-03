# VYUH Phase 11 — Reproducible Research Evaluation Results

**Hardware:** Apple Silicon (`arm64`) · **OS:** Darwin 25.6.0 · **Python:** 3.12.15 · **Database:** Local in-memory / SQLite

## 1. Threat Scanner Classification ($N=30$, Threshold $\ge 40$)
- **Confusion Matrix:** `TP = 9`, `FP = 0`, `TN = 15`, `FN = 6`
- **Precision:** `1.000` · **Recall:** `0.600` · **F1-Score:** `0.750`
- **False-Positive Rate:** `0.000` · **False-Negative Rate:** `0.400`
- *Interpretation:* Static heuristics achieve zero false positives on legitimate URLs/messages while prioritizing explainability; subtle social-engineering lures without overt keywords or suspicious TLDs fall below threshold `40`, reinforcing why VYUH never claims 100% fraud detection.

## 2. Sensitive Data Redaction
- **Result:** `6 / 6` secrets scrubbed cleanly (after fixing **FINDING-07** in `DataMinimizer.RE_CVV_PIN`).

## 3. Risk Engine Determinism (50 Repetitions)
- **Result:** `unique_fingerprints = 1`, `unique_scores = 1` (`score = 53`), confirming 100% deterministic reproducibility.

## 4. Measured Local M4 Latency (10 Warm-Up + 100 Repetitions)

| Component | Median Latency (ms) | p95 Latency (ms) |
| :--- | :---: | :---: |
| **URL Scanner (`StaticUrlAnalyzer`)** | `0.0117` | `0.0128` |
| **Message Scanner (`MessageAnalyzer`)** | `0.0072` | `0.0073` |
| **Privacy Validator (`IndicatorPrivacyValidator`)** | `0.0078` | `0.0082` |
| **Risk Engine (`evaluate_incident_risk`)** | `0.0238` | `0.0248` |
| **Evidence Vault AES-256-GCM (64 KB roundtrip)** | `0.0200` | `0.0261` |

"""Reproducible Research Evaluation Script for VYUH Phase 11.

Evaluates Threat Scanner classification, Sensitive Data Redaction, Risk Engine determinism,
and Apple Silicon M4 latency using synthetic labeled datasets.
"""

import os
import platform
import statistics
import sys
import time
from pathlib import Path

# Allow running from repo root or research/
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.intelligence.privacy import IndicatorPrivacyValidator
from app.models.enums import IncidentCategory, IncidentPriority, IncidentStatus, IntelIndicatorType
from app.scanner.message_analyzer import MessageAnalyzer
from app.scanner.scoring import ScoringEngine
from app.scanner.url_analyzer import StaticUrlAnalyzer
from app.services.evidence_storage import EvidenceStorageManager
from app.services.incident_intake import DataMinimizer
from app.services.risk_engine import IncidentRiskInput, evaluate_incident_risk

# ---------------------------------------------------------------------------
# 1. Synthetic Labeled Dataset: URL & Message Threat Classification (N = 30)
# ---------------------------------------------------------------------------
SYNTHETIC_URL_DATASET: list[tuple[str, int]] = [
    # Malicious / Phishing (label = 1)
    ("http://sbi-kyc-update.xyz/login/verify", 1),
    ("https://hdfcbank-secure-otp.top/netbanking", 1),
    ("http://198.51.100.42/paytm-kyc/auth.php", 1),
    ("https://incometax-refund-claim.icu/pan-verify", 1),
    ("http://axis-reward-claim.work/unlock", 1),
    ("https://amazon-order-checkpoint.cfd/signin", 1),
    ("http://paypal-security-verify.tk/login", 1),
    ("https://uidai-aadhaar-update.click/confirm", 1),
    # Benign (label = 0)
    ("https://www.onlinesbi.sbi/", 0),
    ("https://www.hdfcbank.com/personal/ways-to-bank", 0),
    ("https://cybercrime.gov.in/", 0),
    ("https://www.cert-in.org.in/", 0),
    ("https://docs.python.org/3/library/hashlib.html", 0),
    ("https://github.com/python/cpython", 0),
    ("https://en.wikipedia.org/wiki/Phishing", 0),
    ("https://nextjs.org/docs", 0),
]

SYNTHETIC_MSG_DATASET: list[tuple[str, int]] = [
    # Fraud / Scam (label = 1)
    ("URGENT: Your SBI KYC is suspended. Share OTP immediately or click http://sbi-kyc.xyz", 1),
    ("Digital Arrest Notice from CBI: Transfer Rs 50000 to avoid warrant immediately.", 1),
    ("Congratulations! You won Rs 250000 lottery prize. Pay processing fee to claim.", 1),
    ("Your electricity connection will be disconnected tonight. Call 9876543210 and pay via AnyDesk.", 1),
    ("HDFC Bank alert: Account blocked. Verify PAN and PIN at http://hdfc-verify.top", 1),
    ("Part-time job offer: Earn Rs 5000 daily liking YouTube videos on Telegram @hr_task", 1),
    ("Paytm wallet expired. Install PaytmKYC.apk to reactivate your account today.", 1),
    # Benign (label = 0)
    ("Hi team, our weekly engineering sync is moved to 4 PM tomorrow.", 0),
    ("Your package has been delivered at the reception desk. Thank you.", 0),
    ("Reminder: Please submit your quarterly project status report by Friday.", 0),
    ("Let us meet at the campus library at 11 AM to review the paper.", 0),
    ("Your electricity bill for November is Rs 1,420. Pay via your official portal.", 0),
    ("Happy birthday! Wishing you a great year ahead.", 0),
    ("Notice: Scheduled server maintenance on Sunday from 02:00 to 03:00 UTC.", 0),
]

# ---------------------------------------------------------------------------
# 2. Synthetic Sensitive Data Redaction Dataset (N = 6)
# ---------------------------------------------------------------------------
REDACTION_SAMPLES: list[tuple[str, str]] = [
    ("Caller asked for OTP 482910 on phone", "482910"),
    ("Entered my MPIN 9912 on fake app", "9912"),
    ("Shared CVV 742 with support scammer", "742"),
    ("Card number 4532 1234 5678 9010 was entered", "4532 1234 5678 9010"),
    ("Sent Aadhaar 2345 6789 0123 screenshot", "2345 6789 0123"),
    ("Password is MySecretPass99", "MySecretPass99"),
]


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, int(round((pct / 100.0) * (len(sorted_vals) - 1))))
    return sorted_vals[idx]


def run() -> None:
    print("=== VYUH Phase 11 Reproducible Research Evaluation ===")
    print(f"Hardware: {platform.machine()} | OS: {platform.system()} {platform.release()} | Python: {sys.version.split()[0]}")

    # 1. Scanner Classification (threshold >= 40 = Moderate/Suspicious or higher)
    url_analyzer = StaticUrlAnalyzer()
    msg_analyzer = MessageAnalyzer()
    tp = fp = tn = fn = 0
    for url, label in SYNTHETIC_URL_DATASET:
        findings = url_analyzer.analyze(url).findings
        score = ScoringEngine.calculate_score(findings)
        pred = 1 if score >= 40 else 0
        if pred == 1 and label == 1:
            tp += 1
        elif pred == 1 and label == 0:
            fp += 1
        elif pred == 0 and label == 0:
            tn += 1
        else:
            fn += 1

    for msg, label in SYNTHETIC_MSG_DATASET:
        findings = msg_analyzer.analyze(msg).findings
        score = ScoringEngine.calculate_score(findings)
        pred = 1 if score >= 40 else 0
        if pred == 1 and label == 1:
            tp += 1
        elif pred == 1 and label == 0:
            fp += 1
        elif pred == 0 and label == 0:
            tn += 1
        else:
            fn += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0
    print(f"\n[1] Threat Scanner (N={len(SYNTHETIC_URL_DATASET)+len(SYNTHETIC_MSG_DATASET)}, threshold>=40):")
    print(f"    Confusion Matrix: TP={tp}, FP={fp}, TN={tn}, FN={fn}")
    print(f"    Precision={precision:.3f}, Recall={recall:.3f}, F1={f1:.3f}, FPR={fpr:.3f}, FNR={fnr:.3f}")

    # 2. Redaction Accuracy
    redacted_ok = 0
    for text, secret in REDACTION_SAMPLES:
        cleaned, was_redacted = DataMinimizer.sanitize_text(text)
        if was_redacted and secret not in cleaned:
            redacted_ok += 1
    print(f"\n[2] Sensitive Data Redaction: {redacted_ok}/{len(REDACTION_SAMPLES)} secrets scrubbed cleanly.")

    # 3. Risk Engine Determinism (50 iterations)
    inp = IncidentRiskInput(
        report_reference="VYUH-2026-EVAL01",
        category=IncidentCategory.UPI_PAYMENT_FRAUD.value,
        status=IncidentStatus.UNDER_REVIEW.value,
        priority=IncidentPriority.HIGH.value,
        ongoing=True,
        submitted_age_hours=4.0,
        financial_loss_occurred=True,
        estimated_loss_amount=25000.0,
        currency="INR",
        funds_recovered=False,
        account_access_affected=False,
        personal_data_exposed=False,
        scanner_max_score=75,
        scanner_verdict="high_risk",
        high_specificity_ioc_count=2,
        moderate_specificity_ioc_count=0,
        generic_infrastructure_ioc_count=1,
        verified_evidence_count=1,
        unverified_evidence_count=0,
        compromised_evidence_count=0,
        linked_non_generic_incident_count=1,
        confirmed_campaign_count=0,
        candidate_campaign_count=1,
        rejected_campaign_count=0,
        analyst_reviewed=True,
    )
    outputs = [evaluate_incident_risk(inp) for _ in range(50)]
    unique_fps = {o.input_fingerprint for o in outputs}
    unique_scores = {o.composite_score for o in outputs}
    print(f"\n[3] Risk Engine Determinism (50 runs): unique_fingerprints={len(unique_fps)}, unique_scores={len(unique_scores)}, score={outputs[0].composite_score}")

    # 4. Latency Benchmarks (10 warm-up + 100 measured repetitions)
    def bench(fn, reps=100) -> tuple[float, float]:
        for _ in range(10):
            fn()
        times = []
        for _ in range(reps):
            t0 = time.perf_counter()
            fn()
            times.append((time.perf_counter() - t0) * 1000.0)
        times.sort()
        return statistics.median(times), _percentile(times, 95)

    url_med, url_p95 = bench(lambda: ScoringEngine.calculate_score(url_analyzer.analyze("https://sbi-kyc-update.xyz/login?ref=1").findings))
    msg_med, msg_p95 = bench(lambda: ScoringEngine.calculate_score(msg_analyzer.analyze("URGENT: Share OTP immediately at http://sbi-kyc.xyz").findings))
    priv_med, priv_p95 = bench(lambda: IndicatorPrivacyValidator.validate(IntelIndicatorType.URL, "https://alice:pw@phish.xyz/login?token=abc"))
    risk_med, risk_p95 = bench(lambda: evaluate_incident_risk(inp))
    mgr = EvidenceStorageManager(base_dir="/tmp/vyuh_bench_ev")
    payload = os.urandom(64 * 1024)  # 64 KB
    enc_med, enc_p95 = bench(lambda: mgr.decrypt_bytes(mgr.encrypt_bytes(payload)))

    print("\n[4] Latency Benchmarks (ms, 10 warm-up + 100 reps):")
    print(f"    URL Scanner:       median={url_med:.4f} ms, p95={url_p95:.4f} ms")
    print(f"    Message Scanner:   median={msg_med:.4f} ms, p95={msg_p95:.4f} ms")
    print(f"    Privacy Validator: median={priv_med:.4f} ms, p95={priv_p95:.4f} ms")
    print(f"    Risk Engine:       median={risk_med:.4f} ms, p95={risk_p95:.4f} ms")
    print(f"    AES-256-GCM 64KB:  median={enc_med:.4f} ms, p95={enc_p95:.4f} ms")


if __name__ == "__main__":
    run()

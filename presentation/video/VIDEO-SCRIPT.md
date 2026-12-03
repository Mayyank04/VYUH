# VYUH — Competition Demo Video Script (5:00 Target)

**Format:** Screen recording + voiceover (1080p, 60fps or 30fps, dark-mode UI)  
**Target Duration:** 4 minutes 45 seconds – 5 minutes 15 seconds  
**Environment:** Local VYUH instance seeded via `python demo/seed_demo.py` (synthetic `.example` data only)

---

## Scene 1: Hook & Problem (0:00 – 0:40)
- **Visual:** VYUH landing page (`/`), scrolling cleanly to the workflow overview.
- **Narration:** Every day, citizens receive deceptive SMS or WhatsApp messages—fake KYC alerts, urgent bank blocks, spoofed UPI handles. When victims report these scams, reports land in disconnected silos. Meanwhile, analysts struggle to connect recurring domains across reports without exposing sensitive victim PII or relying on opaque black-box scores.
- **On-screen callout:** *VYUH — See the threat. Connect the evidence. Protect the next victim.*

## Scene 2: Citizen Triage & Privacy-First Reporting (0:40 – 1:45)
- **Visual:** Navigate to `/scanner`. Paste `http://verify-kyc-portal.example/kyc-update` and run URL Scan. Show rule-level findings. Switch to `/report`, sign in as `citizen.demo@vyuh.example`, and demonstrate PII detection/redaction and consent checkbox.
- **Narration:** VYUH starts with immediate, local-first triage. Our deterministic Threat Scanner evaluates suspicious URLs and messages in under a millisecond—zero cloud leakage, 100% explainable rules. When a citizen submits a report, VYUH's privacy validator automatically detects and scrubs sensitive identifiers like Aadhaar, PAN, or phone numbers before persistence, enforcing explicit reporter consent.

## Scene 3: Encrypted Evidence Vault & Custody Ledger (1:45 – 2:30)
- **Visual:** Open `/evidence` and inspect `VYUH-EVD-2026-DEMO01` (`demo_sms_capture.txt`), showing `AES-256-GCM` encryption status, SHA-256 hash, and the append-only hash-linked custody chain.
- **Narration:** Victim screenshots and message captures are stored in VYUH's local encrypted Evidence Vault using AES-256-GCM. Every ingest, view, and integrity verification is recorded in an append-only, SHA-256 hash-linked chain-of-custody ledger—giving investigators tamper-evident proof without external blockchain overhead.

## Scene 4: ThreatGraph & Campaign Detection (2:30 – 3:35)
- **Visual:** Sign in as `analyst.demo@vyuh.example`. Open `/threatgraph`, inspect `verify-kyc-portal[.]example` connecting `VYUH-2026-DEMO01`, `DEMO02`, and `DEMO03`, and highlight `gmail[.]com` marked as generic infrastructure. Switch to `/campaigns` (`VYUH-CMP-2026-DEMO01`).
- **Narration:** This is where isolated reports become actionable intelligence. ThreatGraph extracts canonical indicators, resolves entities, and links three separate citizen reports sharing `verify-kyc-portal[.]example` and `demo-upi@example`. Notice how commodity providers like `gmail[.]com` are automatically dampened so they never create false campaign pivots. In Campaign Detection, analysts review the exact rule explanation and confirm the cluster.

## Scene 5: Deterministic Risk, Opt-In Intel & Response Desk (3:35 – 4:35)
- **Visual:** Open `/risk` to show the deterministic factor breakdown. Briefly show `/intelligence` (opt-in manual enrichment notice). Open `/response` (`VYUH-RSP-2026-DEMO01`), showing Lead Analyst approval (`lead.demo@vyuh.example`), manual registrar action log, and Victim Guidance (`1930` helpline) handed off.
- **Narration:** VYUH's Risk Engine computes a deterministic, versioned 0–100 score with full factor attribution—50 out of 50 repeated runs produce the exact same score and fingerprint. External intelligence lookups are strictly opt-in, manual, and SSRF-hardened. Finally, the Response Desk coordinates human-led protection: Lead Analysts approve high-impact actions, external registrar notices are logged manually, and victims receive structured protection guidance including Helpline 1930.

## Scene 6: Closing & Verified Impact (4:35 – 5:00)
- **Visual:** Return to `/` or summary slide showing key Phase 11 metrics (`93` backend tests, `39` frontend tests, sub-millisecond M4 latency, ₹0 local-first).
- **Narration:** Built on a ₹0 infrastructure budget and verified by 132 automated tests, VYUH proves that explainable, privacy-preserving cyber fraud intelligence can run right on a single laptop. VYUH: See the threat. Connect the evidence. Protect the next victim.

# Incident Reporting Privacy Architecture & Data Minimization

## 1. Principles of Victim Privacy & Non-Blaming Language
Victims of cyber fraud often face shame, fear, and psychological manipulation from fraudsters. Traditional intake systems aggravate this distress by using punitive, accusatory, or dismissive form language.

VYUH Phase 4 adheres to the following privacy and ethical design tenets:
1. **Victim-Neutral, Supportive Tone**:
   - Labels and guidance focus on objective events (`"What occurred?"`, `"Communication Vector"`, `"Impact Assessment"`).
   - Clear victim support guidance is displayed prominently, including direct referral to the Indian National Cybercrime Reporting Portal (`cybercrime.gov.in` and helpline `1930`).
2. **Data Minimization (GDPR Art. 5 & DPDP Act Compliance)**:
   - Only data essential to threat intelligence and incident correlation is recorded.
   - PII such as citizen phone numbers and emails are strictly optional for status updates.

---

## 2. Secret Scrubbing & Data Sanitization Pipeline

Citizens in distress frequently copy-paste full transaction receipts, bank messages, or SMS alerts containing confidential banking secrets. VYUH implements automated redaction before database persistence:

```python
# Payment Card PAN Scrubbing
CARD_PAN_PATTERN = re.compile(r"\b(?:\d[ -]*?){13,19}\b")

# Indian Aadhaar ID Scrubbing
AADHAAR_PATTERN = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")
```

### Sanitization Rules:
- **Payment Card Numbers (PANs)**: Automatically converted to safe masked tokens: `[REDACTED-CARD-*4444]`.
- **Aadhaar Identifiers**: Automatically converted to safe masked tokens: `[REDACTED-AADHAAR-*1234]`.
- **CVVs, PINs, Passwords**: Systematically filtered out from intake fields; never stored in plaintext or logs.
- The `redaction_status` flag on the incident report tracks whether sanitization was performed (`clean` vs `scrubbed`).

---

## 3. Strict Boundary: Internal Notes vs. Citizen Exposure

Security analysts record sensitive hypotheses, suspect attribution, law enforcement liaisons, and cross-case intelligence notes during triage.

To guarantee reporter privacy and operational security:
1. **Database Separation**:
   - Notes are persisted in the dedicated `incident_report_notes` table.
2. **Endpoint Isolation**:
   - `GET /api/v1/reports/my/{report_id}` hardcodes `detail.notes = []` and `detail.duplicate_candidates = []`.
   - The citizen view never requests or receives note payloads.
3. **Analyst Access Only**:
   - Internal notes are accessible only via `GET /api/v1/analyst/reports/{report_id}` and `POST /api/v1/analyst/reports/{report_id}/notes`, both protected by `require_role(UserRole.ANALYST)`.

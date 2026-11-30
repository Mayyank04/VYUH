# VYUH Threat Scanner Architecture Specification
**Module:** Threat Scanner Subsystem (`backend/app/scanner/` & `frontend/src/app/scanner/`)  
**Phase:** Phase 3 — Threat Intelligence Engine Foundation  
**Version:** 1.0.0 (Production Release)  
**Security Classification:** Highly Sensitive Static Threat Processor  

---

## 1. Executive Summary & Purpose

The **VYUH Threat Scanner** is the first intelligence engine in the VYUH digital threat protection ecosystem. Its mission is to transform unverified, potentially dangerous digital inputs—suspicious links, SMS lures, WhatsApp scam messages, and spoofed communications—into **deterministic, explainable, and privacy-conscious threat evaluations**.

Unlike conventional threat scanners that actively spider, curl, or sandbox target URLs, VYUH enforces an uncompromising **zero-network static-only architecture**. The platform analyzes untrusted inputs strictly in memory using linguistic, structural, and behavioral heuristics, ensuring that neither the user, the platform, nor the analyst ever contacts malicious infrastructure during evaluation.

---

## 2. Core Security & Architectural Principles

```
+-----------------------------------------------------------------------------------+
|                            NON-NEGOTIABLE PRINCIPLES                              |
+-----------------------------------------------------------------------------------+
|  1. ZERO OUTBOUND TRAFFIC   | Never visit, crawl, fetch, or trigger DNS lookups.  |
|  2. ReDoS IMMUNITY          | Strict bounded regexes with length caps (≤10k chars)|
|  3. SAFE RENDERING          | Indicators NEVER rendered as clickable <a> links.   |
|  4. EXPLAINABLE SCORING     | Deterministic 0-100 score traceable to rule IDs.    |
|  5. PRIVACY ISOLATION       | Citizens see only their own scans; inputs hashed.    |
+-----------------------------------------------------------------------------------+
```

### 2.1 Zero-Network Static Analysis Guarantee
- Threat actors monitor access logs on phishing servers. Any active probe (HTTP GET, HEAD, or DNS query) tips off the adversary, triggers cloaking/geofencing, or exposes the investigator's IP address.
- VYUH executes **zero socket connections** and **zero DNS queries** to target hosts during scanning.
- Analysis is performed exclusively on the text structure, protocol tokens, subdomains, encodings, and textual context.

### 2.2 ReDoS (Regular Expression Denial of Service) Defense
- All regexes utilize strictly bounded quantifiers (`\d{1,2}`, `[\w\s]{0,20}`).
- Nested open-ended quantifiers (e.g. `(a+)+`) are prohibited.
- Hard input ceilings enforced at the API layer:
  - URLs: maximum 4,096 characters (`UrlScanRequest.url`).
  - Messages: maximum 10,000 characters (`MessageScanRequest.message`).
  - Sender: maximum 255 characters (`sender`).

### 2.3 Safe Rendering & Defanging Contract
- Suspicious URLs and domain names must **never** be rendered as clickable HTML hyperlinks (`<a>`) in the frontend.
- Indicators are normalized, defanged (e.g., `hxxps://`, `[.]`, `[at]`), rendered in monospace font, and equipped with safe one-click copy buttons.

---

## 3. Subsystem Architecture & Data Flow

```
+-------------------------------------------------------------------------------+
|                             CLIENT / OPERATOR                                 |
|          Next.js 15 UI (/scanner) or Automated API Client (HTTP POST)         |
+---------------------------------------+---------------------------------------+
                                        |
                                        v
+-------------------------------------------------------------------------------+
|                         FASTAPI ROUTER & SECURITY                             |
|          - app.api.v1.scanner                                                 |
|          - CSRF Validation (verify_csrf_protection)                           |
|          - Session Authentication (get_optional_current_user)                 |
+---------------------------------------+---------------------------------------+
                                        |
                                        v
+-------------------------------------------------------------------------------+
|                             SCAN SERVICE LAYER                                |
|          - app.scanner.services.scan_service.ScanService                      |
|          - Input SHA-256 Hashing & Deduplication Mapping                      |
+-------------------+-----------------------------------+-----------------------+
                    |                                   |
         +----------v----------+             +----------v----------+
         | Static URL Analyzer |             |  Message Analyzer   |
         | (app.scanner.       |             | (app.scanner.       |
         |  url_analyzer)      |             |  message_analyzer)  |
         +----------+----------+             +----------+----------+
                    |                                   |
                    +-----------------+-----------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
|                      INDICATOR EXTRACTION & DEFANGING                         |
|          - app.scanner.indicator_extractor.IndicatorExtractor                 |
|          - Extracts: URLs, Domains, IPv4, IPv6, Emails, Phone Numbers         |
+-------------------------------------+-----------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
|                       EXPLAINABLE SCORING ENGINE                              |
|          - app.scanner.scoring.ScoringEngine                                  |
|          - Category Ceiling Caps (Prevents false-alarm runaway)               |
|          - Score Bounding [0 - 100]                                           |
|          - Verdict & Confidence Computation                                   |
|          - Prioritized Defense Guidance Generation                            |
+-------------------------------------+-----------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
|                           PERSISTENCE LAYER                                   |
|          - Async SQLAlchemy 2.0 / Alembic Migration                           |
|          - Tables: scans, scan_findings, scan_indicators                      |
|          - Enforces User Ownership Isolation & RBAC                           |
+-------------------------------------------------------------------------------+
```

---

## 4. Package Structure

```
backend/app/scanner/
├── __init__.py               # Package marker and exports
├── constants.py              # Suspicious TLDs, targeted brand dictionaries, sensitive keywords
├── indicator_extractor.py    # IOC discovery, refanging, normalization, and defanging
├── message_analyzer.py       # Message intelligence and compound pattern coordinator
├── scoring.py                # Deterministic scoring, category caps, verdicts, recommendations
├── url_analyzer.py           # Static URL parser and heuristic rules evaluator
├── rules/
│   ├── __init__.py           # Rules package marker
│   ├── base.py               # RuleResult dataclass definition
│   ├── message_rules.py      # Smishing, OTP harvesting, urgency, authority deception rules
│   └── url_rules.py          # IP literals, homographs, brand spoofing, scheme anomalies
└── services/
    ├── __init__.py           # Services package marker
    └── scan_service.py       # High-level orchestration, persistence, and history service
```

---

## 5. Threat Score Calibration Matrix

| Score Range | Risk Level | Operational Verdict | Operator Action Guidance |
| :--- | :--- | :--- | :--- |
| **0 – 19** | `informational` | `NO_SIGNIFICANT_SIGNAL` | Safe. No overt deception indicators discovered. Normal digital hygiene. |
| **20 – 39** | `low` | `LOW_CONCERN` | Low concern. Minor stylistic or structural anomalies noted. Verify context. |
| **40 – 59** | `moderate` | `SUSPICIOUS` | Suspicious. Multiple anomalous markers detected. Do not share credentials. |
| **60 – 79** | `high` | `HIGH_RISK` | High threat. Strong indicators of brand impersonation or phishing. |
| **80 – 100** | `critical` | `CRITICAL_RISK` | Critical threat. Overt credential harvesting, dangerous scheme, or extortion. |

---

## 6. Integration Contract for Subsequent Phases

Phase 3 establishes clean interfaces for future phases:
- **Phase 4 (Incident Reporting):** Scanned indicators can be referenced by ID when filing formal incident reports.
- **Phase 5 (Evidence Vault):** Defanged indicators and findings can be archived as immutable forensic evidence.
- **Phase 6 (ThreatGraph):** Extracted `scan_indicators` provide normalized nodes (Domains, IPs, Emails, Phones) for graph connection.
- **Phase 7 (Campaign Detection):** SHA-256 `input_hash` and correlated rule fingerprints enable multi-victim cluster detection.

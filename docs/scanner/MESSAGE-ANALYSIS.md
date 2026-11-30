# VYUH Message Intelligence & Phishing Analysis Specification
**Module:** `backend/app/scanner/rules/message_rules.py` & `message_analyzer.py`  
**Execution Mode:** Static Linguistic & Psychological Deception Analysis  
**Security Standard:** ReDoS Immune, Bounded Context Window (≤10,000 chars)  

---

## 1. Overview

Phishing, smishing (SMS phishing), and social engineering attacks rely heavily on **cognitive shortcuts, artificial urgency, fear, authority intimidation, and lure promises**.

The VYUH Message Analysis Engine scans untrusted communication texts to identify behavioral markers of digital deception.

---

## 2. Core Heuristic Rules Inventory

| Rule ID | Category | Severity | Score Pts | Description & Trigger Criteria |
| :--- | :--- | :--- | :--- | :--- |
| `MSG-CREDENTIAL-HARVESTING` | `credential_theft` | `CRITICAL` | **+40** | Requests or solicits transmission of OTPs, PINs, passwords, or CVVs. Legitimate banks NEVER do this. |
| `MSG-ACTION-INSTALL-APK` | `delivery_mechanism` | `CRITICAL` | **+35** | Instructs recipient to download or install an external `.apk` file (mobile banking trojan vector). |
| `MSG-AUTHORITY-IMPERSONATION` | `impersonation` | `HIGH` | **+35** | Impersonates police, CBI, Cyber Crime Cell, Courts, Customs, or TRAI ("Digital Arrest" scams). |
| `MSG-THREAT-ACCOUNT-BLOCK-KYC` | `coercion` | `HIGH` | **+30** | Threatens imminent service disruption: electricity disconnection, KYC expiry, SIM block, account freeze. |
| `MSG-FINANCIAL-PRESSURE` | `financial_pressure` | `HIGH` | **+25** | References unauthorized account debits, unrequested refunds, or fake lottery winnings. |
| `MSG-LURE-GET-RICH-QUICK` | `reward_lure` | `HIGH` | **+25** | Promises easy income, part-time jobs for "liking YouTube videos", or lottery rewards. |
| `MSG-URGENCY-TIME-PRESSURE` | `psychological_manipulation` | `MODERATE` | **+20** | Imposes tight artificial deadlines ("within 24 hours", "immediate action required", "today only"). |
| `MSG-ACTION-CLICK-LINK` | `delivery_mechanism` | `LOW` | **+10** | Directs the recipient to click an external link or portal to resolve an alert. |
| `MSG-SENDER-FREE-WEBMAIL-IMPERSONATION` | `impersonation` | `HIGH` | **+30** | Public free webmail (`@gmail.com`, `@yahoo.com`) used while claiming to represent an official bank or police. |
| `MSG-SENDER-FOREIGN-NUMBER-DOMESTIC-LURE` | `impersonation` | `HIGH` | **+30** | Foreign phone code (`+1`, `+92`, `+44`, `+234`) used to deliver domestic Indian fraud lures (e.g. Electricity bill, SBI KYC). |

---

## 3. Compound Multi-Signal Correlation

Individual signals can sometimes appear in benign notifications (e.g., a legitimate utility reminder might mention a due date). However, **the confluence of multiple independent scam markers is characteristic of targeted fraud**.

VYUH incorporates compound correlation rules:

### 3.1 Targeted Coercive Phishing (`MSG-COMPOUND-TARGETED-PHISHING`)
- **Trigger Condition:**
  `[Authority Impersonation OR Account Suspension Threat] + [Artificial Urgency] + [Call-to-Action Link OR Credential Request]`
- **Severity:** `CRITICAL`
- **Score Contribution:** **+20** (boosted)
- **Significance:** Represents the textbook operational pattern of active spear-phishing, electricity bill extortion, and fake banking KYC campaigns.

### 3.2 Urgent Financial Fraud (`MSG-COMPOUND-FINANCIAL-SCAM`)
- **Trigger Condition:**
  `[Financial Pressure / Phantom Transaction] + [Artificial Urgency] + [Call-to-Action Link]`
- **Severity:** `HIGH`
- **Score Contribution:** **+15** (boosted)
- **Significance:** Captures automated bank debit scare templates and fake refund campaigns.

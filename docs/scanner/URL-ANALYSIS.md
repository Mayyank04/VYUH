# VYUH Static URL Analysis Heuristics Specification
**Module:** `backend/app/scanner/rules/url_rules.py` & `url_analyzer.py`  
**Execution Mode:** Static Heuristic Parsing (Zero Socket, Zero DNS, Zero HTTP)  
**Security Standard:** ReDoS Protected, Memory-Bounded  

---

## 1. Overview

The VYUH Static URL Analysis Engine dissects candidate URLs into their RFC components (Scheme, Netloc, Userinfo, Hostname, Port, Path, Query, and Fragment) and subjects them to an array of deterministic cybersecurity heuristic rules.

---

## 2. Master URL Heuristic Rules Inventory

| Rule ID | Category | Severity | Score Pts | Description & Trigger Criteria |
| :--- | :--- | :--- | :--- | :--- |
| `URL-SCHEME-UNSAFE` | `scheme` | `CRITICAL` | **+40** | URL uses dangerous browser-executable scheme (`javascript:`, `data:`, `file:`, `blob:`, `about:`). |
| `URL-SCHEME-ATYPICAL` | `scheme` | `LOW` | **+10** | URL specifies atypical protocol scheme other than `http` or `https` (e.g., `ftp://`, `telnet://`). |
| `URL-SCHEME-MISSING` | `scheme` | `INFORMATIONAL` | **+5** | URL submitted without an explicit protocol scheme. |
| `URL-HOST-IP-LITERAL` | `host` | `HIGH` | **+30** | Host is a raw numerical IPv4, IPv6, hexadecimal (`0x7f...`), octal, or dword decimal address. |
| `URL-HOST-PUNYCODE-CONFUSABLE` | `deception` | `HIGH` | **+35** | Hostname contains internationalized domain name punycode (`xn--`) or confusable non-ASCII scripts. |
| `URL-HOST-NON-ASCII-CHARACTERS` | `deception` | `HIGH` | **+30** | Hostname directly contains non-ASCII characters mixed with Latin script (homograph spoofing). |
| `URL-STRUCT-USERINFO-DECEPTION` | `deception` | `HIGH` | **+35** | Host contains `@` userinfo deception (e.g. `https://bank.com@attacker-site.com`). |
| `URL-HOST-EXCESSIVE-SUBDOMAINS` | `structural` | `MODERATE` | **+20** | Host contains 5 or more dotted labels crafted to overflow address bars on mobile viewports. |
| `URL-HOST-SUSPICIOUS-TLD` | `reputation` | `LOW` | **+15** | Domain root ends in high-abuse/cheap TLD (`.top`, `.xyz`, `.fit`, `.work`, `.click`, `.buzz`, etc.). |
| `URL-HOST-BRAND-IMPERSONATION` | `deception` | `HIGH` | **+35** | Known brand name (e.g., `sbi`, `hdfc`, `paypal`, `apple`) appears in subdomain/path on an unrelated domain root. |
| `URL-PATH-SENSITIVE-KEYWORDS-MULTIPLE` | `content` | `MODERATE` | **+20** | Path or query contains 2+ sensitive security tokens (`login`, `kyc`, `otp`, `banking`, `verify`). |
| `URL-PATH-SENSITIVE-KEYWORD-SINGLE` | `content` | `LOW` | **+10** | Path contains a single security-sensitive keyword. |
| `URL-PARAM-OPEN-REDIRECT` | `deception` | `MODERATE` | **+20** | Query string contains open redirect parameters (`url=`, `redirect=`, `next=`) targeting external URLs. |
| `URL-STRUCT-PORT-ANOMALY` | `structural` | `MODERATE` | **+20** | Target specifies non-standard web port (other than 80, 443, 8080, 8443). |
| `URL-OBFUSCATION-DOUBLE-ENCODED` | `obfuscation` | `HIGH` | **+25** | Target contains double URL-encoded sequences (`%252f`, `%252e`) to evade security filters. |
| `URL-OBFUSCATION-HEX-SEQUENCES` | `obfuscation` | `LOW` | **+10** | Target contains continuous chains of percent-encoded characters indicative of obfuscation. |
| `URL-STRUCT-LENGTH-EXTREME` | `structural` | `MODERATE` | **+15** | URL length exceeds 300 characters. |
| `URL-STRUCT-LENGTH-LONG` | `structural` | `LOW` | **+5** | URL length exceeds 150 characters. |

---

## 3. Brand Impersonation Algorithm

1. Hostname, path, and query string are converted to lowercase.
2. The registrable root domain candidate is determined by inspecting the last 2 or 3 labels (accounting for ccTLDs like `.co.in`, `.com.au`, `.org.uk`).
3. If a targeted brand token (`sbi`, `hdfc`, `paypal`, `netflix`, etc.) or known variant appears in the subdomain or path, but the root domain is **not** an authorized official root for that brand:
   - Rule `URL-HOST-BRAND-IMPERSONATION` fires (+35 pts, `HIGH` severity).
   - Evidence records the impersonated brand name, the apparent root domain, and the context string.

---

## 4. Defanging & Refanging Pipeline

To enable safe analyst review and prevent accidental link opening:
- `http://` is transformed into `hxxp://`
- `https://` is transformed into `hxxps://`
- `.` delimiters are transformed into `[.]`
- User-supplied defanged URLs (`hxxps://bank[.]com`) are transparently refanged in memory for analysis, while preserving defanged presentation in the user interface.

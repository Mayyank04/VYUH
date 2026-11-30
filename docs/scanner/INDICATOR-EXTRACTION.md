# VYUH Indicator Extraction & Normalization Specification
**Module:** `backend/app/scanner/indicator_extractor.py`  
**Standard:** STIX 2.1-Compatible Observables (URLs, Domains, IPv4, IPv6, Email, Phone)  
**Safety Protocol:** Defanging on Ingestion and Non-Clickable UI Presentation  

---

## 1. Indicator Types Supported

| Indicator Type | Extraction Pattern | Normalization Standard | Defanged Example |
| :--- | :--- | :--- | :--- |
| **`url`** | `https?://[^\s<>"]+` and defanged markers | Lowercased scheme and host, preserved query parameters | `hxxps://secure-bank[.]com/login` |
| **`domain`** | FQDN regex excluding active URLs | Lowercased, ASCII/Punycode normalized | `malicious-portal[.]xyz` |
| **`ipv4`** | Octet bounded regex, verified by `ipaddress.IPv4Address` | Standard dotted-decimal string representation | `198[.]51[.]100[.]45` |
| **`ipv6`** | Hexadecimal colon regex, verified by `ipaddress.IPv6Address` | RFC 5952 canonical format | `2001[:]db8[:][:]1` |
| **`email`** | Bounded email regex & `[at]` / `[dot]` defanged patterns | Lowercased address | `phisher[at]attack-domain[.]com` |
| **`phone`** | E.164 and Indian domestic 10-digit formats (`+91`) | Continuous digits with optional `+` prefix | `+919876543210` |

---

## 2. ReDoS Defense Guarantee

All indicator regular expressions are strictly bounded:
```python
RE_IPV4 = re.compile(
    r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"
)
RE_EMAIL = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)
RE_PHONE = re.compile(
    r"(?:\+91[-\s]?)?[6-9]\d{9}\b|\b\+(?:[1-9]\d{0,2})[-\s]?(?:\d{2,4}[-\s]?){2,4}\d{1,4}\b"
)
```
- No catastrophic backtracking possible.
- Inputs are validated for maximum length before regex execution.

---

## 3. Defanging & Refanging Transformations

### Refanging (Input Normalization)
When security analysts paste already-defanged text, VYUH normalizes it for inspection:
- `hxxps://` or `hxxp://` -> `https://` / `http://`
- `[://]` or `[:]` -> `://` / `:`
- `[.]`, `(.)`, or `{.}` -> `.`
- `[at]` -> `@`
- `[dot]` -> `.`

### Defanging (Storage & Display Standard)
Every observable indicator extracted by VYUH is defanged before presentation:
- Dots are bracketed: `.` -> `[.]`
- Scheme is neutralized: `http://` -> `hxxp://`, `https://` -> `hxxps://`
- At-signs are bracketed: `@` -> `[at]`
- In the frontend, indicators are rendered in monospace with `select-all` and copy buttons, and **never wrapped in `<a>` tags**.

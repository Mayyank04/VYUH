# ThreatGraph Canonical Entity Model
**Entity Taxonomy, Normalization Rules & Provenance Specification**
*Phase 6 Specification*

---

## 1. Overview

ThreatGraph relies on strict, deterministic normalization rules to map raw, fragmented indicator strings into **canonical entities**. This prevents fragmentation where identical malicious infrastructure is stored under minor variations (e.g., casing, trailing slashes, default ports, tracking parameters, or regional phone prefixes).

---

## 2. Supported Entity Types

ThreatGraph defines 12 core entity types (`EntityType` enum):

| Entity Type | Description | Example Canonical Value |
|---|---|---|
| `incident` | VYUH Incident Report Node | `VYUH-2026-000101` |
| `domain` | Fully Qualified Domain Name (FQDN) | `secure-login-hdfc.net` |
| `ipv4` | Canonical IPv4 Address | `198.51.100.42` |
| `ipv6` | Canonical RFC 5952 IPv6 Address | `2001:db8::1` |
| `url` | Normalized Web Address | `https://fraud-bank.in/verify?acct=99` |
| `email` | Standardized Email Address | `support@fraud-bank.in` |
| `phone` | Standardized Phone (E.164 or +91) | `+919876543210` |
| `upi_id` | Unified Payments Interface Virtual Address | `fraudster@ybl` |
| `crypto_address` | BTC or ETH Public Wallet Address | `0x71c...3a9` |
| `organization_brand` | Targeted or Impersonated Institution | `HDFC Bank` |
| `social_handle` | Social Media Profile / Account | `@quick_crypto_returns` |
| `messaging_account` | Telegram / WhatsApp Identifier | `@fake_support_bot` |

---

## 3. Canonical Normalization Standards

Each entity type is governed by a dedicated normalization function in `app.services.entity_normalization`:

### 3.1 Domains (`normalize_domain`)
- Converts IDN (Internationalized Domain Names) to ASCII punycode.
- Converts to lower-case.
- Strips trailing dots (e.g., `evil.com.` -> `evil.com`).
- Removes defanging brackets (e.g., `evil[.]com` -> `evil.com`).
- Strips scheme and path if accidentally included.

### 3.2 IP Addresses (`normalize_ip`)
- Parsed via Python standard library `ipaddress.ip_address`.
- Rejects non-IP strings.
- Formats IPv4 as canonical 4-octet dot-decimal string.
- Formats IPv6 using standard RFC 5952 lowercase compressed notation.
- Classifies type as either `ipv4` or `ipv6`.

### 3.3 URLs (`normalize_url`)
- Strips defanging (`hxxp://`, `hxxps://`, `[.]`).
- Normalizes scheme to lowercase (`http://` or `https://`).
- Normalizes domain hostname to lowercase.
- Strips standard default ports (`:80` for HTTP, `:443` for HTTPS).
- Resolves dot segments in paths (`/a/../b` -> `/b`).
- Strips tracking query parameters (`utm_source`, `utm_medium`, `fbclid`, `gclid`).
- Deterministically sorts remaining query parameters.
- Discards fragments (`#section`).

### 3.4 Email Addresses (`normalize_email`)
- Converts domain part to lowercase.
- For standard major mail services, treats local-part as case-insensitive.
- Rejects invalid formats lacking `@` or domain dot.

### 3.5 Phone Numbers (`normalize_phone`)
- Strips hyphens, spaces, and formatting parentheses.
- Indian mobile numbers (10 digits starting with 6, 7, 8, or 9) are canonically prefixed with `+91`.
- International numbers are formatted to standard E.164.
- Ambiguous 10-digit numbers retain canonical national format.

### 3.6 UPI IDs (`normalize_upi_id`)
- Format: `identifier@bank_handle`.
- Converted to lowercase.
- Validated against common Indian UPI handles (`@okaxis`, `@ybl`, `@paytm`, `@okhdfcbank`, `@ibl`, etc.).

### 3.7 Crypto Addresses (`normalize_crypto_address`)
- Ethereum / EVM: `0x` prefix lowercased, validated 40 hex chars.
- Bitcoin: Validated base58 (`1...`, `3...`) or Bech32 (`bc1...`).

---

## 4. Defanging and Safe Display

In compliance with cybersecurity handling guidelines, raw malicious indicators must never be rendered as clickable or active hyperlinks.

ThreatGraph computes `safe_display_value` automatically during normalization:
- Dots in domains, IPs, URLs, and emails are bracketed: `.` -> `[.]`
- Schemes are defanged: `http://` -> `hxxp://`, `https://` -> `hxxps://`
- At-signs are defanged where appropriate: `@` -> `[@]`

---

## 5. Reference ID Schemas

Entities are assigned unique, human-readable opaque references:
- **Format:** `ENT-YYYY-XXXXXX`
- **Example:** `ENT-2026-000142`
- **Guarantees:** Collision-resistant, non-sequential random suffixes, stable across system migrations.

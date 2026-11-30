# VYUH Evidence Vault Security & Threat Mitigations

**Scope:** File Intake Defenses, Magic-Byte Verification, Malware Blocking, and Stored XSS Prevention  
**Standard:** OWASP File Upload Cheat Sheet, NIST SP 800-86  

---

## 1. Threat Modeling & Attack Vectors

Evidence ingestion endpoints are inherently high-risk in threat intelligence platforms because victims upload files originating directly from threat actors and phishing campaigns. The following threat vectors are explicitly modeled and mitigated:

| Threat Vector | Mechanism / Attack | VYUH Mitigation |
|---------------|-------------------|-----------------|
| **Stored XSS via SVG** | Attacker uploads `.svg` containing `<script>alert(1)</script>` or malicious `onload` handlers. When opened by an analyst, JavaScript executes in the session origin. | **SVG is strictly prohibited** at both extension checking and XML header scanning. Even if renamed to `.png`, magic bytes reject it. |
| **Executable Masquerading** | Attacker renames a malicious Windows executable (`.exe`) to `.pdf` or `.png`. | **Magic byte verification** inspects `\x89PNG`, `%PDF-`, etc. Any file beginning with `MZ` (PE binary), `\x7fELF` (Linux binary), or Mach-O signatures is rejected. |
| **MIME-Type Spoofing** | Attacker sends a modified `Content-Type: image/png` HTTP header with a shell script payload. | **Server-side signature inspection**: The client-provided `Content-Type` is ignored for security decisions. Only verified magic bytes determine the detected MIME type. |
| **Directory Traversal** | Filenames like `../../../../var/www/shell.php` designed to overwrite system files. | Filenames are stripped of path components and control characters; storage paths are resolved through canonical boundaries and stored with random opaque IDs. |
| **Storage Denial of Service (DoS)** | Attacker uploads gigabyte-sized files to exhaust disk space and memory. | Maximum 10 MB per file, maximum 5 files per batch, maximum 25 items per report, and 100 MB user quota. |
| **Tampering at Rest** | Local attacker or malware modifies stored evidence on disk to hide tracks. | AES-256-GCM authenticated encryption + SHA-256 digest verification detects any modified byte. |
| **Execution via Download** | User browser automatically executes downloaded scripts or HTML. | Responses stream with `X-Content-Type-Options: nosniff` and `Content-Disposition: attachment; filename="..."`. |

---

## 2. Magic Byte Verification Matrix

| Extension | Required Magic Byte Signature | Content Check | Prohibited Overlaps |
|-----------|------------------------------|---------------|---------------------|
| `.png` | `\x89PNG\r\n\x1a\n` | Header verification | Block `MZ`, `ELF`, `<html`, `<?php` |
| `.jpg`, `.jpeg` | `\xff\xd8\xff` | JPEG SOI marker | Block `MZ`, `ELF`, `<html`, `<?php` |
| `.webp` | `RIFF....WEBP` | RIFF chunk header | Block `MZ`, `ELF`, `<html`, `<?php` |
| `.pdf` | `%PDF-` | PDF header within first 1024 bytes | Block `MZ`, `ELF`, `<script`, `<html` |
| `.txt`, `.csv` | UTF-8 / ASCII text | Valid decode, zero null bytes | Block `MZ`, `ELF`, `<script`, `<html` |
| `.eml` | RFC 822 email headers | Contains `From:`, `To:`, `Subject:`, or `Received:` | Block `MZ`, `ELF`, `<script` |

---

## 3. Defense Against Stored XSS

Scalable Vector Graphics (SVG) are XML documents. In standard web browsers, navigating to an SVG URL causes the browser to parse it as an active XML document and execute embedded JavaScript within the origin.

To neutralize Stored XSS:
1. `.svg` is completely omitted from the supported extension list.
2. The file validator specifically tests for SVG XML namespaces (`<svg`, `xmlns="http://www.w3.org/2000/svg"`).
3. Evidence previews stream with:
   - `Content-Security-Policy: default-src 'self'; frame-ancestors 'none';`
   - `X-Content-Type-Options: nosniff`
   - `Cache-Control: private, no-cache, no-store, must-revalidate`

# Indicator Provenance, Defanging & Static Extraction

## 1. Overview
In digital threat intelligence, an observable without provenance is unreliable. When an analyst evaluates an indicator (such as a domain, IP address, or caller ID), they must know:
- Exactly where it was observed (the source field).
- The surrounding context in which the victim encountered it.
- Whether it was extracted directly or inferred heuristically.
- That viewing it in the interface will never accidentally trigger an active network connection.

VYUH Phase 4 reuses the static observable extraction engine built in Phase 3 (`backend/app/scanner/indicator_extractor.py`) to systematically parse incoming incident reports.

---

## 2. Provenance Architecture

When an incident report is submitted, `IncidentIndicatorMapper.map_indicators` traverses the report attributes:

```mermaid
flowchart LR
    SourceField[Report Source Field] --> Extractor[Static IndicatorExtractor]
    Extractor --> Normalizer[Standardization & Deduplication]
    Normalizer --> Defanger[Defanging Pipeline]
    Defanger --> ProvenanceRecord[IncidentReportIndicator Entity]
    
    subgraph Provenance Attributes
    ProvenanceRecord --> P1[source_field: 'target_url' / 'suspected_sender' / 'narrative']
    ProvenanceRecord --> P2[context_snippet: Surrounding 100 chars]
    ProvenanceRecord --> P3[confidence: 'high' / 'medium']
    ProvenanceRecord --> P4[defanged_value: hxxps://..., 192[.]168...]
    end
```

### Supported Indicator Types & Normalization

| Type | Extraction Method | Normalization | Defanged Representation |
| :--- | :--- | :--- | :--- |
| **URL** | Static RFC 3986 regex | Scheme lowercase, trailing slash stripped | `hxxps://phish[.]example[.]com/login` |
| **Domain** | FQDN regex with TLD validation | Lowercase, whitespace trimmed | `malicious-portal[.]xyz` |
| **IPv4** | Decimal dotted-quad regex | Octet normalization | `198[.]51[.]100[.]24` |
| **IPv6** | RFC 5952 standard | Compressed representation | `2001:db8::1` |
| **Email** | RFC 5322 addr-spec | Domain lowercased | `spoofed[@]bank-security[.]com` |
| **Phone** | ITU E.164 + Indian national format | Stripped separators, canonical format | `+919876543210` |

---

## 3. Strict Safety & Defanging Guarantees

1. **Zero Outbound Network Traffic**:
   - Indicator extraction is 100% offline and computational.
   - Zero DNS lookups (`getaddrinfo` or `socket` connections are strictly prohibited).
   - Zero HTTP requests or live URL fetching.

2. **UI Defanging & Hyperlink Prohibition**:
   - In both Citizen (`/reports/[id]`) and Analyst (`/analyst/reports/[id]`) views, indicators are displayed exclusively as plain text inside `<code>` or `<span>` elements.
   - Rendering raw indicators as clickable anchor tags (`<a href="...">`) is strictly banned and enforced via automated Vitest component testing.
   - One-click copy-to-clipboard buttons allow analysts to export observables safely without accidental navigation.

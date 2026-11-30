"""Static heuristic analysis rules for URLs."""

import ipaddress
import re
import urllib.parse

from app.models.enums import RiskLevel
from app.scanner.constants import (
    OPEN_REDIRECT_PARAMS,
    SENSITIVE_KEYWORDS,
    STANDARD_WEB_PORTS,
    SUSPICIOUS_TLDS,
    TARGETED_BRANDS,
    UNSAFE_SCHEMES,
)
from app.scanner.rules.base import RuleResult

# Safe regex pattern for hex and double encoding detection
RE_DOUBLE_ENCODING = re.compile(r"%25[0-9a-fA-F]{2}")
RE_EXCESSIVE_HEX = re.compile(r"(?:%[0-9a-fA-F]{2}){3,}")


def check_unsafe_scheme(parsed: urllib.parse.ParseResult, raw_url: str) -> RuleResult | None:
    """Detects unsafe or browser-executable schemes (e.g., javascript:, data:, file:)."""
    scheme = parsed.scheme.lower()
    if scheme in UNSAFE_SCHEMES:
        return RuleResult(
            rule_id="URL-SCHEME-UNSAFE",
            category="scheme",
            severity=RiskLevel.CRITICAL,
            title="Dangerous Executable URL Scheme",
            description=(
                f"The URL utilizes the '{scheme}:' scheme which can execute malicious scripts or access local files."
            ),
            evidence={"scheme": scheme, "raw_prefix": raw_url[:30]},
            score_contribution=40,
        )
    return None


def check_missing_or_atypical_scheme(parsed: urllib.parse.ParseResult, raw_url: str) -> RuleResult | None:
    """Detects non-standard network protocols or completely absent schemes."""
    scheme = parsed.scheme.lower()
    if not scheme:
        return RuleResult(
            rule_id="URL-SCHEME-MISSING",
            category="scheme",
            severity=RiskLevel.INFORMATIONAL,
            title="Missing Protocol Scheme",
            description="The URL was supplied without an explicit protocol scheme (such as https://).",
            evidence={"raw_input": raw_url[:50]},
            score_contribution=5,
        )
    if scheme not in {"http", "https"}:
        return RuleResult(
            rule_id="URL-SCHEME-ATYPICAL",
            category="scheme",
            severity=RiskLevel.LOW,
            title="Atypical Network Protocol",
            description=f"The URL specifies '{scheme}://', which is uncommon for standard web resources.",
            evidence={"scheme": scheme},
            score_contribution=10,
        )
    return None


def check_ip_literal_host(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects raw IP addresses used as the host instead of a legitimate domain name."""
    hostname = parsed.hostname or ""
    if not hostname:
        return None

    # Check for direct IPv4 or IPv6
    is_ip = False
    ip_version = None
    try:
        ip_obj = ipaddress.ip_address(hostname)
        is_ip = True
        ip_version = f"IPv{ip_obj.version}"
    except ValueError:
        pass

    # Check for integer decimal, octal, or hex IP representations (e.g., 2130706433 or 0x7f000001)
    if not is_ip:
        if re.fullmatch(r"0x[0-9a-fA-F]+", hostname):
            is_ip = True
            ip_version = "Hexadecimal-encoded IPv4"
        elif re.fullmatch(r"\d{7,10}", hostname):
            is_ip = True
            ip_version = "Dword/Decimal-encoded IPv4"
        elif re.fullmatch(r"0[0-7]{6,11}", hostname):
            is_ip = True
            ip_version = "Octal-encoded IPv4"

    if is_ip:
        return RuleResult(
            rule_id="URL-HOST-IP-LITERAL",
            category="host",
            severity=RiskLevel.HIGH,
            title="IP Address Literal Hostname",
            description=(
                "The URL uses a raw numerical or encoded IP address rather than a domain name. "
                "Legitimate services use registered domains; attackers use IP addresses to bypass reputation systems."
            ),
            evidence={"hostname": hostname, "ip_type": ip_version},
            score_contribution=30,
        )
    return None


def check_punycode_and_homograph(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects internationalized domain names (IDN / Punycode) frequently used in look-alike attacks."""
    hostname = (parsed.hostname or "").lower()
    if "xn--" in hostname:
        try:
            decoded = hostname.encode("ascii").decode("idna")
        except Exception:
            decoded = "unparseable"
        return RuleResult(
            rule_id="URL-HOST-PUNYCODE-CONFUSABLE",
            category="deception",
            severity=RiskLevel.HIGH,
            title="Punycode / IDN Homograph Host",
            description=(
                f"The domain contains punycode encoding ('xn--') which decodes to '{decoded}'. "
                "This technique is frequently used to create visual look-alike domains (homographs) for phishing."
            ),
            evidence={"encoded_hostname": hostname, "decoded_form": decoded},
            score_contribution=35,
        )

    # Check for non-ASCII characters directly inside hostname
    non_ascii = [c for c in hostname if ord(c) > 127]
    if non_ascii:
        return RuleResult(
            rule_id="URL-HOST-NON-ASCII-CHARACTERS",
            category="deception",
            severity=RiskLevel.HIGH,
            title="Non-ASCII Confusable Characters in Host",
            description="The hostname contains non-ASCII characters that may impersonate standard Latin letters.",
            evidence={"characters": "".join(set(non_ascii))},
            score_contribution=30,
        )
    return None


def check_userinfo_deception(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects HTTP userinfo abuse where an '@' symbol precedes the actual destination host."""
    if parsed.username or parsed.password:
        return RuleResult(
            rule_id="URL-STRUCT-USERINFO-DECEPTION",
            category="deception",
            severity=RiskLevel.HIGH,
            title="Userinfo Host Deception (@ Symbol in URL)",
            description=(
                "The URL includes embedded credentials or an '@' symbol. Web browsers ignore text before the '@' "
                "and route traffic directly to the host after it, tricking users into believing they are visiting the brand name."
            ),
            evidence={
                "username_part": parsed.username,
                "actual_destination_host": parsed.hostname,
            },
            score_contribution=35,
        )
    return None


def check_subdomain_depth(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects abnormally deep subdomain nesting used to disguise fraudulent domain roots."""
    hostname = parsed.hostname or ""
    parts = hostname.split(".")
    # Filter out empty parts
    parts = [p for p in parts if p]
    if len(parts) >= 5:  # e.g., a.b.c.example.com has 5 parts
        return RuleResult(
            rule_id="URL-HOST-EXCESSIVE-SUBDOMAINS",
            category="structural",
            severity=RiskLevel.MODERATE,
            title="Excessive Subdomain Nesting",
            description=(
                f"The domain contains {len(parts)} dotted labels. Attackers craft deep subdomains to push the actual "
                "registered domain out of view on smaller screens."
            ),
            evidence={"hostname": hostname, "label_count": len(parts)},
            score_contribution=20,
        )
    return None


def check_suspicious_tld(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects Top-Level Domains (TLDs) with statistically elevated rates of malicious activity."""
    hostname = (parsed.hostname or "").lower()
    parts = hostname.split(".")
    if len(parts) >= 2:
        tld = parts[-1]
        if tld in SUSPICIOUS_TLDS:
            return RuleResult(
                rule_id="URL-HOST-SUSPICIOUS-TLD",
                category="reputation",
                severity=RiskLevel.LOW,
                title=f"Elevated-Risk Top-Level Domain (.{tld})",
                description=(
                    f"The domain uses the '.{tld}' top-level domain, which has historically elevated rates of "
                    "disposable phishing and spam campaigns."
                ),
                evidence={"tld": tld, "hostname": hostname},
                score_contribution=15,
            )
    return None


def check_brand_impersonation(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects targeted brand names embedded in subdomains, paths, or hyphens when the root domain is unrelated."""
    hostname = (parsed.hostname or "").lower()
    path = parsed.path.lower()
    query = parsed.query.lower()
    full_target = f"{hostname}{path}?{query}"

    parts = hostname.split(".")
    if len(parts) < 2:
        return None

    # Determine registrable domain candidate (last two parts, e.g. domain.com or domain.co.in)
    root_domain = ".".join(parts[-2:])
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "net", "gov", "ac", "edu"}:
        root_domain = ".".join(parts[-3:])

    for brand_key, brand_variants in TARGETED_BRANDS.items():
        # Check if brand appears in hostname or path
        brand_hit = False
        hit_term = ""

        # Check brand key
        if brand_key in hostname or brand_key in path:
            brand_hit = True
            hit_term = brand_key
        else:
            for variant in brand_variants:
                clean_v = variant.replace(" ", "").replace("-", "")
                if clean_v in hostname or clean_v in path:
                    brand_hit = True
                    hit_term = variant
                    break

        if brand_hit:
            # Verify if the root domain IS the official brand domain
            # e.g., sbi.co.in or paypal.com are legitimate
            is_legit_root = (
                root_domain == f"{brand_key}.com"
                or root_domain == f"{brand_key}.in"
                or root_domain == f"{brand_key}.co.in"
                or root_domain == f"{brand_key}.org"
                or root_domain == f"{brand_key}.net"
            )
            for v in brand_variants:
                clean_v = v.replace(" ", "").replace("-", "")
                if root_domain.startswith(f"{clean_v}."):
                    is_legit_root = True
                    break

            if not is_legit_root:
                return RuleResult(
                    rule_id="URL-HOST-BRAND-IMPERSONATION",
                    category="deception",
                    severity=RiskLevel.HIGH,
                    title=f"Brand Impersonation Detected ({hit_term.upper()})",
                    description=(
                        f"The URL references known organization or service '{hit_term.upper()}' in its structure, "
                        f"but resolves to an unrelated domain root ('{root_domain}')."
                    ),
                    evidence={
                        "impersonated_brand": hit_term,
                        "apparent_root_domain": root_domain,
                        "context_string": full_target[:80],
                    },
                    score_contribution=35,
                )
    return None


def check_sensitive_keywords_in_path(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects authentication, verification, and banking keywords in the URL path and parameters."""
    combined_path = f"{parsed.path.lower()}&{parsed.query.lower()}"
    # Replace non-alphanumeric separators
    tokens = set(re.split(r"[/&?=_.-]+", combined_path))
    matched_keywords = tokens.intersection(SENSITIVE_KEYWORDS)

    if len(matched_keywords) >= 2:
        return RuleResult(
            rule_id="URL-PATH-SENSITIVE-KEYWORDS-MULTIPLE",
            category="content",
            severity=RiskLevel.MODERATE,
            title="Multiple Security / Authentication Keywords in Path",
            description=(
                f"The URL path contains multiple sensitive keywords ({', '.join(sorted(matched_keywords))}) "
                "commonly clustered in phishing lures targeting logins, KYC verification, or banking credentials."
            ),
            evidence={"matched_keywords": sorted(list(matched_keywords))},
            score_contribution=20,
        )
    elif len(matched_keywords) == 1:
        keyword = list(matched_keywords)[0]
        return RuleResult(
            rule_id="URL-PATH-SENSITIVE-KEYWORD-SINGLE",
            category="content",
            severity=RiskLevel.LOW,
            title=f"Authentication Keyword in Path ('{keyword}')",
            description=f"The URL path contains security-sensitive keyword '{keyword}'.",
            evidence={"matched_keyword": keyword},
            score_contribution=10,
        )
    return None


def check_open_redirect_parameters(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects embedded redirect parameters pointing to external destinations."""
    query_params = urllib.parse.parse_qs(parsed.query)
    suspicious_redirects = []

    for param_name, param_values in query_params.items():
        if param_name.lower() in OPEN_REDIRECT_PARAMS:
            for val in param_values:
                val_lower = val.lower()
                if val_lower.startswith(("http://", "https://", "//")):
                    suspicious_redirects.append({"param": param_name, "target": val[:60]})

    if suspicious_redirects:
        return RuleResult(
            rule_id="URL-PARAM-OPEN-REDIRECT",
            category="deception",
            severity=RiskLevel.MODERATE,
            title="Embedded External Redirect Parameter",
            description=(
                "The URL contains redirect parameters directing the visitor to a secondary external location, "
                "a common technique used in open-redirect phishing chains."
            ),
            evidence={"redirects": suspicious_redirects},
            score_contribution=20,
        )
    return None


def check_port_anomaly(parsed: urllib.parse.ParseResult) -> RuleResult | None:
    """Detects non-standard web server ports in the target URL."""
    if parsed.port and parsed.port not in STANDARD_WEB_PORTS:
        return RuleResult(
            rule_id="URL-STRUCT-PORT-ANOMALY",
            category="structural",
            severity=RiskLevel.MODERATE,
            title=f"Non-Standard Port ({parsed.port})",
            description=(
                f"The URL directs connections to port {parsed.port} rather than standard web ports (80/443). "
                "Unusual ports are frequently used by temporary phishing servers or compromised hosts."
            ),
            evidence={"port": parsed.port},
            score_contribution=20,
        )
    return None


def check_obfuscation_encoding(raw_url: str) -> RuleResult | None:
    """Detects double URL-encoding or excessive hex character sequences designed to evade filters."""
    double_matches = RE_DOUBLE_ENCODING.findall(raw_url)
    if double_matches:
        return RuleResult(
            rule_id="URL-OBFUSCATION-DOUBLE-ENCODED",
            category="obfuscation",
            severity=RiskLevel.HIGH,
            title="Double URL-Encoding Detected",
            description=(
                "The URL contains double-encoded characters (e.g., '%252f'), an evasive obfuscation technique "
                "used to slip past security filters and inspection engines."
            ),
            evidence={"double_encoded_sequences": double_matches[:5]},
            score_contribution=25,
        )

    excessive_hex = RE_EXCESSIVE_HEX.findall(raw_url)
    if excessive_hex:
        return RuleResult(
            rule_id="URL-OBFUSCATION-HEX-SEQUENCES",
            category="obfuscation",
            severity=RiskLevel.LOW,
            title="Excessive Percent-Encoding",
            description="The URL contains continuous chains of percent-encoded characters indicative of obfuscation.",
            evidence={"hex_sequences": excessive_hex[:3]},
            score_contribution=10,
        )
    return None


def check_excessive_length(raw_url: str) -> RuleResult | None:
    """Detects abnormally long URLs constructed to overflow address bars or conceal destination hosts."""
    url_len = len(raw_url)
    if url_len > 300:
        return RuleResult(
            rule_id="URL-STRUCT-LENGTH-EXTREME",
            category="structural",
            severity=RiskLevel.MODERATE,
            title=f"Extremely Long URL ({url_len} Characters)",
            description=(
                f"The URL is {url_len} characters long. Excessive lengths are often engineered to push "
                "malicious domains out of the visible screen area on mobile browsers."
            ),
            evidence={"length": url_len},
            score_contribution=15,
        )
    elif url_len > 150:
        return RuleResult(
            rule_id="URL-STRUCT-LENGTH-LONG",
            category="structural",
            severity=RiskLevel.LOW,
            title=f"Unusually Long URL ({url_len} Characters)",
            description=f"The URL length ({url_len} chars) exceeds typical human-readable standards.",
            evidence={"length": url_len},
            score_contribution=5,
        )
    return None

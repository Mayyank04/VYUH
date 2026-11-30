"""Static URL Analysis Engine for VYUH Threat Scanner.

Performs deterministic, zero-network, zero-DNS, zero-execution structural
and heuristic evaluation of untrusted URLs.
"""

import urllib.parse
from dataclasses import dataclass
from typing import Any

from app.scanner.rules.base import RuleResult
from app.scanner.rules.url_rules import (
    check_brand_impersonation,
    check_excessive_length,
    check_ip_literal_host,
    check_missing_or_atypical_scheme,
    check_obfuscation_encoding,
    check_open_redirect_parameters,
    check_port_anomaly,
    check_punycode_and_homograph,
    check_sensitive_keywords_in_path,
    check_subdomain_depth,
    check_suspicious_tld,
    check_unsafe_scheme,
    check_userinfo_deception,
)


@dataclass
class UrlAnalysisResult:
    """Encapsulates the static structural evaluation of a target URL."""

    raw_url: str
    normalized_url: str
    parsed_scheme: str
    parsed_host: str
    parsed_path: str
    parsed_query: str
    findings: list[RuleResult]
    metadata: dict[str, Any]


class StaticUrlAnalyzer:
    """Evaluates untrusted URLs statically without making network or DNS requests."""

    @classmethod
    def refang_url(cls, url: str) -> str:
        """Restores intentionally defanged URLs (e.g. hxxps:// or [.] delimiters) for safe parsing."""
        refanged = url.strip()
        refanged = refanged.replace("hxxps://", "https://").replace("hxxp://", "http://")
        refanged = refanged.replace("[://]", "://").replace("[:]", ":")
        refanged = refanged.replace("[.]", ".")
        refanged = refanged.replace("(.)", ".")
        refanged = refanged.replace("{.}", ".")
        return refanged

    @classmethod
    def defang_url(cls, url: str) -> str:
        """Defangs a URL so that it cannot be inadvertently activated as a hyperlink."""
        defanged = url.replace("https://", "hxxps://").replace("http://", "hxxp://")
        defanged = defanged.replace(".", "[.]")
        return defanged

    def analyze(self, raw_input: str) -> UrlAnalysisResult:
        """Executes full static heuristic analysis suite against the candidate URL."""
        cleaned_input = raw_input.strip()
        refanged = self.refang_url(cleaned_input)

        # Parse with urllib.parse
        # If user didn't include a scheme, urllib parses hostname into path
        has_scheme = "://" in refanged or refanged.startswith(
            ("javascript:", "data:", "file:", "blob:", "about:")
        )
        parse_target = refanged if has_scheme else f"http://{refanged}"

        try:
            parsed = urllib.parse.urlsplit(parse_target)
        except Exception:
            # Fallback for unparseable malformed URLs
            parsed = urllib.parse.urlsplit("")

        findings: list[RuleResult] = []

        # 1. Scheme checks
        if has_scheme:
            res = check_unsafe_scheme(parsed, refanged)
            if res:
                findings.append(res)
            res = check_missing_or_atypical_scheme(parsed, refanged)
            if res:
                findings.append(res)
        else:
            # User provided a URL without protocol scheme
            dummy_parsed = urllib.parse.urlsplit("")
            res = check_missing_or_atypical_scheme(dummy_parsed, refanged)
            if res:
                findings.append(res)

        # 2. Host checks
        res = check_ip_literal_host(parsed)
        if res:
            findings.append(res)

        res = check_punycode_and_homograph(parsed)
        if res:
            findings.append(res)

        res = check_userinfo_deception(parsed)
        if res:
            findings.append(res)

        res = check_subdomain_depth(parsed)
        if res:
            findings.append(res)

        res = check_suspicious_tld(parsed)
        if res:
            findings.append(res)

        res = check_brand_impersonation(parsed)
        if res:
            findings.append(res)

        # 3. Path & Query checks
        res = check_sensitive_keywords_in_path(parsed)
        if res:
            findings.append(res)

        res = check_open_redirect_parameters(parsed)
        if res:
            findings.append(res)

        # 4. Structural & Obfuscation checks
        res = check_port_anomaly(parsed)
        if res:
            findings.append(res)

        res = check_obfuscation_encoding(refanged)
        if res:
            findings.append(res)

        res = check_excessive_length(refanged)
        if res:
            findings.append(res)

        metadata = {
            "is_refanged": refanged != cleaned_input,
            "scheme": parsed.scheme,
            "netloc": parsed.netloc,
            "hostname": parsed.hostname or "",
            "port": parsed.port,
            "path": parsed.path,
            "query": parsed.query,
            "length": len(refanged),
        }

        return UrlAnalysisResult(
            raw_url=cleaned_input,
            normalized_url=refanged,
            parsed_scheme=parsed.scheme,
            parsed_host=parsed.hostname or "",
            parsed_path=parsed.path,
            parsed_query=parsed.query,
            findings=findings,
            metadata=metadata,
        )

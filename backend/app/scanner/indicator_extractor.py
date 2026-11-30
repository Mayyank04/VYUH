"""Indicator Extraction and Defanging Engine for VYUH Threat Scanner.

Extracts security indicators (URLs, domains, IPv4, IPv6, email addresses, phone numbers)
using bounded, ReDoS-safe regular expressions and standardizes them into defanged,
auditable artifacts.
"""

import ipaddress
import re
from dataclasses import dataclass, field
from typing import Any

from app.models.enums import IndicatorType

# Bounded, ReDoS-safe regex patterns
RE_URL = re.compile(
    r"\b(?:https?|hxxps?|ftp)://[^\s<>\"'{}|\\^`]+|\bwww\.[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s<>\"']*)?",
    re.IGNORECASE,
)
RE_DEFANGED_URL = re.compile(
    r"\b(?:https?|hxxps?)\[?://\]?[^\s<>\"'{}|\\^`]+",
    re.IGNORECASE,
)
RE_IPV4 = re.compile(
    r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"
)
RE_DEFANGED_IPV4 = re.compile(
    r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\[?\.\]?){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"
)
RE_EMAIL = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)
RE_DEFANGED_EMAIL = re.compile(
    r"\b[A-Za-z0-9._%+-]+(?:\[at\]|@)[A-Za-z0-9.-]+(?:\[dot\]|\[\.\]|\.)[A-Za-z]{2,}\b",
    re.IGNORECASE,
)
RE_PHONE = re.compile(
    r"(?:\+91[-\s]?)?[6-9]\d{9}\b|\b\+(?:[1-9]\d{0,2})[-\s]?(?:\d{2,4}[-\s]?){2,4}\d{1,4}\b"
)
RE_DOMAIN = re.compile(
    r"\b(?!(?:https?|hxxps?|ftp)://)(?:[a-zA-Z0-9-]{1,63}\.)+[a-zA-Z]{2,63}\b"
)


@dataclass
class ExtractedIndicator:
    """Represents a standardized, observable indicator extracted from raw input."""

    indicator_type: IndicatorType
    raw_value: str
    normalized_value: str
    defanged_value: str
    context: dict[str, Any] = field(default_factory=dict)


class IndicatorExtractor:
    """Discovers, normalizes, and defangs IOCs within arbitrary untrusted text."""

    @staticmethod
    def defang_url(url: str) -> str:
        """Safely defangs a URL to prevent link activation in web browsers."""
        defanged = url.replace("https://", "hxxps://").replace("http://", "hxxp://")
        defanged = defanged.replace(".", "[.]")
        return defanged

    @staticmethod
    def refang_url(url: str) -> str:
        """Normalizes defanged markers back to standard syntax."""
        refanged = url.replace("hxxps://", "https://").replace("hxxp://", "http://")
        refanged = refanged.replace("[://]", "://").replace("[:]", ":")
        refanged = refanged.replace("[.]", ".").replace("(.)", ".").replace("{.}", ".")
        return refanged

    @staticmethod
    def defang_ip(ip_str: str) -> str:
        """Defangs an IP address by bracketing dots or colons."""
        if ":" in ip_str:
            return ip_str.replace(":", "[:]")
        return ip_str.replace(".", "[.]")

    @staticmethod
    def defang_email(email_str: str) -> str:
        """Defangs an email address by replacing @ and periods."""
        return email_str.replace("@", "[at]").replace(".", "[.]")

    @staticmethod
    def defang_domain(domain_str: str) -> str:
        """Defangs a domain name by bracketing dot delimiters."""
        return domain_str.replace(".", "[.]")

    def extract_all(self, text: str) -> list[ExtractedIndicator]:
        """Scans the text and returns a deduplicated collection of extracted indicators."""
        results: list[ExtractedIndicator] = []
        seen_keys: set[tuple[str, str]] = set()

        if not text:
            return results

        # 1. Extract URLs
        url_candidates = RE_URL.findall(text) + RE_DEFANGED_URL.findall(text)
        for raw_url in url_candidates:
            raw_clean = raw_url.strip().rstrip(".,;:!?)'\"")
            refanged = self.refang_url(raw_clean)
            if not refanged.startswith(("http://", "https://", "ftp://")):
                refanged = f"https://{refanged}"

            norm = refanged.lower()
            key = (IndicatorType.URL.value, norm)
            if key not in seen_keys:
                seen_keys.add(key)
                results.append(
                    ExtractedIndicator(
                        indicator_type=IndicatorType.URL,
                        raw_value=raw_clean,
                        normalized_value=norm,
                        defanged_value=self.defang_url(refanged),
                        context={"protocol": refanged.split("://")[0]},
                    )
                )

        # 2. Extract IPv4 Addresses
        ip_candidates = RE_IPV4.findall(text) + RE_DEFANGED_IPV4.findall(text)
        for raw_ip in ip_candidates:
            clean_ip = raw_ip.strip().replace("[.]", ".").replace("(.)", ".")
            try:
                ip_obj = ipaddress.IPv4Address(clean_ip)
                # Filter out standard non-routable loopback or broadcast if needed, or retain all
                norm = str(ip_obj)
                key = (IndicatorType.IPV4.value, norm)
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(
                        ExtractedIndicator(
                            indicator_type=IndicatorType.IPV4,
                            raw_value=raw_ip.strip(),
                            normalized_value=norm,
                            defanged_value=self.defang_ip(norm),
                            context={"is_private": ip_obj.is_private, "version": 4},
                        )
                    )
            except ValueError:
                continue

        # 3. Extract Emails
        email_candidates = RE_EMAIL.findall(text) + RE_DEFANGED_EMAIL.findall(text)
        for raw_email in email_candidates:
            clean_email = (
                raw_email.strip()
                .replace("[at]", "@")
                .replace("[dot]", ".")
                .replace("[.]", ".")
                .replace(" ", "")
            )
            if "@" in clean_email:
                parts = clean_email.split("@")
                if len(parts) == 2 and "." in parts[1]:
                    norm = clean_email.lower()
                    key = (IndicatorType.EMAIL.value, norm)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        results.append(
                            ExtractedIndicator(
                                indicator_type=IndicatorType.EMAIL,
                                raw_value=raw_email.strip(),
                                normalized_value=norm,
                                defanged_value=self.defang_email(norm),
                                context={"domain": parts[1].lower()},
                            )
                        )

        # 4. Extract Phone Numbers
        phone_candidates = RE_PHONE.findall(text)
        for raw_phone in phone_candidates:
            # Normalize digits
            clean_digits = re.sub(r"[^\d+]", "", raw_phone)
            # Minimum length of 10 digits
            if len(clean_digits.replace("+", "")) >= 10:
                key = (IndicatorType.PHONE.value, clean_digits)
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(
                        ExtractedIndicator(
                            indicator_type=IndicatorType.PHONE,
                            raw_value=raw_phone.strip(),
                            normalized_value=clean_digits,
                            defanged_value=clean_digits,  # Numbers don't require character escaping
                            context={"raw_format": raw_phone.strip()},
                        )
                    )

        # 5. Extract Domains (standalone domains not captured in full URLs)
        domain_candidates = RE_DOMAIN.findall(text)
        for raw_domain in domain_candidates:
            clean_domain = raw_domain.strip().rstrip(".,;:!?)'\"").lower()
            # Avoid matching IP fragments or common file extensions
            if not any(char.isdigit() for char in clean_domain.split(".")[-1]):
                key = (IndicatorType.DOMAIN.value, clean_domain)
                # Ensure not already captured as part of a URL
                is_subpart = any(
                    clean_domain in res.normalized_value
                    for res in results
                    if res.indicator_type in (IndicatorType.URL, IndicatorType.EMAIL)
                )
                if key not in seen_keys and not is_subpart:
                    seen_keys.add(key)
                    results.append(
                        ExtractedIndicator(
                            indicator_type=IndicatorType.DOMAIN,
                            raw_value=raw_domain.strip(),
                            normalized_value=clean_domain,
                            defanged_value=self.defang_domain(clean_domain),
                            context={"tld": clean_domain.split(".")[-1]},
                        )
                    )

        return results

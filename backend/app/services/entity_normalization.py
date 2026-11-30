"""Canonical Entity Normalization Engine for VYUH ThreatGraph.

Enforces deterministic standards-based normalization across network, identity,
fraud, and payment observables while rejecting sensitive credentials and PII.
"""

import ipaddress
import re
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import idna

from app.models.enums import EntityType

# Sensitive data detection regexes
RE_CARD_NUMBER = re.compile(
    r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b|\b(?:\d{4}[-\s]){3}\d{4}\b"
)
RE_AADHAAR = re.compile(r"\b[2-9]\d{3}\s\d{4}\s\d{4}\b")
RE_SENSITIVE_SECRET = re.compile(
    r"\b(?:cvv|cvv2|pin|mpin|otp|password|passcode|secret)(?:[\s:=]+|\s+is\s+)([a-zA-Z0-9]{3,32})\b",
    re.IGNORECASE,
)

# Common analytics query parameters to strip during URL canonicalization
TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gclid",
    "fbclid",
    "msclkid",
    "dclid",
    "zanpid",
    "yclid",
    "_hsenc",
    "_hsmi",
    "mc_cid",
    "mc_eid",
}

# Major email providers where local-parts are strictly case-insensitive
CASE_INSENSITIVE_EMAIL_DOMAINS = {
    "gmail.com",
    "googlemail.com",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "yahoo.com",
    "yahoo.co.in",
    "icloud.com",
    "me.com",
    "protonmail.com",
    "proton.me",
    "aol.com",
    "zoho.com",
}

# UPI handle format
RE_UPI_HANDLE = re.compile(r"^[a-zA-Z0-9.\-_]{2,256}@[a-zA-Z]{2,64}$")

# Crypto regex patterns
RE_BTC_LEGACY_P2SH = re.compile(r"^[13][a-km-zA-HJ-NP-Z1-9]{25,34}$")
RE_BTC_BECH32 = re.compile(r"^bc1[a-z0-9]{39,59}$")
RE_ETH_ADDRESS = re.compile(r"^0x[a-fA-F0-9]{40}$")

# Incident reference pattern (supports standard hex token VYUH-YYYY-XXXXXX and alphanumeric refs)
RE_INCIDENT_REF = re.compile(r"^VYUH-\d{4}-[A-Za-z0-9_-]{4,16}$")


@dataclass
class NormalizedEntityResult:
    """Standardized representation of a resolved canonical entity."""

    entity_type: EntityType
    canonical_value: str
    safe_display_value: str
    normalized_key: str
    metadata: dict[str, Any] = field(default_factory=dict)


class EntityReferenceGenerator:
    """Generates opaque, human-friendly public identifiers for entities and relationships."""

    @classmethod
    def generate_entity_reference(cls, year: int | None = None) -> str:
        """Format: ENT-YYYY-XXXXXX (e.g. ENT-2026-A1B2C3)."""
        current_year = year or datetime.now(UTC).year
        suffix = secrets.token_hex(3).upper()
        return f"ENT-{current_year}-{suffix}"

    @classmethod
    def generate_relationship_reference(cls, year: int | None = None) -> str:
        """Format: REL-YYYY-XXXXXX (e.g. REL-2026-F9E8D7)."""
        current_year = year or datetime.now(UTC).year
        suffix = secrets.token_hex(3).upper()
        return f"REL-{current_year}-{suffix}"


class EntityNormalizer:
    """Deterministic entity normalization and sanitization service."""

    @classmethod
    def is_prohibited_sensitive_data(cls, value: str) -> bool:
        """Returns True if the value contains credit cards, Aadhaar, OTPs, or passwords."""
        if not value:
            return False
        clean = value.strip()
        if RE_CARD_NUMBER.search(clean):
            return True
        if RE_AADHAAR.search(clean):
            return True
        if RE_SENSITIVE_SECRET.search(clean):
            return True
        return False

    @classmethod
    def defang_text(cls, text: str) -> str:
        """Defangs URLs, domains, and IPs to prevent inadvertent browser activation."""
        res = text.replace("https://", "hxxps://").replace("http://", "hxxp://")
        res = res.replace(".", "[.]").replace("@", "[at]")
        return res

    @classmethod
    def normalize_domain(cls, raw: str) -> NormalizedEntityResult | None:
        """Normalizes a domain name: lowercases, converts IDN/Punycode, strips trailing dot."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        # Clean defanging markers and protocol if pasted
        domain = raw.strip().replace("[.]", ".").replace("(.)", ".")
        if "://" in domain:
            domain = domain.split("://", 1)[1]
        if "/" in domain:
            domain = domain.split("/", 1)[0]
        if ":" in domain:
            domain = domain.split(":", 1)[0]

        domain = domain.strip().rstrip(".").lower()
        if not domain or len(domain) > 253 or "." not in domain:
            return None

        try:
            # Normalize through IDNA (A-label punycode representation for canonical key)
            punycode_domain = idna.encode(domain).decode("ascii")
            unicode_domain = idna.decode(punycode_domain)
        except Exception:
            punycode_domain = domain
            unicode_domain = domain

        defanged = cls.defang_text(unicode_domain)
        return NormalizedEntityResult(
            entity_type=EntityType.DOMAIN,
            canonical_value=unicode_domain,
            safe_display_value=defanged,
            normalized_key=punycode_domain,
            metadata={"tld": punycode_domain.split(".")[-1], "is_idn": punycode_domain != unicode_domain},
        )

    @classmethod
    def normalize_ip(cls, raw: str) -> NormalizedEntityResult | None:
        """Normalizes an IPv4 or IPv6 address using standard ipaddress library."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = raw.strip().replace("[.]", ".").replace("[:]", ":")
        try:
            ip_obj = ipaddress.ip_address(clean)
        except ValueError:
            return None

        canonical = str(ip_obj)
        defanged = cls.defang_text(canonical)
        entity_type = EntityType.IPV6 if ip_obj.version == 6 else EntityType.IPV4

        return NormalizedEntityResult(
            entity_type=entity_type,
            canonical_value=canonical,
            safe_display_value=defanged,
            normalized_key=canonical.lower(),
            metadata={
                "version": ip_obj.version,
                "is_private": ip_obj.is_private,
                "is_loopback": ip_obj.is_loopback,
                "is_global": ip_obj.is_global,
            },
        )

    @classmethod
    def normalize_url(cls, raw: str) -> NormalizedEntityResult | None:
        """Normalizes a URL: canonical scheme, host, path, deterministic query parameters."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = raw.strip()
        # Case-insensitively convert defanged hxxp/hxxps to http/https
        clean = re.sub(
            r"^hxxps?://",
            lambda m: "https://" if m.group(0).lower().startswith("hxxps") else "http://",
            clean,
            flags=re.IGNORECASE,
        )
        clean = clean.replace("[.]", ".").replace("[://]", "://")
        if not clean.lower().startswith(("http://", "https://")):
            clean = f"https://{clean}"

        try:
            parsed = urlparse(clean)
        except Exception:
            return None

        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https"):
            return None

        netloc = parsed.netloc.lower()
        if "@" in netloc:
            # Strip userinfo for canonical key to prevent embedding credentials
            netloc = netloc.split("@", 1)[1]

        # Extract port if present
        host = netloc
        port = None
        if ":" in netloc:
            parts = netloc.split(":", 1)
            host = parts[0]
            port = parts[1]

        # IDNA normalization for host
        try:
            puny_host = idna.encode(host).decode("ascii")
            unicode_host = idna.decode(puny_host)
        except Exception:
            puny_host = host
            unicode_host = host

        omit_port = (scheme == "http" and port == "80") or (scheme == "https" and port == "443")
        canonical_netloc = unicode_host.lower() + (f":{port}" if port and not omit_port else "")


        # Normalize path
        path = parsed.path or "/"
        # Collapse multi slashes
        path = re.sub(r"/{2,}", "/", path)

        # Sort query params deterministically, omitting transient tracking tokens
        query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
        filtered_query = [
            (k, v) for k, v in query_pairs if k.lower() not in TRACKING_PARAMS
        ]
        filtered_query.sort(key=lambda item: (item[0], item[1]))
        normalized_query = urlencode(filtered_query)

        # Fragments are stripped per security URL canonicalization standard
        canonical_url = urlunparse((scheme, canonical_netloc, path, "", normalized_query, ""))
        normalized_key = urlunparse((scheme, puny_host + (f":{port}" if port else ""), path, "", normalized_query, "")).lower()

        defanged = cls.defang_text(canonical_url)
        return NormalizedEntityResult(
            entity_type=EntityType.URL,
            canonical_value=canonical_url,
            safe_display_value=defanged,
            normalized_key=normalized_key,
            metadata={"domain": unicode_host, "scheme": scheme, "has_query": bool(normalized_query)},
        )

    @classmethod
    def normalize_email(cls, raw: str) -> NormalizedEntityResult | None:
        """Normalizes an email address with cautious local-part handling."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = raw.strip().replace("[at]", "@").replace("[dot]", ".").replace("[.]", ".")
        clean = clean.replace(" ", "")
        if "@" not in clean:
            return None

        parts = clean.split("@")
        if len(parts) != 2:
            return None

        local_part, domain_part = parts[0].strip(), parts[1].strip().lower()
        if not local_part or not domain_part or "." not in domain_part:
            return None

        # Normalize domain part via IDNA
        try:
            puny_domain = idna.encode(domain_part).decode("ascii")
            unicode_domain = idna.decode(puny_domain)
        except Exception:
            puny_domain = domain_part
            unicode_domain = domain_part

        # Check if local-part should be lowercased
        if unicode_domain in CASE_INSENSITIVE_EMAIL_DOMAINS:
            canonical_local = local_part.lower()
        else:
            canonical_local = local_part

        canonical_email = f"{canonical_local}@{unicode_domain}"
        normalized_key = f"{local_part.lower()}@{puny_domain}".lower()
        defanged = f"{canonical_local}[at]{cls.defang_text(unicode_domain)}"

        return NormalizedEntityResult(
            entity_type=EntityType.EMAIL,
            canonical_value=canonical_email,
            safe_display_value=defanged,
            normalized_key=normalized_key,
            metadata={"domain": unicode_domain},
        )

    @classmethod
    def normalize_phone(cls, raw: str, default_country: str = "IN") -> NormalizedEntityResult | None:
        """Normalizes phone numbers, preserving ambiguity when country format is not definitively known."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = raw.strip()
        digits_only = re.sub(r"[^\d+]", "", clean)
        raw_digits = digits_only.replace("+", "")

        if len(raw_digits) < 7 or len(raw_digits) > 15:
            return None

        # Indian phone number normalization (starts with +91, 91, or 10 digits starting with 6-9)
        is_india = False
        if clean.startswith("+91") and len(raw_digits) == 12:
            is_india = True
            phone_num = f"+91{raw_digits[2:]}"
        elif raw_digits.startswith("91") and len(raw_digits) == 12 and raw_digits[2] in "6789":
            is_india = True
            phone_num = f"+91{raw_digits[2:]}"
        elif len(raw_digits) == 10 and raw_digits[0] in "6789" and default_country == "IN":
            is_india = True
            phone_num = f"+91{raw_digits}"
        elif clean.startswith("+"):
            # International number with country code
            phone_num = f"+{raw_digits}"
        else:
            # Preserving national ambiguity without guessing country
            phone_num = raw_digits

        safe_display = phone_num
        normalized_key = phone_num.replace("+", "")

        return NormalizedEntityResult(
            entity_type=EntityType.PHONE,
            canonical_value=phone_num,
            safe_display_value=safe_display,
            normalized_key=normalized_key,
            metadata={"is_india": is_india, "digit_count": len(raw_digits)},
        )

    @classmethod
    def normalize_upi(cls, raw: str) -> NormalizedEntityResult | None:
        """Normalizes Indian UPI virtual payment address (e.g. username@okhdfcbank)."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = raw.strip().lower()
        if not RE_UPI_HANDLE.match(clean):
            return None

        # Exclude typical email domains from being misclassified as UPI if no payment context
        parts = clean.split("@")
        if parts[1] in CASE_INSENSITIVE_EMAIL_DOMAINS:
            return None

        return NormalizedEntityResult(
            entity_type=EntityType.UPI_ID,
            canonical_value=clean,
            safe_display_value=clean,
            normalized_key=clean,
            metadata={"handle": parts[1]},
        )

    @classmethod
    def normalize_crypto(cls, raw: str) -> NormalizedEntityResult | None:
        """Validates and normalizes cryptocurrency addresses (BTC, ETH)."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = raw.strip()
        crypto_type = None

        if RE_ETH_ADDRESS.match(clean):
            crypto_type = "ethereum"
            canonical = clean.lower()
            key = canonical
        elif RE_BTC_BECH32.match(clean.lower()):
            crypto_type = "bitcoin_bech32"
            canonical = clean.lower()
            key = canonical
        elif RE_BTC_LEGACY_P2SH.match(clean):
            crypto_type = "bitcoin_legacy"
            canonical = clean
            key = canonical
        else:
            return None

        return NormalizedEntityResult(
            entity_type=EntityType.CRYPTO_ADDRESS,
            canonical_value=canonical,
            safe_display_value=canonical,
            normalized_key=key,
            metadata={"network": crypto_type},
        )

    @classmethod
    def normalize_social_handle(cls, raw: str, platform: str | None = None) -> NormalizedEntityResult | None:
        """Normalizes social media handles (e.g. @username on Telegram, Instagram, X)."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = raw.strip()
        detected_platform = platform or "generic"

        if ":" in clean and not clean.startswith(("http", "https")):
            parts = clean.split(":", 1)
            detected_platform = parts[0].strip().lower()
            clean = parts[1].strip()

        clean_handle = clean.lstrip("@").strip().lower()
        if not clean_handle or len(clean_handle) > 64 or not re.match(r"^[a-zA-Z0-9._]+$", clean_handle):
            return None

        canonical = f"{detected_platform}:@{clean_handle}"
        normalized_key = f"{detected_platform}:{clean_handle}"

        return NormalizedEntityResult(
            entity_type=EntityType.SOCIAL_HANDLE,
            canonical_value=canonical,
            safe_display_value=f"@{clean_handle} ({detected_platform})",
            normalized_key=normalized_key,
            metadata={"platform": detected_platform, "handle": clean_handle},
        )

    @classmethod
    def normalize_messaging_account(cls, raw: str, platform: str | None = None) -> NormalizedEntityResult | None:
        """Normalizes messaging app accounts (e.g. WhatsApp, Telegram, Signal)."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = raw.strip()
        detected_platform = platform or "messaging"
        if ":" in clean and not clean.startswith(("http", "https")):
            parts = clean.split(":", 1)
            detected_platform = parts[0].strip().lower()
            clean = parts[1].strip()

        clean = clean.strip()
        canonical = f"{detected_platform}:{clean}"
        normalized_key = f"{detected_platform}:{clean.lower()}"

        return NormalizedEntityResult(
            entity_type=EntityType.MESSAGING_ACCOUNT,
            canonical_value=canonical,
            safe_display_value=canonical,
            normalized_key=normalized_key,
            metadata={"platform": detected_platform},
        )

    @classmethod
    def normalize_organization_brand(cls, raw: str) -> NormalizedEntityResult | None:
        """Normalizes impersonated organization or brand names."""
        if not raw or cls.is_prohibited_sensitive_data(raw):
            return None

        clean = re.sub(r"\s+", " ", raw.strip())
        if not clean or len(clean) > 128:
            return None

        canonical = clean.title()
        normalized_key = clean.lower()

        return NormalizedEntityResult(
            entity_type=EntityType.ORGANIZATION_BRAND,
            canonical_value=canonical,
            safe_display_value=canonical,
            normalized_key=normalized_key,
            metadata={"raw_brand": clean},
        )

    @classmethod
    def normalize_incident(cls, raw: str) -> NormalizedEntityResult | None:
        """Normalizes an incident report reference identifier (e.g. VYUH-2026-F9A1B2)."""
        if not raw:
            return None
        clean = raw.strip().upper()
        if not RE_INCIDENT_REF.match(clean):
            return None

        return NormalizedEntityResult(
            entity_type=EntityType.INCIDENT,
            canonical_value=clean,
            safe_display_value=clean,
            normalized_key=clean,
            metadata={"is_incident_reference": True},
        )

    @classmethod
    def normalize(
        cls,
        entity_type: str | EntityType,
        raw_value: str,
        context: dict[str, Any] | None = None,
    ) -> NormalizedEntityResult | None:
        """Dispatches normalization based on requested entity_type or autodetects."""
        type_str = entity_type.value if isinstance(entity_type, EntityType) else str(entity_type).lower()
        ctx = context or {}

        if type_str == EntityType.DOMAIN.value:
            return cls.normalize_domain(raw_value)
        elif type_str in (EntityType.IPV4.value, EntityType.IPV6.value, "ip"):
            return cls.normalize_ip(raw_value)
        elif type_str == EntityType.URL.value:
            return cls.normalize_url(raw_value)
        elif type_str == EntityType.EMAIL.value:
            return cls.normalize_email(raw_value)
        elif type_str == EntityType.PHONE.value:
            return cls.normalize_phone(raw_value, default_country=ctx.get("country", "IN"))
        elif type_str == EntityType.UPI_ID.value:
            return cls.normalize_upi(raw_value)
        elif type_str == EntityType.CRYPTO_ADDRESS.value:
            return cls.normalize_crypto(raw_value)
        elif type_str == EntityType.SOCIAL_HANDLE.value:
            return cls.normalize_social_handle(raw_value, platform=ctx.get("platform"))
        elif type_str == EntityType.MESSAGING_ACCOUNT.value:
            return cls.normalize_messaging_account(raw_value, platform=ctx.get("platform"))
        elif type_str == EntityType.ORGANIZATION_BRAND.value:
            return cls.normalize_organization_brand(raw_value)
        elif type_str == EntityType.INCIDENT.value:
            return cls.normalize_incident(raw_value)
        else:
            # Fallback auto-detection attempt
            for handler in (
                cls.normalize_domain,
                cls.normalize_ip,
                cls.normalize_url,
                cls.normalize_email,
                cls.normalize_phone,
                cls.normalize_upi,
                cls.normalize_crypto,
                cls.normalize_incident,
            ):
                res = handler(raw_value)  # type: ignore
                if res:
                    return res

        return None

"""Privacy Validation, Sensitive Indicator Protection, and Defanging for VYUH Phase 9."""

import ipaddress
import re
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.models.enums import IntelIndicatorType
from app.services.entity_normalization import (
    RE_AADHAAR,
    RE_CARD_NUMBER,
    RE_SENSITIVE_SECRET,
    TRACKING_PARAMS,
)

# Query parameter names that frequently carry auth/session/reset/PII secrets
SENSITIVE_QUERY_KEYS: frozenset[str] = frozenset({
    "token",
    "auth",
    "auth_token",
    "access_token",
    "refresh_token",
    "id_token",
    "session",
    "session_id",
    "sid",
    "jsessionid",
    "phpsessid",
    "key",
    "api_key",
    "apikey",
    "secret",
    "password",
    "passwd",
    "pwd",
    "otp",
    "pin",
    "reset",
    "reset_token",
    "code",
    "email",
    "user",
    "username",
    "phone",
})

INTERNAL_HOST_SUFFIXES: tuple[str, ...] = (
    ".local",
    ".internal",
    ".corp",
    ".lan",
    ".home",
    ".intranet",
    ".localhost",
)

RE_EMAIL_INLINE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
RE_JWT_OR_KEY = re.compile(r"\b(?:eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,})\b")
RE_MD5 = re.compile(r"^[a-fA-F0-9]{32}$")
RE_SHA1 = re.compile(r"^[a-fA-F0-9]{40}$")
RE_SHA256 = re.compile(r"^[a-fA-F0-9]{64}$")
RE_DOMAIN = re.compile(r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$")


@dataclass
class PrivacyValidationResult:
    """Outcome of pre-transmission indicator privacy & safety validation."""

    is_allowed: bool
    indicator_type: IntelIndicatorType
    original_defanged: str
    sanitized_indicator: str
    sanitized_defanged: str
    was_transformed: bool = False
    rejection_reason: str | None = None
    warnings: list[str] = field(default_factory=list)
    transformation_notes: list[str] = field(default_factory=list)


def defang_indicator(indicator_type: IntelIndicatorType, value: str) -> str:
    """Produces a non-clickable, safe-to-display representation of any indicator."""
    val = value.strip()
    if indicator_type == IntelIndicatorType.URL:
        val = val.replace("https://", "hxxps://").replace("http://", "hxxp://")
        return val.replace(".", "[.]")
    if indicator_type in (IntelIndicatorType.DOMAIN, IntelIndicatorType.IPV4):
        return val.replace(".", "[.]")
    if indicator_type == IntelIndicatorType.IPV6:
        return val.replace(":", "[:]")
    return val


def _is_private_or_internal_host(host: str) -> tuple[bool, str | None]:
    h = host.lower().strip().rstrip(".")
    if not h or h == "localhost" or "." not in h:
        return True, f"Internal or single-label hostname '{h}' cannot be transmitted externally."
    for suffix in INTERNAL_HOST_SUFFIXES:
        if h.endswith(suffix):
            return True, f"Private internal hostname '{h}' blocked by privacy policy."
    try:
        ip_obj = ipaddress.ip_address(h.strip("[]"))
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_reserved
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_unspecified
        ):
            return True, f"Private/non-routable IP address '{h}' cannot be transmitted externally."
    except ValueError:
        pass
    return False, None


class IndicatorPrivacyValidator:
    """Validates and safely transforms indicators prior to external lookup consent."""

    @classmethod
    def validate(cls, indicator_type: IntelIndicatorType, raw_value: str) -> PrivacyValidationResult:
        val = raw_value.strip()
        orig_defanged = defang_indicator(indicator_type, val)

        if not val or len(val) > 2048:
            return PrivacyValidationResult(
                is_allowed=False,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator="",
                sanitized_defanged="",
                rejection_reason="Indicator is empty or exceeds maximum safe length (2048 chars).",
            )

        # 1. Global Secret / PII Scrubbing Checks
        if RE_CARD_NUMBER.search(val):
            return PrivacyValidationResult(
                is_allowed=False,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator="",
                sanitized_defanged="",
                rejection_reason="Blocked: Indicator contains a payment card number pattern.",
            )
        if RE_AADHAAR.search(val):
            return PrivacyValidationResult(
                is_allowed=False,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator="",
                sanitized_defanged="",
                rejection_reason="Blocked: Indicator contains an Aadhaar identifier pattern.",
            )
        if RE_SENSITIVE_SECRET.search(val) or RE_JWT_OR_KEY.search(val):
            return PrivacyValidationResult(
                is_allowed=False,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator="",
                sanitized_defanged="",
                rejection_reason="Blocked: Indicator appears to contain a credential, OTP, PIN, or API token.",
            )
        if RE_EMAIL_INLINE.search(val) and indicator_type != IntelIndicatorType.URL:
            return PrivacyValidationResult(
                is_allowed=False,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator="",
                sanitized_defanged="",
                rejection_reason="Blocked: Personal email addresses cannot be transmitted to external intelligence providers.",
            )

        # 2. Type-specific validation & safe transformation
        if indicator_type in (IntelIndicatorType.IPV4, IntelIndicatorType.IPV6):
            try:
                ip_obj = ipaddress.ip_address(val)
            except ValueError:
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason=f"Invalid {indicator_type.value.upper()} address format.",
                )
            if indicator_type == IntelIndicatorType.IPV4 and ip_obj.version != 4:
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason="Expected IPv4 address.",
                )
            if indicator_type == IntelIndicatorType.IPV6 and ip_obj.version != 6:
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason="Expected IPv6 address.",
                )
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_reserved
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_unspecified
            ):
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason=f"Blocked: Non-public IP address ({val}) cannot be transmitted externally.",
                )
            canon = str(ip_obj)
            return PrivacyValidationResult(
                is_allowed=True,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator=canon,
                sanitized_defanged=defang_indicator(indicator_type, canon),
            )

        if indicator_type == IntelIndicatorType.DOMAIN:
            dom = val.lower().rstrip(".")
            is_priv, reason = _is_private_or_internal_host(dom)
            if is_priv:
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason=reason,
                )
            if not RE_DOMAIN.match(dom):
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason="Invalid public domain format.",
                )
            return PrivacyValidationResult(
                is_allowed=True,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator=dom,
                sanitized_defanged=defang_indicator(indicator_type, dom),
            )

        if indicator_type in (IntelIndicatorType.MD5, IntelIndicatorType.SHA1, IntelIndicatorType.SHA256):
            h = val.lower()
            pat = {
                IntelIndicatorType.MD5: RE_MD5,
                IntelIndicatorType.SHA1: RE_SHA1,
                IntelIndicatorType.SHA256: RE_SHA256,
            }[indicator_type]
            if not pat.match(h):
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason=f"Invalid {indicator_type.value.upper()} hex digest.",
                )
            return PrivacyValidationResult(
                is_allowed=True,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator=h,
                sanitized_defanged=h,
            )

        if indicator_type == IntelIndicatorType.URL:
            parsed = urlparse(val)
            if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason="Only public http:// or https:// URLs with a valid hostname are permitted.",
                )

            is_priv, reason = _is_private_or_internal_host(parsed.hostname)
            if is_priv:
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason=reason,
                )

            was_transformed = False
            notes: list[str] = []
            warnings: list[str] = []

            # Strip embedded credentials (user:pass@host)
            netloc = parsed.hostname.lower()
            if parsed.port:
                netloc = f"{netloc}:{parsed.port}"
            if parsed.username or parsed.password:
                was_transformed = True
                notes.append("Stripped embedded username/password credentials from URL authority.")
                warnings.append("Original URL contained embedded credentials; review sanitized target before confirming.")

            # Strip sensitive query params, tracking params, or inline emails in query values
            kept_params: list[tuple[str, str]] = []
            for k, v in parse_qsl(parsed.query, keep_blank_values=True):
                kl = k.lower()
                if kl in SENSITIVE_QUERY_KEYS or kl in TRACKING_PARAMS or RE_EMAIL_INLINE.search(v) or RE_JWT_OR_KEY.search(v):
                    was_transformed = True
                    notes.append(f"Removed sensitive/tracking query parameter '{k}'.")
                else:
                    kept_params.append((k, v))

            # Strip fragment
            if parsed.fragment:
                was_transformed = True
                notes.append("Removed URL fragment (#...).")

            # Check path for inline email
            clean_path = parsed.path or "/"
            if RE_EMAIL_INLINE.search(clean_path):
                return PrivacyValidationResult(
                    is_allowed=False,
                    indicator_type=indicator_type,
                    original_defanged=orig_defanged,
                    sanitized_indicator="",
                    sanitized_defanged="",
                    rejection_reason="Blocked: URL path contains an embedded email address.",
                )

            sanitized = urlunparse((
                parsed.scheme.lower(),
                netloc,
                clean_path,
                "",
                urlencode(kept_params),
                "",
            ))
            return PrivacyValidationResult(
                is_allowed=True,
                indicator_type=indicator_type,
                original_defanged=orig_defanged,
                sanitized_indicator=sanitized,
                sanitized_defanged=defang_indicator(indicator_type, sanitized),
                was_transformed=was_transformed,
                warnings=warnings,
                transformation_notes=notes,
            )

        return PrivacyValidationResult(
            is_allowed=False,
            indicator_type=indicator_type,
            original_defanged=orig_defanged,
            sanitized_indicator="",
            sanitized_defanged="",
            rejection_reason=f"Unsupported indicator type: {indicator_type}",
        )

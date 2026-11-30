"""Campaign Detection Rules, Signal Specificity Taxonomy, and Generic Infrastructure Policy for VYUH."""

import ipaddress
from typing import Any

from app.models.enums import EntityType, SignalSpecificity
from app.models.threatgraph import GraphEntity

# Generic/Public email providers used by billions of legitimate citizens
GENERIC_EMAIL_DOMAINS: frozenset[str] = frozenset({
    "gmail.com",
    "googlemail.com",
    "yahoo.com",
    "yahoo.co.in",
    "hotmail.com",
    "outlook.com",
    "live.com",
    "icloud.com",
    "proton.me",
    "protonmail.com",
    "mail.ru",
    "zoho.com",
    "yandex.com",
    "aol.com",
})

# Public URL Shortening platforms
GENERIC_URL_SHORTENERS: frozenset[str] = frozenset({
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "cutt.ly",
    "tiny.cc",
    "rb.gy",
    "rebrand.ly",
})

# Generic Messaging and Social Platforms
GENERIC_MESSAGING_PLATFORMS: frozenset[str] = frozenset({
    "t.me",
    "telegram.me",
    "wa.me",
    "api.whatsapp.com",
    "web.whatsapp.com",
    "instagram.com",
    "facebook.com",
    "fb.com",
    "twitter.com",
    "x.com",
    "linkedin.com",
})

# Known Public Anycast DNS / CDN / Public resolver IP addresses
KNOWN_PUBLIC_IPS: frozenset[str] = frozenset({
    "8.8.8.8",
    "8.8.4.4",
    "1.1.1.1",
    "1.0.0.1",
    "9.9.9.9",
    "149.112.112.112",
    "208.67.222.222",
    "208.67.220.220",
})


class CampaignRulesEngine:
    """Evaluates entity specificity, detects generic infrastructure, and validates candidate signals."""

    @staticmethod
    def is_generic_infrastructure(entity: GraphEntity) -> tuple[bool, str]:
        """Determines if an entity represents generic shared infrastructure rather than attacker-controlled infrastructure.

        Returns (is_generic, rationale).
        """
        etype = entity.entity_type
        val = entity.canonical_value.lower().strip()

        # 1. Email check
        if etype == EntityType.EMAIL.value:
            if "@" in val:
                domain = val.split("@", 1)[1]
                if domain in GENERIC_EMAIL_DOMAINS:
                    return True, f"Generic consumer mail provider ({domain}) used by legitimate users globally."

        # 2. Domain check
        if etype == EntityType.DOMAIN.value:
            if val in GENERIC_EMAIL_DOMAINS:
                return True, f"Public email domain ({val})."
            if val in GENERIC_URL_SHORTENERS:
                return True, f"Public URL shortening service ({val})."
            if val in GENERIC_MESSAGING_PLATFORMS:
                return True, f"Public messaging/social platform domain ({val})."

        # 3. URL check
        if etype == EntityType.URL.value:
            for shortener in GENERIC_URL_SHORTENERS:
                if f"://{shortener}" in val or f"/{shortener}" in val:
                    return True, f"URL shortener redirection host ({shortener})."
            for platform in GENERIC_MESSAGING_PLATFORMS:
                if f"://{platform}" in val and len(val.split("/")) <= 4:
                    return True, f"Generic social/messaging platform root ({platform})."

        # 4. IP check
        if etype in (EntityType.IPV4.value, EntityType.IPV6.value):
            if val in KNOWN_PUBLIC_IPS:
                return True, f"Public resolver / anycast infrastructure IP ({val})."
            try:
                ip_obj = ipaddress.ip_address(val)
                if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved or ip_obj.is_multicast:
                    return True, f"Non-routable / private network address ({val})."
            except ValueError:
                pass

        # 5. Organization Brand
        if etype == EntityType.ORGANIZATION_BRAND.value:
            return True, f"Organization / Brand target ({val}) is a targeted entity, not perpetrator infrastructure."

        return False, ""

    @classmethod
    def evaluate_signal_specificity(cls, entity: GraphEntity) -> SignalSpecificity:
        """Categorizes the diagnostic specificity of an entity for campaign formation."""
        is_generic, _ = cls.is_generic_infrastructure(entity)
        if is_generic:
            return SignalSpecificity.GENERIC_INFRASTRUCTURE

        etype = entity.entity_type

        # High Specificity: Unique, attacker-registered or financial transaction endpoints
        if etype in (
            EntityType.UPI_ID.value,
            EntityType.CRYPTO_ADDRESS.value,
        ):
            return SignalSpecificity.HIGH

        if etype == EntityType.DOMAIN.value:
            return SignalSpecificity.HIGH

        if etype == EntityType.URL.value:
            return SignalSpecificity.HIGH

        if etype == EntityType.PHONE.value:
            return SignalSpecificity.HIGH

        # Moderate Specificity: Custom domain email or distinctive handle
        if etype in (
            EntityType.EMAIL.value,
            EntityType.SOCIAL_HANDLE.value,
            EntityType.MESSAGING_ACCOUNT.value,
        ):
            return SignalSpecificity.MODERATE

        # Low Specificity: Raw public IP (often shared or dynamic cloud)
        if etype in (EntityType.IPV4.value, EntityType.IPV6.value):
            return SignalSpecificity.LOW

        return SignalSpecificity.LOW

    @classmethod
    def validate_candidate_eligibility(
        cls,
        pivot_entity: GraphEntity,
        incidents: list[Any],
        supporting_entities: list[GraphEntity],
    ) -> tuple[bool, str]:
        """Validates whether a cluster meets candidate formation rules.

        Returns (is_eligible, rejection_reason).
        """
        # Rule 1: Minimum incident count
        if len(incidents) < 2:
            return False, f"Insufficient incidents: Cluster contains {len(incidents)} incident(s), minimum 2 required."

        # Rule 2: Pivot entity specificity
        specificity = cls.evaluate_signal_specificity(pivot_entity)
        if specificity == SignalSpecificity.GENERIC_INFRASTRUCTURE:
            return (
                False,
                f"Generic infrastructure rejection: Pivot entity '{pivot_entity.safe_display_value}' "
                f"({pivot_entity.entity_type}) is generic infrastructure.",
            )

        if specificity == SignalSpecificity.LOW:
            # Low specificity (e.g. raw IP) cannot form a candidate on its own without supporting high-specificity signals
            has_high_supporting = any(
                cls.evaluate_signal_specificity(e) == SignalSpecificity.HIGH
                for e in supporting_entities
            )
            if not has_high_supporting:
                return (
                    False,
                    f"Low specificity rejection: Pivot entity '{pivot_entity.safe_display_value}' "
                    f"has LOW diagnostic specificity and lacks corroborating high-specificity infrastructure.",
                )

        return True, ""

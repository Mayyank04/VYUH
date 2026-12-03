"""Incident intake intelligence, indicator extraction, data minimization, and deterministic summarization."""

import datetime
import re
import secrets
from typing import Any

from app.models.enums import IncidentCategory, IncidentChannel, IncidentPriority
from app.scanner.indicator_extractor import ExtractedIndicator, IndicatorExtractor

# Sensitive data patterns for minimization and redaction
RE_CARD_NUMBER = re.compile(r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b|\b(?:\d{4}[-\s]){3}\d{4}\b")
RE_AADHAAR = re.compile(r"\b[2-9]\d{3}\s\d{4}\s\d{4}\b")
RE_CVV_PIN = re.compile(
    r"\b(cvv|cvv2|pin|mpin|otp|passcode|password|secret)(?:[\s:=]+|\s+is\s+)([a-zA-Z0-9!@#$%^&*_.-]{3,32})\b",
    re.IGNORECASE,
)


class DataMinimizer:
    """Detects and safely redacts accidental submissions of sensitive payment secrets or government IDs."""

    @classmethod
    def sanitize_text(cls, text: str | None) -> tuple[str, bool]:
        """Redacts raw payment cards, CVVs, PINs, and Aadhaar numbers, returning (sanitized_text, was_redacted)."""
        if not text:
            return "", False

        redacted = False
        result = text

        # Redact credit/debit card numbers preserving last 4 digits
        def redact_card(match: re.Match) -> str:
            nonlocal redacted
            redacted = True
            raw = re.sub(r"[-\s]", "", match.group(0))
            return f"[REDACTED-CARD-*{raw[-4:]}]"

        result = RE_CARD_NUMBER.sub(redact_card, result)

        # Redact 12-digit Aadhaar numbers preserving last 4 digits
        def redact_aadhaar(match: re.Match) -> str:
            nonlocal redacted
            redacted = True
            raw = match.group(0).replace(" ", "")
            return f"[REDACTED-AADHAAR-*{raw[-4:]}]"

        result = RE_AADHAAR.sub(redact_aadhaar, result)

        # Redact raw CVVs or PINs
        if RE_CVV_PIN.search(result):
            redacted = True
            result = RE_CVV_PIN.sub(r"\1: [REDACTED-SECRET]", result)

        return result, redacted


class ReferenceIdGenerator:
    """Generates unique, collision-resistant, human-friendly incident reference identifiers."""

    @classmethod
    def generate_reference(cls, year: int | None = None) -> str:
        """Generates identifiers matching format VYUH-YYYY-XXXXXX (e.g. VYUH-2026-F9A1B2)."""
        current_year = year or datetime.datetime.now(datetime.UTC).year
        random_suffix = secrets.token_hex(3).upper()
        return f"VYUH-{current_year}-{random_suffix}"


class IncidentIndicatorMapper:
    """Reuses Phase 3 IndicatorExtractor to discover and map observables with provenance."""

    def __init__(self) -> None:
        self.extractor = IndicatorExtractor()

    def extract_from_report(
        self,
        description: str,
        message_content: str | None = None,
        target_url: str | None = None,
        suspected_sender: str | None = None,
        affected_service: str | None = None,
    ) -> list[dict[str, Any]]:
        """Extracts indicators across all input vectors and attaches origin provenance."""
        field_sources = [
            ("target_url", target_url or "", "high"),
            ("suspected_sender", suspected_sender or "", "high"),
            ("message_content", message_content or "", "medium"),
            ("description", description, "medium"),
            ("affected_service", affected_service or "", "low"),
        ]

        # Tracking (indicator_type, normalized_value) -> indicator dictionary
        dedup_map: dict[tuple[str, str], dict[str, Any]] = {}

        for field_name, content, default_confidence in field_sources:
            if not content.strip():
                continue

            extracted: list[ExtractedIndicator] = self.extractor.extract_all(content)

            for ind in extracted:
                type_key = ind.indicator_type.value
                norm_key = ind.normalized_value
                combo_key = (type_key, norm_key)

                # Context snippet around first occurrence in source text
                snippet = None
                raw_idx = content.find(ind.raw_value)
                if raw_idx != -1:
                    start = max(0, raw_idx - 30)
                    end = min(len(content), raw_idx + len(ind.raw_value) + 30)
                    snippet = content[start:end].strip()

                if combo_key not in dedup_map:
                    dedup_map[combo_key] = {
                        "indicator_type": type_key,
                        "raw_value": ind.raw_value,
                        "normalized_value": norm_key,
                        "defanged_value": ind.defanged_value,
                        "source_field": field_name,
                        "context_snippet": snippet[:250] if snippet else None,
                        "confidence": default_confidence,
                        "other_sources": [],
                    }
                else:
                    # Record secondary provenance without losing first origin
                    if field_name != dedup_map[combo_key]["source_field"]:
                        dedup_map[combo_key]["other_sources"].append(field_name)

        return list(dedup_map.values())


class DeterministicSummaryGenerator:
    """Generates concise, factual, victim-neutral incident summaries without LLM dependence."""

    @classmethod
    def generate_summary(
        cls,
        category: IncidentCategory,
        title: str,
        channel: IncidentChannel,
        ongoing: bool,
        financial_loss_occurred: bool,
        estimated_loss_amount: float | None,
        currency: str,
        indicators_count: int,
        affected_service: str | None = None,
    ) -> str:
        """Assembles a transparent, structured summary statement."""
        category_label = category.value.replace("_", " ").title()
        channel_label = channel.value.replace("_", " ").title()

        parts = [
            f"Reported incident of {category_label} via {channel_label}.",
        ]

        if affected_service:
            parts.append(f"Targeted or impersonated service: {affected_service}.")

        if ongoing:
            parts.append("The citizen indicates this incident or threat is currently ongoing.")

        if financial_loss_occurred and estimated_loss_amount is not None:
            parts.append(f"Financial loss reported: {currency} {estimated_loss_amount:,.2f}.")
        elif financial_loss_occurred:
            parts.append("Financial loss reported (amount unstated).")
        else:
            parts.append("No financial loss reported.")

        if indicators_count > 0:
            parts.append(f"{indicators_count} security indicator(s) were extracted and defanged for triage.")
        else:
            parts.append("No direct network indicators extracted from input text.")

        return " ".join(parts)


class PriorityClassifier:
    """Calculates an explainable default priority tier based on objective threat signals."""

    @classmethod
    def evaluate_priority(
        cls,
        category: IncidentCategory,
        ongoing: bool,
        financial_loss_occurred: bool,
        estimated_loss_amount: float | None,
        account_access_affected: bool,
        personal_data_exposed: bool,
    ) -> tuple[IncidentPriority, str]:
        """Returns (priority, explainable_reason)."""
        # Urgent conditions: Ongoing extortion, digital arrest, or massive ongoing active loss
        if ongoing and category in (IncidentCategory.DIGITAL_ARREST, IncidentCategory.ACCOUNT_TAKEOVER):
            return (
                IncidentPriority.URGENT,
                "Ongoing active intimidation or account takeover reported requiring immediate intervention.",
            )

        if ongoing and financial_loss_occurred:
            return (
                IncidentPriority.URGENT,
                "Ongoing active incident with continuing financial loss reported.",
            )

        # High conditions: Completed financial loss over threshold or credentials/account compromised
        if financial_loss_occurred and (estimated_loss_amount or 0) >= 50000:
            return (
                IncidentPriority.HIGH,
                f"Significant financial impact reported ({estimated_loss_amount:,.0f}).",
            )

        if account_access_affected or category in (
            IncidentCategory.ACCOUNT_TAKEOVER,
            IncidentCategory.BANKING_FRAUD,
            IncidentCategory.UPI_PAYMENT_FRAUD,
            IncidentCategory.DIGITAL_ARREST,
        ):
            return (
                IncidentPriority.HIGH,
                "Unauthorized financial mechanism or account compromise indicated.",
            )

        if ongoing:
            return (
                IncidentPriority.HIGH,
                "Citizen indicates active ongoing threat activity requiring timely triage.",
            )

        if personal_data_exposed or category in (
            IncidentCategory.IDENTITY_IMPERSONATION,
            IncidentCategory.MALICIOUS_APP,
            IncidentCategory.OTP_FRAUD,
        ):
            return (
                IncidentPriority.NORMAL,
                "Identity or device exposure indicated without immediate confirmed account lock.",
            )

        # Normal default
        return (
            IncidentPriority.NORMAL,
            "Standard fraud intake triage criteria met.",
        )

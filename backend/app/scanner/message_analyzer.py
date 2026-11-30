"""Phishing and Fraud Message Intelligence Engine for VYUH Threat Scanner.

Statically analyzes suspicious communications (SMS, WhatsApp, emails, chats)
to identify social engineering, urgency coercion, credential solicitation,
and authority impersonation without executing links or triggering outbound queries.
"""

from dataclasses import dataclass
from typing import Any

from app.models.enums import RiskLevel
from app.scanner.rules.base import RuleResult
from app.scanner.rules.message_rules import (
    check_account_block_kyc_threat,
    check_action_link_and_apk,
    check_authority_impersonation,
    check_credential_and_otp_harvesting,
    check_financial_pressure_and_refunds,
    check_get_rich_and_lottery_lures,
    check_sender_anomalies,
    check_urgency_and_pressure,
)


@dataclass
class MessageAnalysisResult:
    """Encapsulates the heuristic evaluation of a suspicious communication."""

    raw_message: str
    sender: str | None
    findings: list[RuleResult]
    metadata: dict[str, Any]


class MessageAnalyzer:
    """Evaluates untrusted message text against behavioral and linguistic deception patterns."""

    def analyze(self, message: str, sender: str | None = None) -> MessageAnalysisResult:
        """Executes full message intelligence heuristic suite against candidate text."""
        cleaned_message = message.strip()
        cleaned_sender = sender.strip() if sender else None

        findings: list[RuleResult] = []

        # 1. Core pattern evaluations
        res = check_urgency_and_pressure(cleaned_message)
        if res:
            findings.append(res)

        res = check_credential_and_otp_harvesting(cleaned_message)
        if res:
            findings.append(res)

        res = check_account_block_kyc_threat(cleaned_message)
        if res:
            findings.append(res)

        res = check_financial_pressure_and_refunds(cleaned_message)
        if res:
            findings.append(res)

        res = check_authority_impersonation(cleaned_message)
        if res:
            findings.append(res)

        res = check_get_rich_and_lottery_lures(cleaned_message)
        if res:
            findings.append(res)

        res = check_action_link_and_apk(cleaned_message)
        if res:
            findings.append(res)

        res = check_sender_anomalies(cleaned_sender, cleaned_message)
        if res:
            findings.append(res)

        # 2. Compound multi-signal correlation
        rule_ids = {f.rule_id for f in findings}

        has_coercion_or_authority = bool(
            {"MSG-THREAT-ACCOUNT-BLOCK-KYC", "MSG-AUTHORITY-IMPERSONATION"}.intersection(rule_ids)
        )
        has_urgency = "MSG-URGENCY-TIME-PRESSURE" in rule_ids
        has_delivery_or_harvest = bool(
            {"MSG-CREDENTIAL-HARVESTING", "MSG-ACTION-CLICK-LINK", "MSG-ACTION-INSTALL-APK"}.intersection(
                rule_ids
            )
        )
        has_financial = bool({"MSG-FINANCIAL-PRESSURE", "MSG-LURE-GET-RICH-QUICK"}.intersection(rule_ids))

        # Compound: Authority/Threat + Urgency + Call to Action
        if has_coercion_or_authority and has_urgency and has_delivery_or_harvest:
            findings.append(
                RuleResult(
                    rule_id="MSG-COMPOUND-TARGETED-PHISHING",
                    category="compound_analysis",
                    severity=RiskLevel.CRITICAL,
                    title="High-Confidence Coercive Phishing Campaign Pattern",
                    description=(
                        "The message combines authority/threat coercion, artificial urgency deadlines, "
                        "and an immediate link/credential call-to-action. This convergence represents "
                        "the standard operational template of active spear-phishing and digital extortion."
                    ),
                    evidence={
                        "coercion": True,
                        "urgency": True,
                        "call_to_action": True,
                    },
                    score_contribution=20,
                )
            )

        # Compound: Financial Lure + Urgency + Call to Action
        elif has_financial and has_urgency and has_delivery_or_harvest:
            findings.append(
                RuleResult(
                    rule_id="MSG-COMPOUND-FINANCIAL-SCAM",
                    category="compound_analysis",
                    severity=RiskLevel.HIGH,
                    title="Urgent Financial Fraud / Phishing Lure",
                    description=(
                        "The message combines financial loss/reward stimuli with tight time constraints "
                        "and a direct call to action, characteristic of automated bank impersonation campaigns."
                    ),
                    evidence={
                        "financial_stimulus": True,
                        "urgency": True,
                        "call_to_action": True,
                    },
                    score_contribution=15,
                )
            )

        metadata = {
            "char_count": len(cleaned_message),
            "word_count": len(cleaned_message.split()),
            "has_sender_context": cleaned_sender is not None,
            "detected_signals": list(rule_ids),
        }

        return MessageAnalysisResult(
            raw_message=cleaned_message,
            sender=cleaned_sender,
            findings=findings,
            metadata=metadata,
        )

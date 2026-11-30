"""Heuristic rules for detecting phishing, smishing, and social engineering in messages."""

import re

from app.models.enums import RiskLevel
from app.scanner.rules.base import RuleResult

# Bounded regex patterns designed to prevent catastrophic backtracking (ReDoS safe)
RE_URGENCY = re.compile(
    r"\b(?:"
    r"within\s+(?:\d{1,2}\s*(?:hours?|hrs?|mins?|minutes?)|24\s*hours?)|"
    r"immediate(?:ly)?|urgent(?:ly)?|action\s+required|"
    r"last\s+(?:warning|notice|reminder)|"
    r"today\s+only|expires?\s+today|"
    r"account\s+will\s+be\s+(?:suspended|blocked|terminated|closed|deactivated)|"
    r"act\s+now|time\s+is\s+running\s+out"
    r")\b",
    re.IGNORECASE,
)

RE_OTP_CREDENTIALS = re.compile(
    r"\b(?:"
    r"(?:share|send|enter|verify|provide|submit)\s+(?:your\s+)?(?:otp|one[- ]time\s+password|pin|mpin|cvv|password)|"
    r"(?:otp|pin)\s+(?:is\s+required|verification|to\s+proceed)|"
    r"do\s+not\s+share\s+this\s+otp\s+with\s+anyone\b.*?(?:call|click)|"
    r"enter\s+(?:netbanking|internet\s+banking)\s+password"
    r")\b",
    re.IGNORECASE,
)

RE_ACCOUNT_BLOCK_KYC = re.compile(
    r"\b(?:"
    r"kyc\s+(?:is\s+|has\s+)?(?:expired|pending|incomplete|suspended|verification)|"
    r"update\s+(?:your\s+)?(?:kyc|pan|aadhaar|pan\s+card|account)|"
    r"pan\s+(?:card\s+)?(?:not\s+linked|linking\s+pending)|"
    r"electricity\s+(?:power\s+|bill\s+|supply\s+|connection\s+)*(?:unpaid|disconnection|disconnected|will\s+be\s+disconnected)|"
    r"power\s+(?:connection\s+)?will\s+be\s+disconnected|"
    r"sim\s+(?:card\s+)?(?:will\s+be\s+deactivated|blocked|upgrade)|"
    r"account\s+(?:frozen|deactivated|temporarily\s+locked)"
    r")\b",
    re.IGNORECASE,
)

RE_FINANCIAL_PRESSURE = re.compile(
    r"\b(?:"
    r"(?:debited|credited|transferred)\s+(?:rs\.?|inr|\$|usd)?\s*\d+(?:,\d+)*(?:\.\d+)?|"
    r"unauthorized\s+(?:transaction|charge|withdrawal)|"
    r"refund\s+(?:of\s+rs\.?|pending|approved|claim)|"
    r"cashback\s+(?:of\s+rs\.?|reward|won)|"
    r"payment\s+failed(?:\s+click\s+here)?|"
    r"lottery\s+(?:winnings?|prize|winner)|"
    r"credit\s+limit\s+increase"
    r")\b",
    re.IGNORECASE,
)

RE_AUTHORITY_IMPERSONATION = re.compile(
    r"\b(?:"
    r"cyber\s*crime\s*(?:police|cell|branch|department)|"
    r"police\s+(?:notice|complaint|fir|arrest\s+warrant)|"
    r"income\s+tax\s+(?:department|refund|officer|e-filing)|"
    r"cbi\s+investigation|customs\s+(?:department|seizure|clearing)|"
    r"supreme\s+court\s+summons|trai\s+notice|"
    r"reserve\s+bank\s+of\s+india|rbi\s+guidelines"
    r")\b",
    re.IGNORECASE,
)

RE_LURE_GET_RICH = re.compile(
    r"\b(?:"
    r"work\s+from\s+home\s+(?:job|earn)|"
    r"earn\s+(?:rs\.?|inr|\$)?\s*\d{3,6}\s*(?:daily|per\s+day|monthly)|"
    r"like\s+(?:youtube\s+videos|reviews)\s+to\s+earn|"
    r"part[- ]time\s+job\s+offer|"
    r"congratulations\s+you(?:\s+have)?\s+won|"
    r"claim\s+your\s+(?:free\s+gift|prize|bonus)"
    r")\b",
    re.IGNORECASE,
)

RE_ACTION_LINK_APK = re.compile(
    r"\b(?:"
    r"click\s+(?:here|the\s+link|below\s+link)|"
    r"visit\s+(?:link|portal|website)|"
    r"download\s+(?:app|file|receipt|attachment)|"
    r"install\s+(?:[\w\s]{0,20}\s+)?(?:app|apk|\.apk)|"
    r"\b[\w-]+\.apk\b|\bapk\b"
    r")\b",
    re.IGNORECASE,
)


def check_urgency_and_pressure(message: str) -> RuleResult | None:
    """Detects psychological time pressure and coercion tactics."""
    match = RE_URGENCY.search(message)
    if match:
        snippet = match.group(0)
        return RuleResult(
            rule_id="MSG-URGENCY-TIME-PRESSURE",
            category="psychological_manipulation",
            severity=RiskLevel.MODERATE,
            title="Artificial Urgency & Time Pressure",
            description=(
                f"The message imposes artificial urgency ('{snippet}'). Attackers use tight deadlines "
                "to induce panic and bypass careful rational deliberation."
            ),
            evidence={"matched_pattern": snippet},
            score_contribution=20,
        )
    return None


def check_credential_and_otp_harvesting(message: str) -> RuleResult | None:
    """Detects requests for highly sensitive one-time passcodes, PINs, or credentials."""
    match = RE_OTP_CREDENTIALS.search(message)
    if match:
        snippet = match.group(0)
        return RuleResult(
            rule_id="MSG-CREDENTIAL-HARVESTING",
            category="credential_theft",
            severity=RiskLevel.CRITICAL,
            title="Credential / OTP Harvesting Lure",
            description=(
                f"The message solicits or references OTP/PIN transmission ('{snippet}'). "
                "Legitimate institutions, banks, and payment providers explicitly never ask customers to share OTPs."
            ),
            evidence={"matched_pattern": snippet},
            score_contribution=40,
        )
    return None


def check_account_block_kyc_threat(message: str) -> RuleResult | None:
    """Detects threats of account blocking, utility disconnection, or KYC lapse."""
    match = RE_ACCOUNT_BLOCK_KYC.search(message)
    if match:
        snippet = match.group(0)
        return RuleResult(
            rule_id="MSG-THREAT-ACCOUNT-BLOCK-KYC",
            category="coercion",
            severity=RiskLevel.HIGH,
            title="Account Suspension / KYC Threat Lure",
            description=(
                f"The message threatens service disruption or account blocking ('{snippet}'). "
                "This is the hallmark pattern of electricity bill scams, PAN-Aadhaar linking scams, and banking KYC fraud."
            ),
            evidence={"matched_pattern": snippet},
            score_contribution=30,
        )
    return None


def check_financial_pressure_and_refunds(message: str) -> RuleResult | None:
    """Detects unauthorized debit claims, unrequested refunds, or reward prize claims."""
    match = RE_FINANCIAL_PRESSURE.search(message)
    if match:
        snippet = match.group(0)
        return RuleResult(
            rule_id="MSG-FINANCIAL-PRESSURE",
            category="financial_pressure",
            severity=RiskLevel.HIGH,
            title="Financial Pressure / Phantom Transaction Lure",
            description=(
                f"The message references financial movements or pending refunds ('{snippet}') "
                "to trigger fear of loss or excitement about unearned rewards."
            ),
            evidence={"matched_pattern": snippet},
            score_contribution=25,
        )
    return None


def check_authority_impersonation(message: str) -> RuleResult | None:
    """Detects impersonation of law enforcement, tax authorities, or regulatory bodies."""
    match = RE_AUTHORITY_IMPERSONATION.search(message)
    if match:
        snippet = match.group(0)
        return RuleResult(
            rule_id="MSG-AUTHORITY-IMPERSONATION",
            category="impersonation",
            severity=RiskLevel.HIGH,
            title="Law Enforcement / Regulatory Impersonation",
            description=(
                f"The message invokes government, regulatory, or law enforcement authority ('{snippet}'). "
                "Attackers impersonate cyber police, tax officials, or courts to intimidate victims into compliance."
            ),
            evidence={"matched_pattern": snippet},
            score_contribution=35,
        )
    return None


def check_get_rich_and_lottery_lures(message: str) -> RuleResult | None:
    """Detects task fraud, part-time job scams, and lottery prize lures."""
    match = RE_LURE_GET_RICH.search(message)
    if match:
        snippet = match.group(0)
        return RuleResult(
            rule_id="MSG-LURE-GET-RICH-QUICK",
            category="reward_lure",
            severity=RiskLevel.HIGH,
            title="Work-From-Home / Task Fraud / Lottery Lure",
            description=(
                f"The message promises easy income or lottery rewards ('{snippet}'). "
                "Task-based Telegram fraud and fake work-from-home scams utilize this exact template."
            ),
            evidence={"matched_pattern": snippet},
            score_contribution=25,
        )
    return None


def check_action_link_and_apk(message: str) -> RuleResult | None:
    """Detects urges to click links or dangerous instructions to install APKs."""
    match = RE_ACTION_LINK_APK.search(message)
    if match:
        snippet = match.group(0)
        is_apk = "apk" in snippet.lower()
        return RuleResult(
            rule_id="MSG-ACTION-INSTALL-APK" if is_apk else "MSG-ACTION-CLICK-LINK",
            category="delivery_mechanism",
            severity=RiskLevel.CRITICAL if is_apk else RiskLevel.LOW,
            title="Dangerous Android APK Installation Urged" if is_apk else "Call-To-Action Link Urged",
            description=(
                "The message instructs the recipient to download or install an external Android APK package. "
                "Side-loading APKs directly enables malicious SMS stealers and remote banking trojans."
                if is_apk
                else f"The message directs the recipient to an external link ('{snippet}') to resolve the alert."
            ),
            evidence={"matched_pattern": snippet},
            score_contribution=35 if is_apk else 10,
        )
    return None


def check_sender_anomalies(sender: str | None, message: str) -> RuleResult | None:
    """Detects incongruities between claimed authority and sender address/number."""
    if not sender:
        return None

    cleaned_sender = sender.strip().lower()

    # Free webmail used for institutional communications
    free_webmails = ("@gmail.com", "@yahoo.com", "@outlook.com", "@hotmail.com")
    claims_official = any(
        term in message.lower()
        for term in (
            "state bank",
            "hdfc",
            "icici",
            "income tax",
            "police",
            "cyber crime",
            "customs",
            "microsoft support",
            "apple support",
        )
    )

    if cleaned_sender.endswith(free_webmails) and claims_official:
        return RuleResult(
            rule_id="MSG-SENDER-FREE-WEBMAIL-IMPERSONATION",
            category="impersonation",
            severity=RiskLevel.HIGH,
            title="Free Public Webmail Impersonating Official Entity",
            description=(
                f"The sender address ('{sender}') originates from a public free email provider, "
                "yet the message content claims to represent an official bank or government organization."
            ),
            evidence={"sender": sender},
            score_contribution=30,
        )

    # Check for foreign country codes sending domestic Indian fraud lures
    foreign_prefixes = ("+1", "+44", "+234", "+92", "+62", "+84", "+7")
    mentions_indian_context = any(
        term in message.lower()
        for term in (
            "rs.",
            "rs ",
            "inr",
            "lakh",
            "crore",
            "aadhaar",
            "pan card",
            "sbi",
            "electricity",
            "power connection",
            "bill unpaid",
        )
    )
    if any(cleaned_sender.startswith(fp) for fp in foreign_prefixes) and mentions_indian_context:
        return RuleResult(
            rule_id="MSG-SENDER-FOREIGN-NUMBER-DOMESTIC-LURE",
            category="impersonation",
            severity=RiskLevel.HIGH,
            title="International Phone Origin For Domestic Fraud Lure",
            description=(
                f"The message originates from an international number format ('{sender}'), "
                "but contains lures specific to Indian domestic banking or government utilities."
            ),
            evidence={"sender": sender},
            score_contribution=30,
        )

    return None

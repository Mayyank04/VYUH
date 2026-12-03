"""Built-in Human-in-the-Loop Playbook Templates & Verified Victim Guidance Catalog (Phase 10)."""

from typing import Any

from app.models.enums import IncidentCategory

OFFICIAL_INDIA_RESOURCES: list[dict[str, str]] = [
    {
        "title": "National Cyber Crime Reporting Portal",
        "organization": "Ministry of Home Affairs (I4C), Govt. of India",
        "url": "https://cybercrime.gov.in",
        "description": "Official portal to file cybercrime complaints including phishing, financial fraud, and impersonation.",
        "last_verified": "2026-12-03",
    },
    {
        "title": "National Cyber Financial Fraud Helpline (1930)",
        "organization": "Ministry of Home Affairs / I4C",
        "url": "tel:1930",
        "description": "24x7 helpline (dial 1930) for immediate reporting of unauthorized financial/UPI/banking transactions.",
        "last_verified": "2026-12-03",
    },
    {
        "title": "CERT-In Incident Response Helpdesk",
        "organization": "Indian Computer Emergency Response Team (MeitY)",
        "url": "https://www.cert-in.org.in",
        "description": "Official technical reporting channel (+91-1800-11-4949 / incident@cert-in.org.in) for malware and data exposure.",
        "last_verified": "2026-12-03",
    },
]

DEFAULT_PLAYBOOKS: list[dict[str, Any]] = [
    {
        "slug": "phishing-response",
        "title": "Phishing & Credential Harvesting Response",
        "category": IncidentCategory.PHISHING.value,
        "description": "Human-coordinated steps to validate phishing infrastructure, guide victims, and record external takedown reports.",
        "steps": [
            {"key": "phish_1", "title": "Validate reported URL/message via static Threat Scanner", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "phish_2", "title": "Review ThreatGraph links, campaign clusters, and opt-in external intel", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "phish_3", "title": "Prepare and hand off victim credential-protection guidance", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "phish_4", "title": "Submit abuse report manually to registrar/hosting provider (outside VYUH)", "mandatory": False, "requires_approval": True, "requires_evidence": True},
            {"key": "phish_5", "title": "Verify containment outcome and document closure", "mandatory": True, "requires_approval": False, "requires_evidence": False},
        ],
    },
    {
        "slug": "financial-fraud-response",
        "title": "UPI, Banking & Financial Fraud Coordination",
        "category": IncidentCategory.UPI_PAYMENT_FRAUD.value,
        "description": "Coordinated response for financial fraud without collecting OTPs/PINs/card secrets or promising recovery.",
        "steps": [
            {"key": "fin_1", "title": "Confirm payment channel and preserve transaction evidence references", "mandatory": True, "requires_approval": False, "requires_evidence": True},
            {"key": "fin_2", "title": "Provide National Cyber Crime Helpline (1930) & cybercrime.gov.in guidance", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "fin_3", "title": "Guide victim to contact official bank/payment provider dispute desk", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "fin_4", "title": "Record victim-supplied complaint/reference number (voluntary only)", "mandatory": False, "requires_approval": False, "requires_evidence": False},
        ],
    },
    {
        "slug": "account-compromise-response",
        "title": "Account Takeover & Compromise Response",
        "category": IncidentCategory.ACCOUNT_TAKEOVER.value,
        "description": "Guides victims through official password reset, session revocation, and MFA without VYUH touching credentials.",
        "steps": [
            {"key": "acc_1", "title": "Identify affected service and review unauthorized activity timeline", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "acc_2", "title": "Deliver official account recovery, MFA, and session-revocation guidance", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "acc_3", "title": "Record victim confirmation of password reset & MFA enablement", "mandatory": True, "requires_approval": False, "requires_evidence": False},
        ],
    },
    {
        "slug": "malware-delivery-response",
        "title": "Malware Delivery & Suspicious Payload Response",
        "category": IncidentCategory.MALICIOUS_APP.value,
        "description": "Safe handling of malware URLs/hashes without downloading or executing payloads.",
        "steps": [
            {"key": "mal_1", "title": "Inspect preserved evidence metadata and file hashes (never execute payload)", "mandatory": True, "requires_approval": False, "requires_evidence": True},
            {"key": "mal_2", "title": "Check opt-in external hash/URL intelligence if authorized", "mandatory": False, "requires_approval": False, "requires_evidence": False},
            {"key": "mal_3", "title": "Guide victim on device isolation and trusted security assistance", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "mal_4", "title": "Record manual endpoint isolation/cleanup performed by authorized staff", "mandatory": False, "requires_approval": True, "requires_evidence": True},
        ],
    },
    {
        "slug": "identity-impersonation-response",
        "title": "Identity & Brand Impersonation Response",
        "category": IncidentCategory.IDENTITY_IMPERSONATION.value,
        "description": "Coordinates official platform impersonation reporting without automated takedowns.",
        "steps": [
            {"key": "imp_1", "title": "Identify impersonated brand/individual and review preserved screenshots", "mandatory": True, "requires_approval": False, "requires_evidence": True},
            {"key": "imp_2", "title": "Provide official platform impersonation-reporting channel guidance", "mandatory": True, "requires_approval": False, "requires_evidence": False},
            {"key": "imp_3", "title": "Record manual platform report submission and response outcome", "mandatory": False, "requires_approval": True, "requires_evidence": True},
        ],
    },
]

VICTIM_GUIDANCE_TEMPLATES: dict[str, dict[str, Any]] = {
    "phishing": {
        "title": "Phishing & Suspicious Link Protection Guidance",
        "steps": [
            "Do not enter passwords, OTPs, or banking credentials into the reported page.",
            "Navigate to the official website or app independently using a trusted bookmark.",
            "If credentials were entered, change your password immediately via the official service.",
            "Enable Multi-Factor Authentication (MFA) on your affected account.",
            "Report the phishing message via your email/messaging provider and https://cybercrime.gov.in.",
        ],
        "resources": [OFFICIAL_INDIA_RESOURCES[0]],
    },
    "financial_fraud": {
        "title": "Financial & UPI Fraud Reporting Guidance",
        "steps": [
            "Call the National Cyber Financial Fraud Helpline 1930 immediately if an unauthorized transaction occurred.",
            "File a formal complaint at https://cybercrime.gov.in with transaction IDs and timestamps.",
            "Contact your bank or payment app's official fraud dispute channel to freeze/flag the transaction.",
            "Never share your OTP, UPI PIN, CVV, or full card details with anyone claiming to help recover funds.",
            "Note: VYUH coordinates incident information and cannot guarantee fund recovery.",
        ],
        "resources": [OFFICIAL_INDIA_RESOURCES[1], OFFICIAL_INDIA_RESOURCES[0]],
    },
    "account_compromise": {
        "title": "Account Recovery & Security Guidance",
        "steps": [
            "Use the official service's account recovery flow to regain access.",
            "Set a strong, unique password and revoke all unknown active login sessions.",
            "Enable app-based or hardware Multi-Factor Authentication (MFA).",
            "Check recovery email addresses, phone numbers, and forwarding rules for unauthorized changes.",
        ],
        "resources": [OFFICIAL_INDIA_RESOURCES[0]],
    },
    "malware": {
        "title": "Malicious File & Device Safety Guidance",
        "steps": [
            "Do not open, install, or forward the suspicious file or APK.",
            "Disconnect the affected device from sensitive accounts and networks if compromise is suspected.",
            "Avoid downloading unverified 'cleaner' tools; seek trusted IT or official vendor support.",
            "Change passwords for sensitive accounts from a separate, known-clean device.",
        ],
        "resources": [OFFICIAL_INDIA_RESOURCES[2], OFFICIAL_INDIA_RESOURCES[0]],
    },
    "identity_impersonation": {
        "title": "Identity & Impersonation Response Guidance",
        "steps": [
            "Report the impersonating profile/account through the platform's official reporting channel.",
            "Preserve screenshots, profile URLs, and message references without engaging the impersonator.",
            "Do not send copies of government IDs (Aadhaar/PAN) through unverified chat channels.",
            "Alert contacts if the impersonating account is requesting money or sensitive details in your name.",
        ],
        "resources": [OFFICIAL_INDIA_RESOURCES[0]],
    },
}


def get_guidance_template(category: str) -> dict[str, Any]:
    """Maps an incident category to a safe, verified victim guidance template."""
    cat = category.lower()
    if cat in (
        IncidentCategory.UPI_PAYMENT_FRAUD.value,
        IncidentCategory.BANKING_FRAUD.value,
        IncidentCategory.CARD_FRAUD.value,
        IncidentCategory.CRYPTO_FRAUD.value,
        IncidentCategory.INVESTMENT_SCAM.value,
        IncidentCategory.DIGITAL_ARREST.value,
        IncidentCategory.OTP_FRAUD.value,
    ):
        return VICTIM_GUIDANCE_TEMPLATES["financial_fraud"]
    if cat in (IncidentCategory.ACCOUNT_TAKEOVER.value,):
        return VICTIM_GUIDANCE_TEMPLATES["account_compromise"]
    if cat in (IncidentCategory.MALICIOUS_APP.value, IncidentCategory.DATA_EXPOSURE.value):
        return VICTIM_GUIDANCE_TEMPLATES["malware"]
    if cat in (IncidentCategory.IDENTITY_IMPERSONATION.value,):
        return VICTIM_GUIDANCE_TEMPLATES["identity_impersonation"]
    return VICTIM_GUIDANCE_TEMPLATES["phishing"]

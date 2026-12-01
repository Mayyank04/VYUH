"""Centralized Risk Engine Rules, Band Taxonomy, Weights, and Weak-Signal Safeguards for VYUH."""

from dataclasses import dataclass

from app.models.enums import (
    ConfidenceLevel,
    IncidentCategory,
    RiskLevel,
    RiskUrgencyLevel,
)

ENGINE_VERSION = "v1.0.0"

# Authoritative Composite Dimension Weights (sum = 1.00)
DIMENSION_WEIGHTS: dict[str, float] = {
    "threat_severity": 0.40,
    "impact": 0.25,
    "exposure": 0.20,
    "corroboration": 0.15,
}

# Single Source of Truth for Score -> RiskLevel Band Mapping
RISK_BAND_THRESHOLDS: list[tuple[int, RiskLevel]] = [
    (80, RiskLevel.CRITICAL),
    (60, RiskLevel.HIGH),
    (40, RiskLevel.MODERATE),
    (20, RiskLevel.LOW),
    (0, RiskLevel.INFORMATIONAL),
]

# Urgency Score -> RiskUrgencyLevel Mapping
URGENCY_THRESHOLDS: list[tuple[int, RiskUrgencyLevel]] = [
    (75, RiskUrgencyLevel.CRITICAL),
    (50, RiskUrgencyLevel.HIGH),
    (25, RiskUrgencyLevel.MODERATE),
    (0, RiskUrgencyLevel.LOW),
]

# Baseline Behavioral Threat Severity by IncidentCategory (0-55 range before technical corroboration)
CATEGORY_BASE_SEVERITY: dict[str, int] = {
    IncidentCategory.DIGITAL_ARREST.value: 52,
    IncidentCategory.ACCOUNT_TAKEOVER.value: 50,
    IncidentCategory.MALICIOUS_APP.value: 50,
    IncidentCategory.BANKING_FRAUD.value: 48,
    IncidentCategory.UPI_PAYMENT_FRAUD.value: 46,
    IncidentCategory.CARD_FRAUD.value: 46,
    IncidentCategory.CRYPTO_FRAUD.value: 45,
    IncidentCategory.OTP_FRAUD.value: 44,
    IncidentCategory.PHISHING.value: 42,
    IncidentCategory.INVESTMENT_SCAM.value: 42,
    IncidentCategory.IDENTITY_IMPERSONATION.value: 40,
    IncidentCategory.TECH_SUPPORT_SCAM.value: 38,
    IncidentCategory.DATA_EXPOSURE.value: 38,
    IncidentCategory.SMS_FRAUD.value: 34,
    IncidentCategory.PHONE_CALL_FRAUD.value: 32,
    IncidentCategory.JOB_SCAM.value: 32,
    IncidentCategory.SOCIAL_MEDIA_FRAUD.value: 30,
    IncidentCategory.ONLINE_SHOPPING_FRAUD.value: 28,
    IncidentCategory.DELIVERY_SCAM.value: 26,
    IncidentCategory.OTHER.value: 20,
}

# Safeguard Constants
UNCORROBORATED_COMPOSITE_CAP = 59  # Max 'moderate' if no verified evidence, no strong scanner signal, no high-spec IOC
GENERIC_ONLY_ENTITY_CAP = 19       # Max 'informational' for generic shared infrastructure
REJECTED_CAMPAIGN_CAP = 19         # Max 'informational' for analyst-rejected campaigns
CANDIDATE_CAMPAIGN_EXPOSURE_CAP = 5

MANDATORY_LIMITATIONS_TEXT = (
    "Deterministic risk scores reflect structured triage priority based on locally observed "
    "signals and reported metadata. They do not represent statistical probability, legal proof "
    "of fraud, criminal attribution, or a guarantee of safety."
)


@dataclass(frozen=True)
class RiskSignalRecord:
    """Structured explanation record for a single evaluated risk signal."""

    signal_name: str
    source_module: str
    source_reference: str
    signal_value: str
    contribution: float
    direction: str
    evidence_status: str
    confidence: float
    explanation: str
    timestamp: str | None = None

    def to_dict(self) -> dict:
        return {
            "signal_name": self.signal_name,
            "source_module": self.source_module,
            "source_reference": self.source_reference,
            "signal_value": self.signal_value,
            "contribution": round(self.contribution, 2),
            "direction": self.direction,
            "evidence_status": self.evidence_status,
            "confidence": round(self.confidence, 2),
            "explanation": self.explanation,
            "timestamp": self.timestamp,
        }


class RiskRules:
    """Deterministic threshold and safeguard helpers."""

    @staticmethod
    def clamp_score(value: float | int) -> int:
        """Bounds any numeric score strictly to integer [0, 100]."""
        return max(0, min(100, int(round(value))))

    @staticmethod
    def determine_risk_band(score: int) -> RiskLevel:
        """Single source of truth mapping [0, 100] score to RiskLevel."""
        clamped = RiskRules.clamp_score(score)
        for threshold, level in RISK_BAND_THRESHOLDS:
            if clamped >= threshold:
                return level
        return RiskLevel.INFORMATIONAL

    @staticmethod
    def determine_urgency_level(urgency_score: int) -> RiskUrgencyLevel:
        """Maps [0, 100] urgency score to RiskUrgencyLevel."""
        clamped = RiskRules.clamp_score(urgency_score)
        for threshold, level in URGENCY_THRESHOLDS:
            if clamped >= threshold:
                return level
        return RiskUrgencyLevel.LOW

    @staticmethod
    def determine_confidence_level(confidence_score: float) -> ConfidenceLevel:
        """Maps [0.0, 1.0] confidence score to ConfidenceLevel."""
        if confidence_score >= 0.70:
            return ConfidenceLevel.HIGH
        if confidence_score >= 0.40:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.LOW

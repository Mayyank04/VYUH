"""Explainable Risk Scoring and Recommendation Engine for VYUH Threat Scanner.

Translates discrete heuristic findings into bounded, explainable 0-100 risk scores,
categorical verdicts, confidence assessments, and actionable mitigation guidance.
"""

from typing import Any

from app.models.enums import ConfidenceLevel, RiskLevel, ScanVerdict
from app.scanner.rules.base import RuleResult

# Category maximum score contribution caps to prevent runaway false-positive compounding
CATEGORY_CAPS: dict[str, int] = {
    "scheme": 40,
    "deception": 50,
    "credential_theft": 50,
    "coercion": 40,
    "impersonation": 45,
    "financial_pressure": 40,
    "reward_lure": 40,
    "financial_lure": 35,
    "psychological_manipulation": 30,
    "delivery_mechanism": 40,
    "compound_analysis": 30,
    "structural": 30,
    "obfuscation": 35,
    "reputation": 25,
    "content": 25,
    "host": 35,
}


class ScoringEngine:
    """Evaluates and scores a collection of heuristic rule results."""

    @classmethod
    def calculate_score(cls, findings: list[RuleResult]) -> int:
        """Aggregates rule scores with per-category ceilings, bounded strictly to [0, 100]."""
        if not findings:
            return 0

        # Group contributions by category
        category_totals: dict[str, int] = {}
        for f in findings:
            cat = f.category
            category_totals[cat] = category_totals.get(cat, 0) + f.score_contribution

        # Apply category caps
        total_score = 0
        for cat, raw_score in category_totals.items():
            cap = CATEGORY_CAPS.get(cat, 35)
            total_score += min(raw_score, cap)

        return min(max(total_score, 0), 100)

    @classmethod
    def determine_risk_level(cls, score: int) -> RiskLevel:
        """Maps an integer score [0, 100] to a standardized RiskLevel enum."""
        if score >= 80:
            return RiskLevel.CRITICAL
        elif score >= 60:
            return RiskLevel.HIGH
        elif score >= 40:
            return RiskLevel.MODERATE
        elif score >= 20:
            return RiskLevel.LOW
        return RiskLevel.INFORMATIONAL

    @classmethod
    def determine_verdict(cls, risk_level: RiskLevel) -> ScanVerdict:
        """Maps risk tier to an operational scan verdict."""
        verdict_map = {
            RiskLevel.CRITICAL: ScanVerdict.CRITICAL_RISK,
            RiskLevel.HIGH: ScanVerdict.HIGH_RISK,
            RiskLevel.MODERATE: ScanVerdict.SUSPICIOUS,
            RiskLevel.LOW: ScanVerdict.LOW_CONCERN,
            RiskLevel.INFORMATIONAL: ScanVerdict.NO_SIGNIFICANT_SIGNAL,
        }
        return verdict_map.get(risk_level, ScanVerdict.NO_SIGNIFICANT_SIGNAL)

    @classmethod
    def determine_confidence(cls, findings: list[RuleResult], score: int) -> ConfidenceLevel:
        """Evaluates certainty based on indicator diversity and severity."""
        severities = [f.severity for f in findings]
        categories = {f.category for f in findings}

        # High confidence conditions:
        # - Any compound analysis match
        # - Critical severity findings present
        # - At least two high-severity findings across different categories
        # - High score (>=60) backed by multiple distinct categories
        if (
            "compound_analysis" in categories
            or RiskLevel.CRITICAL in severities
            or (severities.count(RiskLevel.HIGH) >= 2 and len(categories) >= 2)
            or (score >= 60 and len(categories) >= 2)
        ):
            return ConfidenceLevel.HIGH

        # Medium confidence:
        # - At least one high severity finding, or multiple moderate findings
        if (
            RiskLevel.HIGH in severities
            or severities.count(RiskLevel.MODERATE) >= 2
            or (score >= 30 and len(findings) >= 2)
        ):
            return ConfidenceLevel.MEDIUM

        # Low confidence: Informational or isolated low-severity anomalies
        return ConfidenceLevel.LOW

    @classmethod
    def generate_summary(cls, verdict: ScanVerdict, findings: list[RuleResult], score: int) -> str:
        """Creates an explainable narrative summary of the scan assessment."""
        if verdict == ScanVerdict.CRITICAL_RISK:
            return (
                f"Critical risk detected (Score {score}/100). The target exhibits aggressive indicators of "
                "credential harvesting, severe impersonation, or dangerous execution vectors. Do not interact."
            )
        elif verdict == ScanVerdict.HIGH_RISK:
            return (
                f"High threat probability detected (Score {score}/100). The input exhibits hallmarks of active "
                "phishing or financial fraud. Exercise extreme caution."
            )
        elif verdict == ScanVerdict.SUSPICIOUS:
            return (
                f"Suspicious signals identified (Score {score}/100). Multiple anomalous patterns were discovered "
                "that deviate from legitimate communications. Independent verification required."
            )
        elif verdict == ScanVerdict.LOW_CONCERN:
            return (
                f"Low threat indicators noted (Score {score}/100). Minor structural or stylistic anomalies "
                "were flagged, but no definitive deception signatures were confirmed."
            )
        else:
            return (
                f"No significant malicious signals identified (Score {score}/100). Static heuristic analysis "
                "did not observe known threat indicators or deception tactics."
            )

    @classmethod
    def generate_recommendations(
        cls, findings: list[RuleResult], risk_level: RiskLevel
    ) -> list[dict[str, Any]]:
        """Synthesizes actionable, prioritized defense guidance tailored to the triggered findings."""
        recommendations: list[dict[str, Any]] = []
        categories = {f.category for f in findings}
        rule_ids = {f.rule_id for f in findings}

        # 1. Urgent credential protection
        if "credential_theft" in categories or "MSG-CREDENTIAL-HARVESTING" in rule_ids:
            recommendations.append(
                {
                    "title": "Do Not Share Credentials or OTPs",
                    "description": (
                        "Never transmit one-time passwords (OTPs), netbanking passwords, UPI PINs, or card CVVs. "
                        "Legitimate banks, government portals, and payment apps never ask for credentials via message."
                    ),
                    "urgency": "critical",
                    "action_type": "credential_safety",
                }
            )

        # 2. Impersonation / Out-of-band verification
        if "impersonation" in categories or "deception" in categories:
            recommendations.append(
                {
                    "title": "Verify Through Official Channels",
                    "description": (
                        "Contact the purported institution using their verified official website, physical branch, "
                        "or official customer care phone number printed on your account statement or physical card."
                    ),
                    "urgency": "high",
                    "action_type": "verification",
                }
            )

        # 3. Malicious link / APK guidance
        if (
            "delivery_mechanism" in categories
            or "scheme" in categories
            or "MSG-ACTION-INSTALL-APK" in rule_ids
            or "URL-SCHEME-UNSAFE" in rule_ids
        ):
            recommendations.append(
                {
                    "title": "Do Not Install Software or Open Target Links",
                    "description": (
                        "Do not download or install external APK packages or files prompted by this message. "
                        "Avoid opening the target URL in standard browsers to prevent malicious redirects or session hijacking."
                    ),
                    "urgency": "critical",
                    "action_type": "malware_prevention",
                }
            )

        # 4. Law enforcement / Digital Arrest warning
        if "MSG-AUTHORITY-IMPERSONATION" in rule_ids:
            recommendations.append(
                {
                    "title": "Recognize Digital Arrest & Extortion Scams",
                    "description": (
                        "Police, CBI, Customs, and judicial courts never conduct video call interrogations, "
                        "issue arrest warrants via messaging apps, or demand funds transfer for clearing charges."
                    ),
                    "urgency": "high",
                    "action_type": "legal_awareness",
                }
            )

        # 5. Financial fraud / Incident reporting
        if risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL):
            recommendations.append(
                {
                    "title": "Report to National Cybercrime Authorities",
                    "description": (
                        "Preserve the message and sender information. If you have already suffered financial loss, "
                        "call the national cybercrime helpline (1930 in India) or lodge an incident report at cybercrime.gov.in."
                    ),
                    "urgency": "high",
                    "action_type": "incident_reporting",
                }
            )
        elif risk_level == RiskLevel.INFORMATIONAL:
            recommendations.append(
                {
                    "title": "Maintain Standard Digital Hygiene",
                    "description": (
                        "Although this static check did not flag high-risk indicators, always verify unexpected "
                        "payment requests and ensure sensitive accounts have two-factor authentication (2FA) enabled."
                    ),
                    "urgency": "advisory",
                    "action_type": "general_hygiene",
                }
            )

        return recommendations
